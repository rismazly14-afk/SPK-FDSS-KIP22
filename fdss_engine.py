"""
fdss_engine.py
==============================================================================
Mesin inti SPK KIP-Kuliah Universitas Lembah Dempo (UAS SPK - MPP215205)
Metode: Fuzzy Decision Support System (FDSS) - Mamdani, 15 kriteria, 4 dimensi.

Perbaikan terhadap baseline (4 temuan code review):
  1. SKOR_MIN / SKOR_MAX dinamis dari rules_config.json (bukan hardcoded 115/810)
     + fuzzifikasi sejati (trapmf/trimf) + defuzzifikasi Centroid.
  2. Data profiling & cleaning otomatis (NaN, spasi ganda, huruf, typo ejaan).
  3. Komparasi FDSS vs SAW dan analisis sensitivitas bobot (Spearman rho).
  4. Pemeringkatan tie-breaking (rank method='min') + What-If + DB aman (WAL).

Modul ini sengaja TIDAK bergantung pada Streamlit supaya dapat diuji di
Notebook Colab maupun unit test. Fungsi keanggotaan ditulis dengan NumPy murni
(setara skfuzzy.trapmf / skfuzzy.trimf) agar deploy ringan di Streamlit Cloud.
==============================================================================
"""
from __future__ import annotations

import copy
import difflib
import hashlib
import hmac
import json
import os
import re
import secrets
import shutil
import sqlite3
from datetime import datetime

import numpy as np
import pandas as pd

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RULES_PATH = os.path.join(BASE_DIR, "rules_config.json")
BACKUP_DIR = os.path.join(BASE_DIR, "05_SISTEM_UPDATE_AMAN", "backup_otomatis")
DOC_DIR = os.path.join(BASE_DIR, "dokumen_pendaftar")
DB_FILE = os.environ.get("KIP_DB_FILE", os.path.join(BASE_DIR, "data_kip_150.db"))

KOL_JARAK = "Jarak Pusat Kota (KM)"
UNKNOWN_TOKENS = {"", "nan", "none", "null", "n/a", "na", "tidak diketahui"}
NILAI_TIDAK_DIKETAHUI = "Tidak Diketahui"

PEKERJAAN_OPSI = [
    "Belum / Tidak Bekerja", "Ibu Rumah Tangga", "Buruh Harian Lepas", "Buruh Tani / Perkebunan",
    "Buruh Nelayan / Perikanan", "Buruh Peternakan", "Pembantu Rumah Tangga", "Tukang Gigi",
    "Tabib", "Paraji", "Mekanik", "Sopir", "Tukang Listrik", "Tukang Batu", "Tukang Kayu",
    "Tukang Las / Pandai Besi", "Tukang Sol Sepatu", "Tukang Jahit", "Tukang Cukur",
    "Penata Rambut", "Penata Rias", "Penata Busana", "Seniman", "Ustadz / Mubaligh",
    "Perdagangan", "Pedagang", "Petani / Pekebun", "Peternak", "Nelayan / Perikanan",
    "Industri", "Konstruksi", "Transportasi", "Guru", "Perawat", "Bidan", "Karyawan Swasta",
    "Karyawan Honorer", "Tenaga Tata Usaha", "Operator", "Wartawan", "Pensiunan",
]

# Alias typo lapangan yang sering muncul (kunci = bentuk huruf kecil).
TYPO_ALIAS = {
    "provensi": "provinsi", "propinsi": "provinsi", "kab/kota": "kabupaten/kota",
    "kabupaten / kota": "kabupaten/kota", "informatica": "informatika",
    "sistim informasi": "sistem informasi", "akutansi": "akuntansi",
    "bebas sewa/menumpang": "bebas sewa / menumpang",
}

# Pemetaan kolom database <-> kolom dataset Excel
DB_KE_EXCEL = {
    "no_pendaftaran": "No_Pendaftaran", "nik": "NIK", "nama_siswa": "Nama Siswa",
    "asal_sekolah": "Asal Sekolah", "prodi": "Pilihan Prodi 1", "aktif_dtsen": "Aktif DTSEN",
    "desil_dtsen": "Desil DTSEN", "no_kip": "No. KIP", "no_kks": "No. KKS",
    "pekerjaan_ayah": "Pekerjaan Ayah", "pekerjaan_ibu": "Pekerjaan Ibu",
    "penghasilan_ayah": "Penghasilan Ayah", "penghasilan_ibu": "Penghasilan Ibu",
    "kepemilikan_rumah": "Kepemilikan Rumah", "sumber_listrik": "Sumber Listrik",
    "luas_tanah": "Luas Tanah", "luas_bangunan": "Luas Bangunan", "sumber_air": "Sumber Air",
    "mck": "MCK", "prestasi_siswa": "Prestasi Siswa", "jumlah_tanggungan": "Jumlah Tanggungan",
    "jarak_km": KOL_JARAK,
}
EXCEL_KE_DB = {v: k for k, v in DB_KE_EXCEL.items()}

# ==============================================================================
# 1. KONFIGURASI (rules_config.json) + AUTO-BACKUP
# ==============================================================================

def load_rules(config_path: str = RULES_PATH) -> dict:
    with open(config_path, "r", encoding="utf-8") as f:
        return json.load(f)


def simpan_rules_aman(cfg: dict, config_path: str = RULES_PATH, backup_dir: str = BACKUP_DIR) -> str | None:
    """Simpan rules_config.json dengan AUTO-BACKUP versi lama ke 05_SISTEM_UPDATE_AMAN."""
    os.makedirs(backup_dir, exist_ok=True)
    path_backup = None
    if os.path.exists(config_path):
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        path_backup = os.path.join(backup_dir, f"rules_config_backup_{ts}.json")
        shutil.copy2(config_path, path_backup)
    cfg = copy.deepcopy(cfg)
    cfg["last_updated"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    tmp = config_path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=4, ensure_ascii=False)
    os.replace(tmp, config_path)  # atomic: tidak ada file setengah tertulis
    return path_backup


def daftar_backup_rules(backup_dir: str = BACKUP_DIR) -> list[str]:
    if not os.path.isdir(backup_dir):
        return []
    return sorted([f for f in os.listdir(backup_dir) if f.startswith("rules_config_backup_")], reverse=True)


def hash_file(path: str) -> str:
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def validasi_rules(cfg: dict) -> list[str]:
    """Kembalikan daftar masalah konfigurasi (kosong = valid)."""
    masalah = []
    fm = cfg["fuzzy_membership"]
    if not (fm["dipertimbangkan_min"] < fm["layak_min"] < fm["sangat_layak_min"]):
        masalah.append("Ambang fuzzy harus berurutan: dipertimbangkan < layak < sangat layak.")
    bu = cfg["bobot_prioritas_umum"]
    vals = [bu[k] for k in sorted(bu)]
    if any(v < 0 for v in vals):
        masalah.append("Bobot prioritas tidak boleh negatif.")
    if any(vals[i] < vals[i + 1] for i in range(len(vals) - 1)):
        masalah.append("Bobot prioritas harus menurun: P1 >= P2 >= ... >= P6.")
    if abs(sum(d["bobot"] for d in cfg["dimensi"].values()) - 1.0) > 1e-6:
        masalah.append("Total bobot dimensi C1..C4 harus = 1.00.")
    return masalah


# ==============================================================================
# 2. BATAS SKOR DINAMIS (menggantikan SKOR_MIN=115 / SKOR_MAX=810 hardcoded)
# ==============================================================================

def _pengali(cfg: dict, nama: str) -> float:
    return float(cfg.get("pengali_bobot", {}).get(nama, 1.0))


def batas_kriteria(cfg: dict, nama: str) -> tuple[float, float]:
    """(min, max) poin yang mungkin diperoleh dari SATU kriteria, membaca cfg."""
    s = cfg["struktur_kriteria"][nama]
    bk, bu = cfg["bobot_khusus"], cfg["bobot_prioritas_umum"]
    m = _pengali(cfg, nama)
    if s["tipe"] == "khusus":
        lo, hi = 0.0, float(bk[s["kunci"]])
    elif s["tipe"] == "desil":
        lo, hi = 0.0, float(max(bk["desil"].values()))
    else:
        poin = [float(bu[t]) for t in s["tier_set"]]
        lo, hi = min(poin) * s.get("anggota", 1), max(poin) * s.get("anggota", 1)
    return lo * m, hi * m


def hitung_batas_skor(cfg: dict) -> dict:
    """
    SKOR_MIN = SUM_k  min_poin(k)        SKOR_MAX = SUM_k  max_poin(k)
    dengan k = seluruh kriteria di cfg['struktur_kriteria'] (otomatis ikut bila
    Admin menambah kriteria / mengubah bobot / mengubah pengali skenario).
    Batas per-dimensi dihitung dengan cara yang sama pada subset kriteria dimensi.
    """
    total_lo = total_hi = 0.0
    dim = {d: [0.0, 0.0] for d in cfg["dimensi"]}
    for nama, s in cfg["struktur_kriteria"].items():
        lo, hi = batas_kriteria(cfg, nama)
        total_lo += lo
        total_hi += hi
        dim[s["dimensi"]][0] += lo
        dim[s["dimensi"]][1] += hi
    return {"skor_min": total_lo, "skor_max": total_hi, "dimensi": {k: tuple(v) for k, v in dim.items()}}


# ==============================================================================
# 3. DATA PROFILING & DATA CLEANING OTOMATIS
# ==============================================================================

def _kosong(v) -> bool:
    if v is None:
        return True
    try:
        if pd.isna(v):
            return True
    except (TypeError, ValueError):
        pass
    return str(v).strip().lower() in UNKNOWN_TOKENS - {"tidak diketahui"}


def _rapikan_spasi(s) -> str:
    return re.sub(r"\s+", " ", str(s)).strip()


def _norm_kunci(s: str) -> str:
    s = _rapikan_spasi(s).lower()
    for salah, benar in TYPO_ALIAS.items():
        s = s.replace(salah, benar)
    return re.sub(r"[^a-z0-9<>]", "", s)


def _cocokkan_opsi(nilai: str, opsi: list[str]) -> str | None:
    peta = {_norm_kunci(o): o for o in opsi}
    k = _norm_kunci(nilai)
    if k in peta:
        return peta[k]
    for kk, o in peta.items():  # "0 M2" -> "Tidak Memiliki Tanah (0 M2)"
        if k and (k in kk or kk in k) and len(k) >= 3:
            return o
    mirip = difflib.get_close_matches(k, list(peta), n=1, cutoff=0.8)
    return peta[mirip[0]] if mirip else None


def profil_data(df: pd.DataFrame) -> pd.DataFrame:
    """Data profiling: jumlah sel kosong (NaN), persentase, dan jumlah nilai unik per kolom."""
    n = len(df)
    kosong = df.apply(lambda s: s.map(_kosong).sum())
    return pd.DataFrame({
        "Tipe": df.dtypes.astype(str),
        "Sel_Kosong": kosong,
        "Persen_Kosong": (kosong / max(n, 1) * 100).round(2),
        "Nilai_Unik": df.nunique(dropna=True),
    })


def bersihkan_data(df: pd.DataFrame, cfg: dict | None = None) -> tuple[pd.DataFrame, dict]:
    """
    Pra-pemrosesan otomatis (dijalankan SEBELUM Tahap 4 / evaluasi FDSS):
      - deteksi NaN, strip & rapikan spasi ganda
      - normalisasi huruf & ejaan ke opsi baku (case + typo via alias & difflib)
      - isi nilai kosong kolom teks = 'Tidak Diketahui' (baris TIDAK dihapus)
      - Jarak Pusat Kota (numerik): parsing + imputasi median bila kosong/tidak valid
    Mengembalikan (df_bersih, laporan).
    """
    cfg = cfg or load_rules()
    opsi = dict(cfg.get("opsi_valid", {}))
    opsi["Pekerjaan Ayah"] = PEKERJAAN_OPSI
    opsi["Pekerjaan Ibu"] = PEKERJAAN_OPSI

    asli = df.copy()
    out = df.copy().astype(object)
    laporan = {
        "jumlah_baris": len(df),
        "sel_kosong_awal": int(sum(asli[c].map(_kosong).sum() for c in asli.columns)),
        "kosong_per_kolom": {c: int(asli[c].map(_kosong).sum()) for c in asli.columns if asli[c].map(_kosong).sum() > 0},
        "sel_dirapikan": 0, "sel_diisi_tidak_diketahui": 0, "jarak_diimputasi": 0,
        "tidak_dikenali": {},
    }

    for col in out.columns:
        if col == KOL_JARAK:
            continue
        for i, v in out[col].items():
            if _kosong(v):
                out.at[i, col] = NILAI_TIDAK_DIKETAHUI
                laporan["sel_diisi_tidak_diketahui"] += 1
                continue
            baru = _rapikan_spasi(v)
            if col == "Jumlah Tanggungan":
                m = re.search(r"\d+", baru)
                if m:
                    baru = ">6" if (">" in baru or int(m.group()) >= 6) else str(int(m.group()))
            elif col == "NIK":
                baru = re.sub(r"\D", "", baru) or NILAI_TIDAK_DIKETAHUI
            elif col == "No_Pendaftaran":
                baru = baru.upper()
            elif col == "Nama Siswa":
                baru = baru.title()
            elif col in ("No. KIP", "No. KKS"):
                baru = "-" if baru.lower() in {"-", "0", "tidak ada", "tdk ada"} else baru.upper()
            elif col in opsi and baru.lower() != "tidak diketahui":
                hasil = _cocokkan_opsi(baru, opsi[col])
                if hasil is None:
                    laporan["tidak_dikenali"].setdefault(col, []).append(baru)
                else:
                    baru = hasil
            if baru != v:
                laporan["sel_dirapikan"] += 1
            out.at[i, col] = baru

    if KOL_JARAK in out.columns:
        jarak = pd.to_numeric(out[KOL_JARAK].map(lambda x: str(x).replace(",", ".") if not _kosong(x) else np.nan),
                              errors="coerce")
        jarak[(jarak < 0) | (jarak > 500)] = np.nan
        n_na = int(jarak.isna().sum())
        median = float(jarak.median()) if jarak.notna().any() else 15.0
        out[KOL_JARAK] = jarak.fillna(median).astype(float)
        laporan["jarak_diimputasi"] = n_na
        laporan["jarak_median_imputasi"] = round(median, 2)
    else:
        out[KOL_JARAK] = 15.0  # dataset lama tanpa kolom jarak -> netral (median rentang 1-60 ~ 30 tidak dipakai)
        laporan["jarak_diimputasi"] = len(out)

    laporan["sel_kosong_akhir"] = int(sum(out[c].map(lambda x: str(x) == NILAI_TIDAK_DIKETAHUI).sum() for c in out.columns))
    return out, laporan


# ==============================================================================
# 4. GENERATOR DATASET (15 kolom kriteria, termasuk Jarak Pusat Kota)
# ==============================================================================

def generate_dataset(n: int = 120, seed: int = 42, kotor: bool = False) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    ch = rng.choice
    pk_ayah = ["Belum / Tidak Bekerja", "Buruh Harian Lepas", "Buruh Tani / Perkebunan", "Mekanik", "Sopir",
               "Tukang Batu", "Tukang Kayu", "Pedagang", "Petani / Pekebun", "Guru", "Karyawan Swasta",
               "Karyawan Honorer", "Pensiunan"]
    pk_ibu = ["Ibu Rumah Tangga", "Belum / Tidak Bekerja", "Buruh Tani / Perkebunan", "Pembantu Rumah Tangga",
              "Tukang Jahit", "Penata Rias", "Pedagang", "Petani / Pekebun", "Guru", "Bidan", "Karyawan Honorer"]
    cfg = load_rules()
    o = cfg["opsi_valid"]
    df = pd.DataFrame({
        "No_Pendaftaran": [f"KIP2026-{i + 1:04d}" for i in range(n)],
        "NIK": [f"167201{1000000000 + i}" for i in range(n)],
        "Nama Siswa": [f"Calon Mahasiswa {i + 1}" for i in range(n)],
        "Asal Sekolah": ch(["SMAN 1 Pagar Alam", "SMAN 2 Pagar Alam", "SMKN 1 Pagar Alam", "MAN 1 Pagar Alam",
                            "SMAS Muhammadiyah Pagar Alam"], n),
        "Pilihan Prodi 1": ch(o["Pilihan Prodi 1"], n),
        "Aktif DTSEN": ch(["Aktif", "Tidak Aktif"], n, p=[0.65, 0.35]),
        "Desil DTSEN": ch(["Desil 1", "Desil 2", "Desil 3", "Desil 4", "Desil 5", "Desil 7"], n,
                          p=[0.25, 0.25, 0.20, 0.15, 0.10, 0.05]),
        "No. KIP": ch(["KIP-771209", "KIP-882310", "-"], n, p=[0.35, 0.25, 0.40]),
        "No. KKS": ch(["KKS-99102", "KKS-44120", "-"], n, p=[0.30, 0.20, 0.50]),
        "Pekerjaan Ayah": ch(pk_ayah, n),
        "Pekerjaan Ibu": ch(pk_ibu, n),
        "Penghasilan Ayah": ch(o["Penghasilan Ayah"], n),
        "Penghasilan Ibu": ch(o["Penghasilan Ibu"], n),
        "Kepemilikan Rumah": ch(o["Kepemilikan Rumah"], n),
        "Sumber Listrik": ch(o["Sumber Listrik"], n),
        "Luas Tanah": ch(o["Luas Tanah"], n),
        "Luas Bangunan": ch(o["Luas Bangunan"], n),
        "Sumber Air": ch(["Mata Air", "Sungai / Danau / Waduk", "Air Hujan", "Sumur Gali Terlindung",
                          "Sumur Bor / Pompa Listrik", "Leding / PDAM"], n),
        "MCK": ch(o["MCK"], n),
        "Prestasi Siswa": ch(o["Prestasi Siswa"], n, p=[0.05, 0.10, 0.15, 0.20, 0.50]),
        "Jumlah Tanggungan": ch(o["Jumlah Tanggungan"], n),
        KOL_JARAK: rng.integers(1, 61, n),  # rentang 1-60 km
    })
    if kotor:  # simulasi dataset lapangan yang "berantakan" untuk uji data cleaning
        df = df.astype(object)
        for col in ["Pekerjaan Ayah", "Sumber Air", "MCK", "Penghasilan Ibu", "Prestasi Siswa", KOL_JARAK, "Desil DTSEN"]:
            idx = rng.choice(n, size=max(2, n // 20), replace=False)
            df.loc[idx, col] = np.nan
        for i in rng.choice(n, size=max(3, n // 15), replace=False):
            df.at[i, "Prestasi Siswa"] = "Tingkat Provensi"
        for i in rng.choice(n, size=max(3, n // 15), replace=False):
            df.at[i, "Luas Tanah"] = "0 M2 "
        for i in rng.choice(n, size=max(3, n // 12), replace=False):
            df.at[i, "Nama Siswa"] = "  calon   mahasiswa  " + str(i + 1)
            df.at[i, "Kepemilikan Rumah"] = "  milik   SENDIRI "
    return df


# ==============================================================================
# 5. SKOR PAKAR PER KRITERIA (15 kriteria)
# ==============================================================================

def _t(x) -> str | None:
    s = _rapikan_spasi(x).lower() if not _kosong(x) else ""
    return None if s in UNKNOWN_TOKENS else s


def _tier_pekerjaan(t, ibu=False):
    if t is None: return None
    if any(k in t for k in ["belum", "tidak bekerja"]): return "P1"
    if ibu and "ibu rumah tangga" in t: return "P1"
    if any(k in t for k in ["buruh", "harian lepas", "pembantu"]): return "P2"
    if any(k in t for k in ["tukang", "tabib", "paraji", "mekanik", "sopir", "pandai besi", "penata", "seniman",
                            "ustadz", "mubaligh"]): return "P3"
    if any(k in t for k in ["perdagangan", "pedagang", "petani", "pekebun", "peternak", "nelayan", "perikanan",
                            "industri", "konstruksi", "transportasi"]): return "P4"
    if any(k in t for k in ["guru", "perawat", "bidan", "karyawan", "swasta", "honorer", "tata usaha", "operator",
                            "wartawan", "pensiunan"]): return "P5"
    return "P6"


def _tier_penghasilan(t):
    if t is None: return None
    if "tidak berpenghasilan" in t: return "P1"
    if "<" in t or "kurang" in t or ("1.000.000" in t and "–" not in t and "-" not in t): return "P2"
    if "1.000.000" in t and "2.500.000" in t: return "P3"
    if "2.500.001" in t: return "P4"
    return "P5"


def _tier_rumah(t):
    if t is None: return None
    if "bebas sewa" in t or "menumpang" in t: return "P1"
    if "kontrak" in t or "sewa" in t: return "P2"
    if "milik sendiri" in t: return "P3"
    return "P4"


def _tier_listrik(t):
    if t is None: return None
    if "tidak ada" in t: return "P1"
    if "menumpang" in t: return "P2"
    if "genset" in t or "mandiri" in t: return "P3"
    return "P4"


def _tier_tanah(t):
    if t is None: return None
    if "tidak memiliki" in t or "0 m2" in t: return "P1"
    if "< 50" in t or "sempit" in t: return "P2"
    if "50-100" in t or "sederhana" in t: return "P3"
    if "101-200" in t or "menengah" in t: return "P4"
    return "P5"


def _tier_bangunan(t):
    if t is None: return None
    if "< 21" in t or "sangat sempit" in t or "darurat" in t: return "P1"
    if "21 - 36" in t or "21-36" in t or "kecil" in t: return "P2"
    if "37-60" in t or "sederhana" in t: return "P3"
    if "61-100" in t or "menengah" in t: return "P4"
    return "P5"


def _tier_air(t):
    if t is None: return None
    if any(w in t for w in ["mata air", "sungai", "danau", "waduk", "hujan"]): return "P1"
    if "sumur gali" in t or "terlindung" in t: return "P2"
    if "bor" in t or "pompa" in t or "isi ulang" in t: return "P3"
    return "P4"


def _tier_mck(t):
    if t is None: return None
    if "berbagi" in t: return "P1"
    if "diluar" in t: return "P2"
    return "P3"


def _tier_prestasi(t):
    if t is None: return None
    if "nasional" in t: return "P1"
    if "provinsi" in t or "provensi" in t: return "P2"
    if "kabupaten" in t or "kota" in t: return "P3"
    if "sekolah" in t: return "P4"
    return "P5"


def _tier_tanggungan(t):
    if t is None: return None
    m = re.search(r"\d+", t)
    n = int(m.group()) if m else 0
    if ">" in t or n >= 6: return "P1"
    return {5: "P2", 4: "P3", 3: "P4", 2: "P5"}.get(n, "P6")


def _tier_jarak(nilai, cfg):
    try:
        j = float(nilai)
        if np.isnan(j): return None
    except (TypeError, ValueError):
        return None
    for r in cfg["jarak_pusat_kota"]["aturan"]:
        if "jarak_lebih_dari" in r:
            if j > r["jarak_lebih_dari"]: return r["tier"]
        elif "jarak_minimal" in r:
            if j >= r["jarak_minimal"]: return r["tier"]
        else:
            return r["tier"]
    return None


def _poin_tier(tier, tier_set, bu, unk, label):
    if tier is None:  # data tidak ada -> poin TERENDAH (konservatif, tidak bias naik) + ditandai
        unk.append(label)
        return float(min(bu[t] for t in tier_set))
    return float(bu[tier])


def _skor_baris(row, cfg: dict) -> dict:
    bk, bu = cfg["bobot_khusus"], cfg["bobot_prioritas_umum"]
    sk = cfg["struktur_kriteria"]
    P, unk, alasan, gugur = {}, [], [], False

    t = _t(row.get("Aktif DTSEN"))
    if t is None: unk.append("Aktif DTSEN")
    P["Aktif DTSEN"] = float(bk["aktif_dtsen"]) if (t and "aktif" in t and "tidak" not in t) else 0.0

    t = _t(row.get("Desil DTSEN"))
    P["Desil DTSEN"] = 0.0
    m = re.search(r"\d+", t) if t else None
    if m:
        d = int(m.group())
        if str(d) in bk["desil"]:
            P["Desil DTSEN"] = float(bk["desil"][str(d)])
        elif d >= 5:
            gugur = True
            alasan.append(f"Terdeteksi pada Desil {d} (Aturan: Desil 5-10 Tidak Memenuhi Syarat)")
    elif t is None:
        unk.append("Desil DTSEN")

    for nama, kol, kunci in (("No. KIP", "No. KIP", "no_kip"), ("No. KKS", "No. KKS", "no_kks")):
        t = _t(row.get(kol))
        if t is None: unk.append(nama)
        P[nama] = float(bk[kunci]) if (t and t not in {"-", "0", "tidak ada"}) else 0.0

    ts = sk["Pekerjaan Ortu"]["tier_set"]
    P["Pekerjaan Ortu"] = (
        _poin_tier(_tier_pekerjaan(_t(row.get("Pekerjaan Ayah")), False), ts, bu, unk, "Pekerjaan Ayah")
        + _poin_tier(_tier_pekerjaan(_t(row.get("Pekerjaan Ibu")), True), ts, bu, unk, "Pekerjaan Ibu"))
    ts = sk["Penghasilan Ortu"]["tier_set"]
    P["Penghasilan Ortu"] = (
        _poin_tier(_tier_penghasilan(_t(row.get("Penghasilan Ayah"))), ts, bu, unk, "Penghasilan Ayah")
        + _poin_tier(_tier_penghasilan(_t(row.get("Penghasilan Ibu"))), ts, bu, unk, "Penghasilan Ibu"))

    kol_bangunan = "Luas Bangunan" if "Luas Bangunan" in row else "Sumber Bangunan"
    peta = [("Kepemilikan Rumah", "Kepemilikan Rumah", _tier_rumah), ("Sumber Listrik", "Sumber Listrik", _tier_listrik),
            ("Luas Tanah", "Luas Tanah", _tier_tanah), ("Luas Bangunan", kol_bangunan, _tier_bangunan),
            ("Sumber Air", "Sumber Air", _tier_air), ("MCK", "MCK", _tier_mck),
            ("Prestasi Siswa", "Prestasi Siswa", _tier_prestasi), ("Jumlah Tanggungan", "Jumlah Tanggungan", _tier_tanggungan)]
    for nama, kol, fn in peta:
        P[nama] = _poin_tier(fn(_t(row.get(kol))), sk[nama]["tier_set"], bu, unk, nama)

    P["Jarak Pusat Kota"] = _poin_tier(_tier_jarak(row.get(KOL_JARAK), cfg), sk["Jarak Pusat Kota"]["tier_set"], bu,
                                       unk, "Jarak Pusat Kota")

    # Terapkan pengali skenario/bobot (default 1.0 -> tidak berubah)
    for nama in P:
        P[nama] = P[nama] * _pengali(cfg, nama)
    return {"poin": P, "unknown": unk, "gugur": gugur, "alasan": alasan}


# ==============================================================================
# 6. MESIN INFERENSI FUZZY MAMDANI (trapmf / trimf + Centroid)
# ==============================================================================

def trimf(x, abc):
    a, b, c = abc
    x = np.asarray(x, dtype=float)
    kiri = np.where(b > a, (x - a) / max(b - a, 1e-12), (x >= b).astype(float))
    kanan = np.where(c > b, (c - x) / max(c - b, 1e-12), (x <= b).astype(float))
    return np.clip(np.minimum(kiri, kanan), 0.0, 1.0)


def trapmf(x, abcd):
    a, b, c, d = abcd
    x = np.asarray(x, dtype=float)
    kiri = np.where(b > a, (x - a) / max(b - a, 1e-12), 1.0)
    kanan = np.where(d > c, (d - x) / max(d - c, 1e-12), 1.0)
    return np.clip(np.minimum(np.minimum(kiri, 1.0), kanan), 0.0, 1.0)


def _mf(x, spec):
    return trapmf(x, spec["abcd"]) if spec["tipe"] == "trapmf" else trimf(x, spec["abc"])


def inferensi_fuzzy(dim_norm: np.ndarray, cfg: dict) -> np.ndarray:
    """
    dim_norm : array (n,4) skor ternormalisasi tiap dimensi C1..C4 pada [0,1].
    Tahapan: Fuzzifikasi (rendah/sedang/tinggi) -> 81 aturan IF-THEN (AND=min)
             -> Agregasi (max) -> Defuzzifikasi Centroid -> kalibrasi ke [0,1].
    Konsekuen tiap aturan: r = 4 * sum_d(w_d * level_d)/2 (level_d 0:rendah, 1:sedang, 2:tinggi;
    w_d = bobot dimensi). Bila r tidak bulat, derajat aturan dibagi ke dua himpunan output
    bertetangga (floor(r) dan floor(r)+1) sebanding kedekatannya -> indeks halus, tanpa pembulatan kasar.
    """
    mfi = list(cfg["fuzzy_mf"]["input"].values())          # 3 himpunan input
    mfo = list(cfg["fuzzy_mf"]["output"].values())         # 5 himpunan output
    res = int(cfg["fuzzy_mf"].get("resolusi_universe", 201))
    U = np.linspace(0.0, 1.0, res)
    out_mf = np.array([_mf(U, s) for s in mfo])             # (5,res)
    w = np.array([cfg["dimensi"][d]["bobot"] for d in sorted(cfg["dimensi"])], dtype=float)
    w = w / w.sum()

    X = np.clip(np.asarray(dim_norm, dtype=float), 0.0, 1.0)
    n = X.shape[0]
    mu = np.stack([[_mf(X[:, d], s) for s in mfi] for d in range(4)])  # (4,3,n)

    agg = np.zeros((n, res))
    for levels in np.ndindex(3, 3, 3, 3):                  # 81 aturan
        kuat = np.minimum.reduce([mu[d, levels[d]] for d in range(4)])   # (n,)
        r = 4.0 * float(np.dot(w, levels)) / 2.0           # posisi kontinu pada 5 himpunan output (0..4)
        lo = int(np.floor(r)); frac = r - lo
        agg = np.maximum(agg, np.minimum((kuat * (1 - frac))[:, None], out_mf[lo][None, :]))
        if frac > 1e-9:                                    # konsekuen jatuh di antara dua himpunan -> bagi derajat
            agg = np.maximum(agg, np.minimum((kuat * frac)[:, None], out_mf[min(lo + 1, 4)][None, :]))
    area = agg.sum(axis=1)
    return np.where(area > 0, (agg * U[None, :]).sum(axis=1) / np.where(area > 0, area, 1.0), 0.0)


def _centroid_ujung(cfg: dict) -> tuple[float, float]:
    c = inferensi_fuzzy(np.array([[0, 0, 0, 0], [1, 1, 1, 1]], dtype=float), cfg)
    return float(c[0]), float(c[1])


def kategorikan(indeks, gugur, fm: dict) -> np.ndarray:
    indeks = np.asarray(indeks, dtype=float)
    kat = np.select(
        [indeks >= fm["sangat_layak_min"], indeks >= fm["layak_min"], indeks >= fm["dipertimbangkan_min"]],
        ["SANGAT LAYAK", "LAYAK", "DIPERTIMBANGKAN"], default="KURANG LAYAK")
    return np.where(np.asarray(gugur, dtype=bool), "TIDAK MEMENUHI SYARAT", kat)


# ==============================================================================
# 7. EVALUASI DATAFRAME + PEMERINGKATAN TIE-BREAKING
# ==============================================================================
KOLOM_HASIL = ["Skor_Pakar", "Skor_Min", "Skor_Max", "Dim_C1", "Dim_C2", "Dim_C3", "Dim_C4", "Indeks_Fuzzy",
               "Kategori_FDSS", "Flag_Gugur", "Keterangan_Pakar", "Jumlah_Data_Kosong", "Rincian_JSON"]


def evaluate_dataframe(df: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """Hitung FDSS seluruh baris. df sebaiknya sudah melalui bersihkan_data()."""
    batas = hitung_batas_skor(cfg)
    dims = sorted(cfg["dimensi"])
    hasil = [_skor_baris(r, cfg) for _, r in df.iterrows()]

    skor = np.array([sum(h["poin"].values()) for h in hasil], dtype=float)
    dim_norm = np.zeros((len(df), len(dims)))
    for j, d in enumerate(dims):
        lo, hi = batas["dimensi"][d]
        raw = np.array([sum(v for k, v in h["poin"].items() if cfg["struktur_kriteria"][k]["dimensi"] == d)
                        for h in hasil], dtype=float)
        dim_norm[:, j] = np.clip((raw - lo) / (hi - lo), 0, 1) if hi > lo else 0.0

    c_lo, c_hi = _centroid_ujung(cfg)
    centroid = inferensi_fuzzy(dim_norm, cfg) if len(df) else np.array([])
    indeks = np.clip((centroid - c_lo) / max(c_hi - c_lo, 1e-12), 0.0, 1.0)
    gugur = np.array([h["gugur"] for h in hasil], dtype=bool)
    indeks = np.where(gugur, 0.0, indeks).round(4)

    ket = []
    for h in hasil:
        k = "; ".join(h["alasan"]) if h["alasan"] else "Memenuhi Syarat Administratif"
        if h["unknown"]:
            k += f"; Data tidak lengkap ({len(h['unknown'])} isian: {', '.join(h['unknown'][:4])}" \
                 f"{'...' if len(h['unknown']) > 4 else ''}) - wajib verifikasi berkas"
        ket.append(k)

    out = df.copy()
    out["Skor_Pakar"] = skor.round(2)
    out["Skor_Min"], out["Skor_Max"] = round(batas["skor_min"], 2), round(batas["skor_max"], 2)
    for j, d in enumerate(dims):
        out[f"Dim_{d}"] = dim_norm[:, j].round(4)
    out["Indeks_Fuzzy"] = indeks
    out["Kategori_FDSS"] = kategorikan(indeks, gugur, cfg["fuzzy_membership"])
    out["Flag_Gugur"] = gugur
    out["Keterangan_Pakar"] = ket
    out["Jumlah_Data_Kosong"] = [len(h["unknown"]) for h in hasil]
    out["Rincian_JSON"] = [json.dumps({k: round(v, 2) for k, v in h["poin"].items()}) for h in hasil]
    return out


def evaluate_applicant(row, cfg: dict) -> dict:
    """Evaluasi satu pendaftar (real-time di portal Calon Pendaftar). Mengembalikan dict."""
    df = pd.DataFrame([dict(row)])
    df, _ = bersihkan_data(df, cfg)
    r = evaluate_dataframe(df, cfg).iloc[0]
    return {k: (r[k].item() if hasattr(r[k], "item") else r[k]) for k in KOLOM_HASIL}


def beri_peringkat(df: pd.DataFrame) -> pd.DataFrame:
    """
    Tie-breaking ranking: kandidat lolos (Flag_Gugur == False) diurutkan menurun
    berdasarkan Indeks_Fuzzy (4 desimal) lalu Skor_Pakar, memakai
    rank(ascending=False, method='min') -> skor kembar mendapat peringkat SAMA
    dan peringkat berikutnya melompat (1,2,2,4). Kandidat gugur mutlak (Desil 5-10)
    diberi status 'GUGUR ADMINISTRATIF' dan TIDAK mengganggu urutan kandidat valid.
    """
    out = df.copy()
    lolos = ~out["Flag_Gugur"].astype(bool)
    komposit = (out["Indeks_Fuzzy"].astype(float) * 10000).round() * 1e5 + out["Skor_Pakar"].astype(float)
    out["Peringkat"] = pd.Series(pd.NA, index=out.index, dtype="Int64")
    out.loc[lolos, "Peringkat"] = komposit[lolos].rank(ascending=False, method="min").astype("Int64")
    out["Status_Peringkat"] = np.where(lolos, "PERINGKAT " + out["Peringkat"].astype(str), "GUGUR ADMINISTRATIF")
    return out.sort_values(["Flag_Gugur", "Peringkat", "Indeks_Fuzzy"], ascending=[True, True, False],
                           na_position="last").reset_index(drop=True)


# ==============================================================================
# 8. SAW KLASIK, SENSITIVITAS & WHAT-IF
# ==============================================================================

def hitung_saw(df_eval: pd.DataFrame, cfg: dict) -> pd.Series:
    """
    SAW klasik (crisp): r_ij = poin_ij / max_j (benefit), w_j = max_j / SUM max  =>
    V_i = SUM_j w_j * r_ij = Skor_Pakar_i / SKOR_MAX  (linear, tanpa fungsi keanggotaan).
    """
    batas = hitung_batas_skor(cfg)
    detail = df_eval["Rincian_JSON"].map(json.loads)
    maks = {k: batas_kriteria(cfg, k)[1] for k in cfg["struktur_kriteria"]}
    total = sum(maks.values())
    v = detail.map(lambda d: sum((maks[k] / total) * (d[k] / maks[k]) for k in maks if maks[k] > 0))
    return v.where(~df_eval["Flag_Gugur"].astype(bool), 0.0).round(4)


SKENARIO_UAS = {
    "S1 Baseline": {},
    "S2 Afirmasi Ekonomi Ekstrem": {"Pekerjaan Ortu": 1.5, "Penghasilan Ortu": 1.5, "No. KIP": 0.7, "No. KKS": 0.7},
    "S3 Afirmasi Wilayah Pelosok": {"Jarak Pusat Kota": 2.0},
}


def cfg_skenario(cfg: dict, pengali: dict) -> dict:
    c = copy.deepcopy(cfg)
    c.setdefault("pengali_bobot", {})
    for k, v in pengali.items():
        c["pengali_bobot"][k] = _pengali(cfg, k) * v
    return c


def jalankan_sensitivitas(df_bersih: pd.DataFrame, cfg: dict, skenario: dict | None = None) -> dict:
    """Jalankan skenario bobot pada dataset yang sama; hitung Spearman rho antar-skenario."""
    skenario = skenario or SKENARIO_UAS
    hasil, peringkat, indeks = {}, {}, {}
    kunci = "No_Pendaftaran" if "No_Pendaftaran" in df_bersih.columns else df_bersih.columns[0]
    for nama, pengali in skenario.items():
        ev = beri_peringkat(evaluate_dataframe(df_bersih, cfg_skenario(cfg, pengali)))
        hasil[nama] = ev
        peringkat[nama] = ev.set_index(kunci)["Peringkat"].astype(float)
        indeks[nama] = ev.set_index(kunci)["Indeks_Fuzzy"].astype(float)
    tabel_rank = pd.DataFrame(peringkat)
    lolos_semua = tabel_rank.dropna()  # kandidat yang lolos administrasi di semua skenario
    spearman = lolos_semua.corr(method="spearman")
    top10 = pd.concat({
        nama: (ev[~ev["Flag_Gugur"]].head(10)[["Nama Siswa", "Indeks_Fuzzy"]]
               .reset_index(drop=True).rename_axis("Peringkat").rename(index=lambda i: i + 1))
        for nama, ev in hasil.items()
    }, axis=1)
    return {"hasil": hasil, "peringkat": tabel_rank, "spearman": spearman, "top10": top10, "kunci": kunci}


def interpretasi_spearman(rho: float) -> str:
    if rho >= 0.95: return "sangat stabil"
    if rho >= 0.85: return "stabil"
    if rho >= 0.70: return "cukup stabil"
    return "sensitif"


def bandingkan_fdss_saw(df_eval: pd.DataFrame, cfg: dict, top: int = 10) -> dict:
    """Bandingkan peringkat FDSS vs SAW pada data yang sama dan deteksi rank reversal."""
    d = df_eval[~df_eval["Flag_Gugur"].astype(bool)].copy()
    d["Skor_SAW"] = hitung_saw(d, cfg)
    d["Peringkat_FDSS"] = d["Indeks_Fuzzy"].rank(ascending=False, method="min").astype(int)
    d["Peringkat_SAW"] = d["Skor_SAW"].rank(ascending=False, method="min").astype(int)
    d["Selisih"] = d["Peringkat_SAW"] - d["Peringkat_FDSS"]
    tabel = d.sort_values("Peringkat_FDSS")
    rho = float(d[["Peringkat_FDSS", "Peringkat_SAW"]].corr(method="spearman").iloc[0, 1]) if len(d) > 2 else np.nan
    top_f = set(tabel.head(top).iloc[:, 0])
    top_s = set(d.sort_values("Peringkat_SAW").head(top).iloc[:, 0])
    return {"tabel": tabel, "rho": rho, "irisan_top": len(top_f & top_s),
            "reversal": tabel[tabel["Selisih"].abs() >= 2].sort_values("Selisih", key=abs, ascending=False)}


def simulasi_what_if(df_eval: pd.DataFrame, fm_baru: dict, kuota: int, fm_lama: dict) -> dict:
    """What-If: geser ambang fuzzy_membership dan hitung dampaknya terhadap jumlah lolos & kuota."""
    d = df_eval.copy()
    gugur = d["Flag_Gugur"].astype(bool)
    d["Kategori_Lama"] = kategorikan(d["Indeks_Fuzzy"], gugur, fm_lama)
    d["Kategori_Baru"] = kategorikan(d["Indeks_Fuzzy"], gugur, fm_baru)
    lolos = ["SANGAT LAYAK", "LAYAK"]
    n_lama, n_baru = int(d["Kategori_Lama"].isin(lolos).sum()), int(d["Kategori_Baru"].isin(lolos).sum())
    return {
        "df": d, "lolos_lama": n_lama, "lolos_baru": n_baru,
        "dalam_kuota": min(n_baru, kuota), "kekurangan_kuota": max(0, kuota - n_baru),
        "melebihi_kuota": max(0, n_baru - kuota),
        "berubah": d[d["Kategori_Lama"] != d["Kategori_Baru"]],
        "dist_lama": d["Kategori_Lama"].value_counts(), "dist_baru": d["Kategori_Baru"].value_counts(),
    }


# ==============================================================================
# 9. DATABASE SQLITE (WAL) + AUDIT TRAIL + BATCH RE-EVALUATION
# ==============================================================================

def hash_password(pwd: str, salt: str | None = None) -> str:
    salt = salt or secrets.token_hex(8)
    h = hashlib.pbkdf2_hmac("sha256", pwd.encode("utf-8"), salt.encode("utf-8"), 60_000).hex()
    return f"{salt}${h}"


def verifikasi_password(pwd: str, tersimpan: str) -> bool:
    try:
        salt, _ = tersimpan.split("$", 1)
    except ValueError:
        return False
    return hmac.compare_digest(hash_password(pwd, salt), tersimpan)


def get_conn(db_file: str = DB_FILE) -> sqlite3.Connection:
    conn = sqlite3.connect(db_file, timeout=30, check_same_thread=False)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    conn.execute("PRAGMA busy_timeout=30000;")
    conn.execute("PRAGMA foreign_keys=ON;")
    return conn


def sekarang() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _tambah_kolom(conn, tabel: str, kolom: str, tipe: str):
    ada = [r[1] for r in conn.execute(f"PRAGMA table_info({tabel})")]
    if kolom not in ada:
        conn.execute(f"ALTER TABLE {tabel} ADD COLUMN {kolom} {tipe}")


def init_database(conn: sqlite3.Connection):
    c = conn
    c.execute("""CREATE TABLE IF NOT EXISTS users (
        user_id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL,
        nama_lengkap TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('admin','operator','pendaftar')),
        no_pendaftaran TEXT, created_at TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS calon_pendaftar (
        no_pendaftaran TEXT PRIMARY KEY, nik TEXT, nama_siswa TEXT NOT NULL, asal_sekolah TEXT, prodi TEXT,
        aktif_dtsen TEXT, desil_dtsen TEXT, no_kip TEXT, no_kks TEXT, pekerjaan_ayah TEXT, pekerjaan_ibu TEXT,
        penghasilan_ayah TEXT, penghasilan_ibu TEXT, kepemilikan_rumah TEXT, sumber_listrik TEXT, luas_tanah TEXT,
        luas_bangunan TEXT, sumber_air TEXT, mck TEXT, prestasi_siswa TEXT, jumlah_tanggungan TEXT,
        jarak_km REAL, status_verifikasi TEXT DEFAULT 'Menunggu Verifikasi', catatan_operator TEXT DEFAULT '',
        updated_at TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS hasil_evaluasi_fdss (
        eval_id INTEGER PRIMARY KEY AUTOINCREMENT, no_pendaftaran TEXT UNIQUE, skor_pakar REAL, indeks_fuzzy REAL,
        kategori_keputusan TEXT, flag_gugur INTEGER, keterangan TEXT, rincian_json TEXT, evaluated_at TEXT,
        FOREIGN KEY (no_pendaftaran) REFERENCES calon_pendaftar(no_pendaftaran))""")
    c.execute("""CREATE TABLE IF NOT EXISTS calon_penerima (
        nominasi_id INTEGER PRIMARY KEY AUTOINCREMENT, no_pendaftaran TEXT UNIQUE, nama_siswa TEXT, prodi TEXT,
        indeks_fuzzy REAL, peringkat_prodi INTEGER, diverifikasi_oleh TEXT, tanggal_nominasi TEXT,
        status_rekomendasi TEXT DEFAULT 'Direkomendasikan',
        FOREIGN KEY (no_pendaftaran) REFERENCES calon_pendaftar(no_pendaftaran))""")
    c.execute("""CREATE TABLE IF NOT EXISTS penetapan_final (
        sk_id INTEGER PRIMARY KEY AUTOINCREMENT, nomor_sk TEXT, no_pendaftaran TEXT UNIQUE, nama_siswa TEXT,
        asal_sekolah TEXT, prodi TEXT, indeks_fuzzy REAL,
        status_penetapan TEXT DEFAULT 'DITETAPKAN SEBAGAI PENERIMA KIP KULIAH', ditetapkan_oleh TEXT,
        tanggal_penetapan TEXT,
        FOREIGN KEY (no_pendaftaran) REFERENCES calon_pendaftar(no_pendaftaran))""")
    # tabel pendukung (di luar 5 tabel inti): dokumen, metadata sistem & audit trail
    c.execute("""CREATE TABLE IF NOT EXISTS dokumen_pendaftar (
        doc_id INTEGER PRIMARY KEY AUTOINCREMENT, no_pendaftaran TEXT NOT NULL, jenis TEXT, nama_file TEXT,
        path TEXT, ukuran_kb REAL, uploaded_at TEXT,
        FOREIGN KEY (no_pendaftaran) REFERENCES calon_pendaftar(no_pendaftaran))""")
    c.execute("CREATE TABLE IF NOT EXISTS sistem_meta (kunci TEXT PRIMARY KEY, nilai TEXT)")
    c.execute("""CREATE TABLE IF NOT EXISTS audit_log (
        log_id INTEGER PRIMARY KEY AUTOINCREMENT, waktu TEXT, aktor TEXT, aksi TEXT, detail TEXT)""")
    # migrasi aman (database lama dari baseline tetap terbaca)
    _tambah_kolom(c, "calon_pendaftar", "jarak_km", "REAL")
    for kol, tipe in [("dim_c1", "REAL"), ("dim_c2", "REAL"), ("dim_c3", "REAL"), ("dim_c4", "REAL"),
                      ("peringkat", "INTEGER"), ("status_peringkat", "TEXT"), ("skor_saw", "REAL"),
                      ("jumlah_data_kosong", "INTEGER"), ("versi_aturan", "TEXT")]:
        _tambah_kolom(c, "hasil_evaluasi_fdss", kol, tipe)
    c.commit()


def meta_get(conn, kunci, default=None):
    r = conn.execute("SELECT nilai FROM sistem_meta WHERE kunci=?", (kunci,)).fetchone()
    return r[0] if r else default


def meta_set(conn, kunci, nilai):
    conn.execute("INSERT INTO sistem_meta(kunci,nilai) VALUES(?,?) ON CONFLICT(kunci) DO UPDATE SET nilai=excluded.nilai",
                 (kunci, str(nilai)))


def catat_audit(conn, aktor: str, aksi: str, detail: str = ""):
    conn.execute("INSERT INTO audit_log(waktu,aktor,aksi,detail) VALUES(?,?,?,?)", (sekarang(), aktor, aksi, detail))


def df_pendaftar(conn) -> pd.DataFrame:
    d = pd.read_sql_query("SELECT * FROM calon_pendaftar", conn)
    return d.rename(columns=DB_KE_EXCEL)


def simpan_pendaftar(conn, data: dict, status: str = "Menunggu Verifikasi"):
    """Upsert satu pendaftar. Kunci data = nama kolom Excel (lihat DB_KE_EXCEL)."""
    kolom = list(DB_KE_EXCEL)
    nilai = [data.get(DB_KE_EXCEL[k]) for k in kolom]
    ph = ",".join("?" * (len(kolom) + 2))
    upd = ",".join(f"{k}=excluded.{k}" for k in kolom if k != "no_pendaftaran")
    conn.execute(
        f"INSERT INTO calon_pendaftar({','.join(kolom)},status_verifikasi,updated_at) VALUES({ph}) "
        f"ON CONFLICT(no_pendaftaran) DO UPDATE SET {upd},status_verifikasi=excluded.status_verifikasi,"
        f"updated_at=excluded.updated_at", nilai + [status, sekarang()])


def reevaluasi_massal(conn, cfg: dict, aktor: str = "sistem", alasan: str = "Batch Re-Evaluation") -> dict:
    """
    BATCH RE-EVALUATION: baca seluruh calon_pendaftar -> cleaning -> FDSS -> ranking tie-break ->
    tulis ke hasil_evaluasi_fdss (UPSERT, data pendaftar tidak dihapus) + timestamp + audit trail.
    """
    df = df_pendaftar(conn)
    if df.empty:
        return {"jumlah": 0, "waktu": sekarang(), "alasan": alasan}
    bersih, lap = bersihkan_data(df, cfg)
    ev = beri_peringkat(evaluate_dataframe(bersih, cfg))
    ev["Skor_SAW"] = hitung_saw(ev, cfg)
    waktu = sekarang()
    rows = []
    for _, r in ev.iterrows():
        rows.append((r["No_Pendaftaran"], float(r["Skor_Pakar"]), float(r["Indeks_Fuzzy"]), r["Kategori_FDSS"],
                     int(bool(r["Flag_Gugur"])), r["Keterangan_Pakar"], r["Rincian_JSON"], waktu,
                     float(r["Dim_C1"]), float(r["Dim_C2"]), float(r["Dim_C3"]), float(r["Dim_C4"]),
                     None if pd.isna(r["Peringkat"]) else int(r["Peringkat"]), r["Status_Peringkat"],
                     float(r["Skor_SAW"]), int(r["Jumlah_Data_Kosong"]), str(cfg.get("version", ""))))
    conn.executemany("""
        INSERT INTO hasil_evaluasi_fdss(no_pendaftaran,skor_pakar,indeks_fuzzy,kategori_keputusan,flag_gugur,
            keterangan,rincian_json,evaluated_at,dim_c1,dim_c2,dim_c3,dim_c4,peringkat,status_peringkat,skor_saw,
            jumlah_data_kosong,versi_aturan)
        VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        ON CONFLICT(no_pendaftaran) DO UPDATE SET skor_pakar=excluded.skor_pakar, indeks_fuzzy=excluded.indeks_fuzzy,
            kategori_keputusan=excluded.kategori_keputusan, flag_gugur=excluded.flag_gugur,
            keterangan=excluded.keterangan, rincian_json=excluded.rincian_json, evaluated_at=excluded.evaluated_at,
            dim_c1=excluded.dim_c1, dim_c2=excluded.dim_c2, dim_c3=excluded.dim_c3, dim_c4=excluded.dim_c4,
            peringkat=excluded.peringkat, status_peringkat=excluded.status_peringkat, skor_saw=excluded.skor_saw,
            jumlah_data_kosong=excluded.jumlah_data_kosong, versi_aturan=excluded.versi_aturan""", rows)
    # sinkronkan skor pada tabel nominasi agar tidak basi setelah aturan berubah
    conn.execute("""UPDATE calon_penerima SET indeks_fuzzy=(SELECT indeks_fuzzy FROM hasil_evaluasi_fdss e
                    WHERE e.no_pendaftaran=calon_penerima.no_pendaftaran)
                    WHERE no_pendaftaran IN (SELECT no_pendaftaran FROM hasil_evaluasi_fdss)""")
    meta_set(conn, "last_reevaluation", waktu)
    meta_set(conn, "rules_version", cfg.get("version", ""))
    catat_audit(conn, aktor, "BATCH_REEVALUASI", f"{alasan} | {len(rows)} pendaftar | aturan v{cfg.get('version')}")
    conn.commit()
    return {"jumlah": len(rows), "waktu": waktu, "alasan": alasan, "laporan_cleaning": lap}


def sinkronkan_jika_aturan_berubah(conn, cfg: dict, config_path: str = RULES_PATH) -> dict | None:
    """Deteksi perubahan rules_config.json (hash SHA-256) -> otomatis Batch Re-Evaluation."""
    h = hash_file(config_path)
    if meta_get(conn, "rules_hash") == h:
        return None
    hasil = reevaluasi_massal(conn, cfg, "sistem", "Perubahan rules_config.json terdeteksi otomatis")
    meta_set(conn, "rules_hash", h)
    conn.commit()
    return hasil


def nominasikan(conn, operator: str, no_pendaftaran_list: list[str]):
    """Ekspor nominasi ke tabel calon_penerima (hanya pendaftar terverifikasi & tidak gugur)."""
    ev = pd.read_sql_query("""SELECT p.no_pendaftaran, p.nama_siswa, p.prodi, e.indeks_fuzzy
        FROM calon_pendaftar p JOIN hasil_evaluasi_fdss e USING(no_pendaftaran)
        WHERE p.status_verifikasi='Terverifikasi' AND e.flag_gugur=0""", conn)
    ev = ev[ev["no_pendaftaran"].isin(no_pendaftaran_list)].copy()
    ev["peringkat_prodi"] = ev.groupby("prodi")["indeks_fuzzy"].rank(ascending=False, method="min").astype(int)
    for _, r in ev.iterrows():
        conn.execute("""INSERT INTO calon_penerima(no_pendaftaran,nama_siswa,prodi,indeks_fuzzy,peringkat_prodi,
            diverifikasi_oleh,tanggal_nominasi,status_rekomendasi) VALUES(?,?,?,?,?,?,?,'Direkomendasikan')
            ON CONFLICT(no_pendaftaran) DO UPDATE SET indeks_fuzzy=excluded.indeks_fuzzy,
            peringkat_prodi=excluded.peringkat_prodi, diverifikasi_oleh=excluded.diverifikasi_oleh,
            tanggal_nominasi=excluded.tanggal_nominasi""",
                     (r["no_pendaftaran"], r["nama_siswa"], r["prodi"], float(r["indeks_fuzzy"]),
                      int(r["peringkat_prodi"]), operator, sekarang()))
    catat_audit(conn, operator, "NOMINASI", f"{len(ev)} kandidat diekspor ke calon_penerima")
    conn.commit()
    return len(ev)


def terbitkan_sk(conn, admin: str, nomor_sk: str, kuota: int) -> int:
    """Terbitkan SK: ambil Top-N calon_penerima (urut Indeks lalu Skor Pakar) ke penetapan_final."""
    d = pd.read_sql_query("""SELECT c.no_pendaftaran, c.nama_siswa, p.asal_sekolah, c.prodi, c.indeks_fuzzy, e.skor_pakar
        FROM calon_penerima c JOIN calon_pendaftar p USING(no_pendaftaran)
        JOIN hasil_evaluasi_fdss e USING(no_pendaftaran) WHERE e.flag_gugur=0
        ORDER BY c.indeks_fuzzy DESC, e.skor_pakar DESC""", conn).head(int(kuota))
    conn.execute("DELETE FROM penetapan_final")
    for _, r in d.iterrows():
        conn.execute("""INSERT INTO penetapan_final(nomor_sk,no_pendaftaran,nama_siswa,asal_sekolah,prodi,indeks_fuzzy,
            ditetapkan_oleh,tanggal_penetapan) VALUES(?,?,?,?,?,?,?,?)""",
                     (nomor_sk, r["no_pendaftaran"], r["nama_siswa"], r["asal_sekolah"], r["prodi"],
                      float(r["indeks_fuzzy"]), admin, sekarang()))
    catat_audit(conn, admin, "TERBIT_SK", f"{nomor_sk} | kuota {kuota} | ditetapkan {len(d)}")
    conn.commit()
    return len(d)



# ------------------------------------------------------------------------------
# Dokumen pendukung, perkiraan peringkat, rincian kriteria, dampak perubahan aturan
# ------------------------------------------------------------------------------
DOC_EXT = {".pdf", ".png", ".jpg", ".jpeg"}
DOC_MAX_KB = 3072


def simpan_dokumen(conn, no_pendaftaran: str, jenis: str, nama_file: str, data: bytes) -> str:
    """Simpan berkas unggahan (pdf/png/jpg <= 3 MB) ke dokumen_pendaftar/<no>/ + catat di tabel."""
    ext = os.path.splitext(nama_file)[1].lower()
    if ext not in DOC_EXT:
        raise ValueError("Format berkas harus PDF, PNG, atau JPG.")
    if len(data) / 1024 > DOC_MAX_KB:
        raise ValueError("Ukuran berkas maksimal 3 MB.")
    aman = re.sub(r"[^A-Za-z0-9._-]", "_", os.path.basename(nama_file))[-80:]
    folder = os.path.join(DOC_DIR, re.sub(r"[^A-Za-z0-9_-]", "_", no_pendaftaran))
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, f"{datetime.now():%Y%m%d%H%M%S%f}_{aman}")
    with open(path, "wb") as f:
        f.write(data)
    conn.execute("INSERT INTO dokumen_pendaftar(no_pendaftaran,jenis,nama_file,path,ukuran_kb,uploaded_at) "
                 "VALUES(?,?,?,?,?,?)", (no_pendaftaran, jenis, aman, path, round(len(data) / 1024, 1), sekarang()))
    catat_audit(conn, no_pendaftaran, "UNGGAH_DOKUMEN", f"{jenis}: {aman}")
    conn.commit()
    return path


def daftar_dokumen(conn, no_pendaftaran: str) -> pd.DataFrame:
    return pd.read_sql_query("SELECT doc_id,jenis,nama_file,ukuran_kb,uploaded_at,path FROM dokumen_pendaftar "
                             "WHERE no_pendaftaran=? ORDER BY doc_id DESC", conn, params=(no_pendaftaran,))


def baca_dokumen(path: str) -> bytes | None:
    # hanya berkas di dalam DOC_DIR yang boleh dibaca (cegah path traversal)
    if os.path.commonpath([os.path.abspath(path), os.path.abspath(DOC_DIR)]) != os.path.abspath(DOC_DIR):
        return None
    if not os.path.exists(path):
        return None
    with open(path, "rb") as f:
        return f.read()


def perkiraan_peringkat(conn, indeks: float, kecuali: str | None = None) -> tuple[int, int]:
    """(peringkat perkiraan, jumlah kandidat lolos administrasi) bila indeks tertentu dimasukkan ke populasi."""
    r = conn.execute("""SELECT SUM(CASE WHEN indeks_fuzzy > ? THEN 1 ELSE 0 END), COUNT(*)
                        FROM hasil_evaluasi_fdss WHERE flag_gugur=0 AND no_pendaftaran IS NOT ?""",
                     (float(indeks), kecuali)).fetchone()
    return int(r[0] or 0) + 1, int(r[1] or 0) + 1


def rincian_kriteria(rincian_json: str, cfg: dict) -> pd.DataFrame:
    """Poin tiap kriteria vs poin maksimum (untuk grafik batang pada portal)."""
    d = json.loads(rincian_json) if isinstance(rincian_json, str) else dict(rincian_json)
    baris = []
    for k, v in d.items():
        if k in cfg["struktur_kriteria"]:
            lo, hi = batas_kriteria(cfg, k)
            baris.append({"Kriteria": k, "Dimensi": cfg["struktur_kriteria"][k]["dimensi"], "Poin": v, "Maks": hi,
                          "Persen": round(100 * v / hi, 1) if hi else 0.0})
    return pd.DataFrame(baris)


def dampak_perubahan_aturan(df_bersih: pd.DataFrame, cfg_lama: dict, cfg_baru: dict) -> dict:
    """Pratinjau dampak sebelum aturan disimpan: kategori berpindah, pergeseran peringkat, Spearman, irisan Top-10."""
    a = beri_peringkat(evaluate_dataframe(df_bersih, cfg_lama))
    b = beri_peringkat(evaluate_dataframe(df_bersih, cfg_baru))
    k = "No_Pendaftaran"
    m = a[[k, "Nama Siswa", "Kategori_FDSS", "Peringkat", "Indeks_Fuzzy"]].merge(
        b[[k, "Kategori_FDSS", "Peringkat", "Indeks_Fuzzy"]], on=k, suffixes=("_lama", "_baru"))
    berubah = m[m["Kategori_FDSS_lama"] != m["Kategori_FDSS_baru"]]
    v = m.dropna(subset=["Peringkat_lama", "Peringkat_baru"]).copy()
    v["Geser"] = (v["Peringkat_baru"].astype(float) - v["Peringkat_lama"].astype(float))
    rho = float(v[["Peringkat_lama", "Peringkat_baru"]].astype(float).corr(method="spearman").iloc[0, 1]) if len(v) > 2 else float("nan")
    top_l = set(v.nsmallest(10, "Peringkat_lama")[k]); top_b = set(v.nsmallest(10, "Peringkat_baru")[k])
    return {"jumlah": len(m), "berubah": berubah, "rata_geser": float(v["Geser"].abs().mean()) if len(v) else 0.0,
            "rho": rho, "irisan_top10": len(top_l & top_b), "pergerakan": v.reindex(v["Geser"].abs().sort_values(ascending=False).index).head(8)}


def seed_database_jika_kosong(conn, cfg: dict, n: int = 150):
    """Isi database demo (data simulasi) bila kosong, agar deploy Streamlit langsung berfungsi."""
    init_database(conn)
    if conn.execute("SELECT COUNT(*) FROM calon_pendaftar").fetchone()[0] == 0:
        bersih, _ = bersihkan_data(generate_dataset(n, kotor=True), cfg)  # sama persis dengan dataset di notebook/laporan
        for i, (_, r) in enumerate(bersih.iterrows()):
            simpan_pendaftar(conn, r.to_dict(), "Terverifikasi" if i < 40 else "Menunggu Verifikasi")
            conn.execute("UPDATE calon_pendaftar SET catatan_operator=? WHERE no_pendaftaran=?",
                         ("Berkas lengkap & valid" if i < 40 else "", r["No_Pendaftaran"]))
        conn.commit()
        reevaluasi_massal(conn, cfg, "sistem", "Seeding data simulasi awal")
        meta_set(conn, "rules_hash", hash_file(RULES_PATH))
        top = pd.read_sql_query("""SELECT no_pendaftaran FROM hasil_evaluasi_fdss e
            JOIN calon_pendaftar p USING(no_pendaftaran) WHERE flag_gugur=0 AND p.status_verifikasi='Terverifikasi'
            ORDER BY peringkat LIMIT 20""", conn)["no_pendaftaran"].tolist()
        nominasikan(conn, "operator", top)
        terbitkan_sk(conn, "admin", "SK/042/UNIVED-KIP/2026", 10)
    now = sekarang()
    for u, p, nm, role, no in [("admin", "adminunived2026", "Administrator Utama SPK Unived", "admin", None),
                               ("operator", "unived2026", "Operator Seleksi Kemahasiswaan", "operator", None),
                               ("KIP2026-0001", "123456", "Akun Demo Pendaftar 1", "pendaftar", "KIP2026-0001")]:
        if not conn.execute("SELECT 1 FROM users WHERE username=?", (u,)).fetchone():
            conn.execute("INSERT INTO users(username,password_hash,nama_lengkap,role,no_pendaftaran,created_at) "
                         "VALUES(?,?,?,?,?,?)", (u, hash_password(p), nm, role, no, now))
    conn.commit()
