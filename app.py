"""
app.py - SPK KIP-Kuliah Universitas Lembah Dempo (FDSS) - Web Multi-Portal Streamlit
4 portal berbasis peran: (1) Publik, (2) Calon Pendaftar, (3) Operator Kemahasiswaan, (4) Administrator.
Seluruh logika perhitungan berada di fdss_engine.py; berkas ini hanya antarmuka (UI).
"""
import copy
import inspect
import io
import itertools
import json
import os
from datetime import datetime

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import fdss_engine as E

st.set_page_config(page_title="SPK KIP Kuliah • Universitas Lembah Dempo", page_icon="🎓", layout="wide",
                   initial_sidebar_state="expanded")

# ======================================================================================
# TAMPILAN (CSS) & PEMBUNGKUS API LINTAS VERSI STREAMLIT
# ======================================================================================
NAVY, BLUE, AMBER, GREEN, RED, GREY = "#0B2545", "#1E3E62", "#F59E0B", "#059669", "#DC2626", "#64748B"
KATEGORI_WARNA = {"SANGAT LAYAK": "#059669", "LAYAK": "#2563EB", "DIPERTIMBANGKAN": "#D97706",
                  "KURANG LAYAK": "#DC2626", "TIDAK MEMENUHI SYARAT": "#94A3B8"}
DIM_WARNA = {"C1": "#1E3E62", "C2": "#D97706", "C3": "#059669", "C4": "#7C3AED"}
STATUS_VERIFIKASI = ["Menunggu Verifikasi", "Terverifikasi", "Perlu Visitasi", "Berkas Tidak Valid"]

st.markdown(f"""
<style>
.block-container{{padding-top:1.1rem;padding-bottom:3rem;max-width:1280px}}
#MainMenu, footer, header [data-testid="stToolbar"]{{visibility:hidden}}
[data-testid="stSidebar"]{{background:#FFFFFF;border-right:1px solid #E2E8F0}}
.brand{{display:flex;gap:.7rem;align-items:center;padding:.2rem 0 .8rem 0;border-bottom:1px solid #E2E8F0;margin-bottom:.8rem}}
.brand .logo{{background:linear-gradient(135deg,{NAVY},{BLUE});color:#fff;border-radius:12px;width:44px;height:44px;
  display:flex;align-items:center;justify-content:center;font-size:1.4rem}}
.brand b{{color:{NAVY};font-size:.95rem;line-height:1.15;display:block}} .brand small{{color:{GREY};font-size:.72rem}}
.userchip{{background:#F1F5F9;border-radius:12px;padding:.6rem .8rem;margin-bottom:.8rem;font-size:.85rem}}
.userchip .role{{display:inline-block;font-size:.65rem;font-weight:700;letter-spacing:.05em;color:#fff;padding:1px 8px;
  border-radius:999px;margin-bottom:.2rem}}
.hero{{background:linear-gradient(120deg,{NAVY} 0%,{BLUE} 55%,#2C5364 100%);padding:1.3rem 1.7rem;border-radius:18px;
  color:#fff;margin-bottom:1.1rem;border-left:6px solid {AMBER};box-shadow:0 8px 24px rgba(11,37,69,.18)}}
.hero h1{{font-size:1.55rem;margin:0 0 .25rem 0;color:#fff;font-weight:800;letter-spacing:-.01em}}
.hero p{{margin:0;color:#CBD5E1;font-size:.9rem}}
.hero .chips{{margin-top:.7rem;display:flex;gap:.45rem;flex-wrap:wrap}}
.chip{{background:rgba(255,255,255,.12);border:1px solid rgba(255,255,255,.22);color:#E2E8F0;padding:2px 11px;border-radius:999px;font-size:.73rem}}
.kpi{{background:#fff;border-radius:14px;padding:.9rem 1.1rem;border:1px solid #E2E8F0;border-top:4px solid {BLUE};
  box-shadow:0 1px 3px rgba(15,23,42,.05);height:100%}}
.kpi-l{{color:{GREY};font-size:.74rem;font-weight:600;text-transform:uppercase;letter-spacing:.04em}}
.kpi-v{{color:{NAVY};font-size:1.8rem;font-weight:800;line-height:1.25}} .kpi-s{{color:{GREY};font-size:.75rem}}
.badge{{display:inline-block;padding:.22rem .75rem;border-radius:999px;font-size:.75rem;font-weight:700;color:#fff}}
.card{{background:#fff;border:1px solid #E2E8F0;border-radius:16px;padding:1.1rem 1.3rem;box-shadow:0 1px 3px rgba(15,23,42,.05)}}
.section{{font-weight:800;color:{NAVY};font-size:1.02rem;margin:.2rem 0 .5rem 0;padding-left:.6rem;border-left:4px solid {AMBER}}}
.stepper{{display:flex;gap:.3rem;margin:.2rem 0 1rem 0;flex-wrap:wrap}}
.step{{flex:1;min-width:110px;background:#E2E8F0;color:{GREY};padding:.5rem .6rem;border-radius:10px;font-size:.78rem;
  font-weight:600;display:flex;gap:.45rem;align-items:center}}
.step span{{background:#fff;border-radius:50%;width:22px;height:22px;display:inline-flex;align-items:center;justify-content:center;
  font-size:.72rem;color:{GREY}}}
.step.done{{background:#D1FAE5;color:#065F46}} .step.done span{{background:{GREEN};color:#fff}}
.step.now{{background:{NAVY};color:#fff}} .step.now span{{background:{AMBER};color:{NAVY}}}
.stTabs [data-baseweb="tab-list"]{{gap:.3rem;border-bottom:2px solid #E2E8F0}}
.stTabs [data-baseweb="tab"]{{padding:.55rem 1rem;border-radius:10px 10px 0 0;font-weight:600}}
.stTabs [aria-selected="true"]{{background:#fff;color:{NAVY}}}
div.stButton > button[kind="primary"], div.stFormSubmitButton > button[kind="primary"]{{background:{NAVY};border:0;font-weight:700}}
div.stButton > button, div.stDownloadButton > button{{border-radius:10px}}
.hint{{color:{GREY};font-size:.8rem}}
.foot{{text-align:center;color:{GREY};font-size:.75rem;margin-top:2rem;padding-top:1rem;border-top:1px solid #E2E8F0}}
@media (max-width:640px){{.hero h1{{font-size:1.15rem}} .kpi-v{{font-size:1.4rem}}}}
</style>""", unsafe_allow_html=True)


def _stretch(fn):
    """width='stretch' pada Streamlit baru; use_container_width=True pada versi lama (aman lintas versi)."""
    try:
        p = inspect.signature(fn).parameters.get("width")
        return {"width": "stretch"} if (p is not None and isinstance(p.default, str)) else {"use_container_width": True}
    except (TypeError, ValueError):
        return {"use_container_width": True}


W_DF, W_PL, W_BTN = _stretch(st.dataframe), _stretch(st.plotly_chart), _stretch(st.button)
W_FSB, W_DL = _stretch(st.form_submit_button), _stretch(st.download_button)
_KC = itertools.count()


def tabel(df, **kw):
    st.dataframe(df, hide_index=True, **W_DF, **kw)


def tombol(label, **kw):
    return st.button(label, **W_BTN, **kw)


def unduh(label, data, nama, mime="text/csv", **kw):
    st.download_button(label, data, nama, mime=mime, key=f"dl{next(_KC)}", **W_DL, **kw)


def grafik(fig, tinggi=340):
    fig.update_layout(template="plotly_white", height=tinggi, margin=dict(l=10, r=10, t=50, b=10),
                      font=dict(family="Inter, Segoe UI, sans-serif", size=12), title_font=dict(size=15, color=NAVY),
                      legend=dict(orientation="h", y=-0.22), paper_bgcolor="rgba(0,0,0,0)")
    st.plotly_chart(fig, key=f"g{next(_KC)}", **W_PL)


def csv_bytes(df):
    return df.to_csv(index=False).encode("utf-8-sig")


def excel_bytes(sheets: dict):
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as w:
        for nama, d in sheets.items():
            d.to_excel(w, index=False, sheet_name=nama[:30])
    return buf.getvalue()


def seksi(teks):
    st.markdown(f"<div class='section'>{teks}</div>", unsafe_allow_html=True)


def kpi_row(items):
    for col, (lab, val, sub, warna) in zip(st.columns(len(items)), items):
        col.markdown(f"<div class='kpi' style='border-top-color:{warna}'><div class='kpi-l'>{lab}</div>"
                     f"<div class='kpi-v'>{val}</div><div class='kpi-s'>{sub}</div></div>", unsafe_allow_html=True)


def badge(teks, warna=None):
    return f"<span class='badge' style='background:{warna or KATEGORI_WARNA.get(teks, BLUE)}'>{teks}</span>"


def stepper(aktif, langkah):
    html = "".join(
        f"<div class='step {'done' if i < aktif else 'now' if i == aktif else ''}'><span>{'✓' if i < aktif else i + 1}</span>{l}</div>"
        for i, l in enumerate(langkah))
    st.markdown(f"<div class='stepper'>{html}</div>", unsafe_allow_html=True)


def gauge(indeks, judul, fm):
    fig = go.Figure(go.Indicator(
        mode="gauge+number", value=float(indeks or 0), number={"valueformat": ".3f"}, title={"text": judul},
        gauge={"axis": {"range": [0, 1]}, "bar": {"color": NAVY, "thickness": .28}, "steps": [
            {"range": [0, fm["dipertimbangkan_min"]], "color": "#FEE2E2"},
            {"range": [fm["dipertimbangkan_min"], fm["layak_min"]], "color": "#FEF3C7"},
            {"range": [fm["layak_min"], fm["sangat_layak_min"]], "color": "#DBEAFE"},
            {"range": [fm["sangat_layak_min"], 1], "color": "#D1FAE5"}]}))
    grafik(fig, 260)


def radar(dims: dict):
    nama = list(dims)
    fig = go.Figure(go.Scatterpolar(r=list(dims.values()) + [list(dims.values())[0]], theta=nama + [nama[0]],
                                    fill="toself", line=dict(color=BLUE), fillcolor="rgba(30,62,98,.25)"))
    fig.update_layout(polar=dict(radialaxis=dict(range=[0, 1], tickfont=dict(size=9))), showlegend=False,
                      title="Profil 4 Dimensi (0–1)")
    grafik(fig, 320)


def batang_kriteria(rincian_json):
    d = E.rincian_kriteria(rincian_json, cfg)
    fig = px.bar(d.sort_values("Persen"), x="Persen", y="Kriteria", color="Dimensi", orientation="h", text="Persen",
                 color_discrete_map=DIM_WARNA, range_x=[0, 110], title="Capaian poin per kriteria (% dari poin maksimum)",
                 hover_data=["Poin", "Maks"])
    fig.update_traces(texttemplate="%{text:.0f}%", textposition="outside")
    grafik(fig, 470)


# ======================================================================================
# INFRASTRUKTUR DATA
# ======================================================================================
@st.cache_resource
def siapkan_sistem():
    conn = E.get_conn()
    E.seed_database_jika_kosong(conn, E.load_rules())
    conn.close()
    return True


siapkan_sistem()


def q(sql, params=()):
    c = E.get_conn()
    try:
        return pd.read_sql_query(sql, c, params=params)
    finally:
        c.close()


def jalankan(fn, *a, **kw):
    """Operasi tulis dalam koneksi singkat (WAL + busy_timeout -> bebas database lock)."""
    c = E.get_conn()
    try:
        return fn(c, *a, **kw)
    finally:
        c.close()


def audit(aksi, detail=""):
    jalankan(lambda c: (E.catat_audit(c, st.session_state.get("username", "-"), aksi, detail), c.commit()))


def flash(jenis, pesan):
    st.session_state["_flash"] = (jenis, pesan)


def data_utama():
    return q("""SELECT p.no_pendaftaran, p.nik, p.nama_siswa, p.asal_sekolah, p.prodi, p.desil_dtsen, p.jarak_km,
                p.status_verifikasi, p.catatan_operator, e.skor_pakar, e.skor_saw, e.indeks_fuzzy, e.kategori_keputusan,
                e.flag_gugur, e.peringkat, e.status_peringkat, e.jumlah_data_kosong, e.keterangan, e.rincian_json,
                e.dim_c1, e.dim_c2, e.dim_c3, e.dim_c4, e.evaluated_at
                FROM calon_pendaftar p LEFT JOIN hasil_evaluasi_fdss e USING(no_pendaftaran)""")


def mask_nik(nik):
    n = str(nik or "")
    return n[:4] + "*" * max(len(n) - 6, 0) + n[-2:] if len(n) > 6 else "****"


def mask_nama(nama):
    return " ".join(w[0] + "*" * (len(w) - 1) if i else w for i, w in enumerate(str(nama).split()))


cfg = E.load_rules()
if "sinkron_dicek" not in st.session_state:  # perubahan rules_config.json -> Batch Re-Evaluation otomatis
    hasil_sync = jalankan(E.sinkronkan_jika_aturan_berubah, cfg)
    st.session_state.sinkron_dicek = True
    if hasil_sync:
        st.toast(f"Aturan berubah terdeteksi: {hasil_sync['jumlah']} pendaftar dievaluasi ulang otomatis.", icon="🔄")

for k, v in {"logged_in": False, "role": "publik", "username": "", "nama": "Pengunjung", "no_pend": None,
             "gagal_login": 0}.items():
    st.session_state.setdefault(k, v)


def butuh_peran(*roles):
    if st.session_state.role not in roles:
        st.error("Anda tidak memiliki akses ke portal ini.")
        st.stop()


# ======================================================================================
# NAVIGASI (SIDEBAR) & HEADER
# ======================================================================================
PORTAL_PUBLIK, PORTAL_LOGIN = "🌐 Portal Publik", "🔐 Masuk / Registrasi"
PORTAL_PENDAFTAR, PORTAL_OPERATOR, PORTAL_ADMIN = "🎓 Portal Calon Pendaftar", "📋 Portal Operator", "🛡️ Portal Administrator"
PORTAL_AWAL = {"pendaftar": PORTAL_PENDAFTAR, "operator": PORTAL_OPERATOR, "admin": PORTAL_ADMIN}
WARNA_ROLE = {"admin": RED, "operator": "#2563EB", "pendaftar": GREEN}

if st.session_state.get("_goto"):
    st.session_state["nav"] = st.session_state.pop("_goto")
if not st.session_state.logged_in:
    NAV = [PORTAL_PUBLIK, PORTAL_LOGIN]
elif st.session_state.role == "pendaftar":
    NAV = [PORTAL_PENDAFTAR, PORTAL_PUBLIK]
elif st.session_state.role == "operator":
    NAV = [PORTAL_OPERATOR, PORTAL_PUBLIK]
else:
    NAV = [PORTAL_ADMIN, PORTAL_OPERATOR, PORTAL_PUBLIK]
if st.session_state.get("nav") not in NAV:
    st.session_state["nav"] = NAV[0]

meta_sync = jalankan(lambda c: E.meta_get(c, "last_reevaluation", "-"))
with st.sidebar:
    st.markdown("<div class='brand'><div class='logo'>🎓</div><div><b>SPK KIP Kuliah</b>"
                "<small>Universitas Lembah Dempo</small></div></div>", unsafe_allow_html=True)
    if st.session_state.logged_in:
        st.markdown(f"<div class='userchip'><span class='role' style='background:{WARNA_ROLE[st.session_state.role]}'>"
                    f"{st.session_state.role.upper()}</span><br><b>{st.session_state.nama}</b><br>"
                    f"<span class='hint'>{st.session_state.username}</span></div>", unsafe_allow_html=True)
    else:
        st.caption("Anda masuk sebagai pengunjung publik.")
    portal = st.radio("Menu", NAV, key="nav", label_visibility="collapsed")
    st.divider()
    if st.session_state.logged_in:
        with st.expander("🔑 Ganti password"):
            pw_lama = st.text_input("Password lama", type="password", key="pw_lama")
            pw_baru = st.text_input("Password baru (min. 8 karakter)", type="password", key="pw_baru")
            if tombol("Simpan password", key="btn_pw"):
                row = q("SELECT password_hash FROM users WHERE username=?", (st.session_state.username,))
                if row.empty or not E.verifikasi_password(pw_lama, row.iloc[0].password_hash):
                    st.error("Password lama salah.")
                elif len(pw_baru) < 8:
                    st.error("Password baru minimal 8 karakter.")
                else:
                    jalankan(lambda c: (c.execute("UPDATE users SET password_hash=? WHERE username=?",
                                                  (E.hash_password(pw_baru), st.session_state.username)), c.commit()))
                    audit("GANTI_PASSWORD")
                    st.success("Password diperbarui.")
        if tombol("🚪 Keluar", key="btn_keluar"):
            for k in list(st.session_state.keys()):
                if k.startswith(("f_", "ed_")) or k in ("logged_in", "role", "username", "nama", "no_pend"):
                    del st.session_state[k]
            st.session_state["_goto"] = PORTAL_PUBLIK
            st.rerun()
    if tombol("🔄 Muat ulang data", key="btn_reload"):
        st.rerun()
    st.caption(f"Engine FDSS v{cfg['version']} • {len(cfg['struktur_kriteria'])} kriteria\n\nEvaluasi terakhir: {meta_sync}")

st.markdown(f"""<div class="hero"><h1>🎓 Sistem Pendukung Keputusan Seleksi KIP Kuliah</h1>
<p>Universitas Lembah Dempo • Fuzzy Decision Support System (FDSS) berbasis web</p>
<div class="chips"><span class="chip">Mamdani • trapmf/trimf • Centroid</span><span class="chip">15 kriteria • 4 dimensi</span>
<span class="chip">SQLite WAL</span><span class="chip">Evaluasi terakhir: {meta_sync}</span></div></div>""",
            unsafe_allow_html=True)
if "_flash" in st.session_state:
    jenis, pesan = st.session_state.pop("_flash")
    {"success": st.success, "warning": st.warning, "error": st.error}.get(jenis, st.info)(pesan)


# ======================================================================================
# PORTAL 1 - PUBLIK
# ======================================================================================
def portal_publik():
    df = data_utama()
    ev = df[df.kategori_keputusan.notna()]
    sk = q("SELECT * FROM penetapan_final ORDER BY indeks_fuzzy DESC")
    kpi_row([("Total Pendaftar", len(df), f"{len(ev)} sudah dievaluasi", BLUE),
             ("Berkas Terverifikasi", int((df.status_verifikasi == "Terverifikasi").sum()), "oleh operator", GREEN),
             ("Penerima Ditetapkan", len(sk), sk.nomor_sk.iloc[0] if len(sk) else "belum ada SK", AMBER),
             ("Gugur Administratif", int((ev.kategori_keputusan == "TIDAK MEMENUHI SYARAT").sum()), "Desil 5–10", GREY)])
    st.write("")
    t1, t2, t3, t4 = st.tabs(["🏆 Pengumuman SK", "📊 Statistik & Transparansi", "🔎 Cek Status", "🧠 Metodologi FDSS"])
    with t1:
        if sk.empty:
            st.info("Penetapan final belum dipublikasikan.")
        else:
            st.success(f"{sk.nomor_sk.iloc[0]} • ditetapkan {sk.tanggal_penetapan.iloc[0]}")
            tampil = sk[["no_pendaftaran", "nama_siswa", "prodi", "indeks_fuzzy"]].copy()
            tampil["nama_siswa"] = tampil["nama_siswa"].map(mask_nama)  # privasi
            tampil.columns = ["No. Pendaftaran", "Nama (disamarkan)", "Program Studi", "Indeks FDSS"]
            tabel(tampil, column_config={"Indeks FDSS": st.column_config.ProgressColumn(min_value=0, max_value=1, format="%.3f")})
    with t2:
        if ev.empty:
            st.warning("Belum ada data.")
        else:
            c1, c2 = st.columns(2)
            dist = ev["kategori_keputusan"].value_counts().reset_index()
            dist.columns = ["Kategori", "Jumlah"]
            with c1:
                grafik(px.pie(dist, names="Kategori", values="Jumlah", hole=.55, color="Kategori",
                              color_discrete_map=KATEGORI_WARNA, title="Distribusi Keputusan FDSS"))
            with c2:
                pr = ev.groupby(["prodi", "kategori_keputusan"]).size().reset_index(name="Jumlah")
                grafik(px.bar(pr, x="prodi", y="Jumlah", color="kategori_keputusan", color_discrete_map=KATEGORI_WARNA,
                              title="Keputusan per Program Studi", labels={"prodi": "", "kategori_keputusan": ""}))
            lolos = ev[ev.kategori_keputusan != "TIDAK MEMENUHI SYARAT"]
            fh = px.histogram(lolos, x="indeks_fuzzy", color="kategori_keputusan", nbins=25, color_discrete_map=KATEGORI_WARNA,
                              title="Distribusi Indeks Fuzzy kandidat lolos administrasi", labels={"indeks_fuzzy": "Indeks Fuzzy"})
            for nama, v in cfg["fuzzy_membership"].items():
                fh.add_vline(x=v, line_dash="dash", line_color=GREY, annotation_text=nama.replace("_min", "").replace("_", " "))
            grafik(fh)
            c3, c4 = st.columns(2)
            with c3:
                desil = ev["desil_dtsen"].value_counts().reset_index()
                desil.columns = ["Desil", "Jumlah"]
                grafik(px.bar(desil.sort_values("Desil"), x="Desil", y="Jumlah", title="Sebaran Desil DTSEN", text_auto=True,
                              color_discrete_sequence=[BLUE]))
            with c4:
                grafik(px.scatter(lolos, x="jarak_km", y="indeks_fuzzy", color="kategori_keputusan",
                                  color_discrete_map=KATEGORI_WARNA, title="Jarak Pusat Kota (KM) vs Indeks Fuzzy",
                                  labels={"jarak_km": "Jarak (KM)", "indeks_fuzzy": "Indeks", "kategori_keputusan": ""}))
            st.info(f"Rata-rata indeks kandidat lolos administrasi **{lolos.indeks_fuzzy.mean():.3f}**, median "
                    f"**{lolos.indeks_fuzzy.median():.3f}**. Kandidat Desil 5–10 dieliminasi oleh aturan veto dan tidak masuk peringkat.")
    with t3:
        st.markdown("Masukkan **Nomor Pendaftaran**. NIK dan nama ditampilkan tersamar demi privasi.")
        no = st.text_input("Nomor Pendaftaran", placeholder="contoh: KIP2026-0001", key="cek_no")
        if tombol("🔍 Periksa Status", type="primary", key="btn_cek") and no.strip():
            r = q("""SELECT p.no_pendaftaran, p.nik, p.nama_siswa, p.prodi, p.status_verifikasi, e.indeks_fuzzy,
                     e.kategori_keputusan, e.status_peringkat, f.nomor_sk FROM calon_pendaftar p
                     LEFT JOIN hasil_evaluasi_fdss e USING(no_pendaftaran)
                     LEFT JOIN penetapan_final f USING(no_pendaftaran) WHERE p.no_pendaftaran=?""", (no.strip().upper(),))
            if r.empty:
                st.error("Nomor pendaftaran tidak ditemukan.")
            else:
                r = r.iloc[0]
                n_nom = q("SELECT 1 FROM calon_penerima WHERE no_pendaftaran=?", (r.no_pendaftaran,)).shape[0]
                tahap = 1 + (r.status_verifikasi == "Terverifikasi") + pd.notna(r.indeks_fuzzy) + bool(n_nom) + pd.notna(r.nomor_sk)
                st.markdown(f"<div class='card'><b>{mask_nama(r.nama_siswa)}</b> • NIK {mask_nik(r.nik)} • {r.prodi or '-'}<br>"
                            f"{badge(r.kategori_keputusan) if r.kategori_keputusan else badge('Belum dievaluasi', GREY)} "
                            f"{badge(r.status_verifikasi, GREEN if r.status_verifikasi == 'Terverifikasi' else AMBER)}</div>",
                            unsafe_allow_html=True)
                st.write("")
                stepper(int(tahap), ["Registrasi", "Verifikasi", "Evaluasi FDSS", "Nominasi", "SK Final"])
                m = st.columns(3)
                m[0].metric("Indeks FDSS", f"{r.indeks_fuzzy:.3f}" if pd.notna(r.indeks_fuzzy) else "-")
                m[1].metric("Peringkat", r.status_peringkat if pd.notna(r.status_peringkat) else "-")
                m[2].metric("Keputusan akhir", r.nomor_sk if pd.notna(r.nomor_sk) else "Dalam proses")
    with t4:
        c1, c2 = st.columns([1.2, 1])
        with c1:
            seksi("Alur penilaian")
            st.markdown("""
1. **15 kriteria** (DTSEN, KIP/KKS, pekerjaan & penghasilan orang tua, kondisi hunian, sanitasi, tanggungan, prestasi, **jarak ke pusat kota**) diberi poin pakar.
2. Poin dikelompokkan menjadi **4 dimensi (C1–C4)** dan dinormalisasi 0–1 memakai batas **dinamis** (dibaca dari `rules_config.json`).
3. **Fuzzifikasi** tiap dimensi ke himpunan *rendah / sedang / tinggi* (trapesium & segitiga).
4. **81 aturan IF–THEN** Mamdani → agregasi → **defuzzifikasi Centroid** → *Indeks Fuzzy* 0–1.
5. Peringkat memakai *tie-breaking*; **Desil 5–10 gugur administratif** tanpa masuk peringkat.
""")
            dim = pd.DataFrame([{"Dimensi": f"{k} • {v['nama']}", "Bobot": f"{v['bobot']:.0%}"} for k, v in sorted(cfg["dimensi"].items())])
            tabel(dim)
        with c2:
            seksi("Ambang keputusan")
            fm = cfg["fuzzy_membership"]
            st.markdown(f"{badge('SANGAT LAYAK')} indeks ≥ **{fm['sangat_layak_min']:.2f}**<br>{badge('LAYAK')} ≥ **{fm['layak_min']:.2f}**<br>"
                        f"{badge('DIPERTIMBANGKAN')} ≥ **{fm['dipertimbangkan_min']:.2f}**<br>{badge('KURANG LAYAK')} di bawahnya",
                        unsafe_allow_html=True)
        U = np.linspace(0, 1, 201)
        c3, c4 = st.columns(2)
        fi, fo = go.Figure(), go.Figure()
        for nama, spec in cfg["fuzzy_mf"]["input"].items():
            fi.add_trace(go.Scatter(x=U, y=E._mf(U, spec), name=nama, mode="lines", fill="tozeroy"))
        for nama, spec in cfg["fuzzy_mf"]["output"].items():
            fo.add_trace(go.Scatter(x=U, y=E._mf(U, spec), name=nama.replace("_", " "), mode="lines", fill="tozeroy"))
        fi.update_layout(title="Fungsi keanggotaan input (tiap dimensi)", xaxis_title="skor dimensi", yaxis_title="μ")
        fo.update_layout(title="Fungsi keanggotaan output (Indeks)", xaxis_title="indeks", yaxis_title="μ")
        with c3:
            grafik(fi, 300)
        with c4:
            grafik(fo, 300)


# ======================================================================================
# LOGIN & REGISTRASI
# ======================================================================================
def masuk_sesi(username, nama, role, no_pend):
    st.session_state.update(logged_in=True, username=username, nama=nama, role=role, no_pend=no_pend, gagal_login=0)
    audit("LOGIN")
    st.session_state["_goto"] = PORTAL_AWAL[role]
    st.rerun()


def halaman_login():
    c1, c2 = st.columns([1.1, 1])
    with c1:
        t1, t2 = st.tabs(["🔑 Masuk", "📝 Registrasi Calon Pendaftar"])
        with t1:
            with st.form("login"):
                u = st.text_input("Username / Nomor Pendaftaran")
                p = st.text_input("Password", type="password")
                ok = st.form_submit_button("Masuk", type="primary", **W_FSB)
            if ok:
                if st.session_state.gagal_login >= 5:
                    st.error("Terlalu banyak percobaan gagal. Muat ulang halaman untuk mencoba lagi.")
                else:
                    row = q("SELECT username,password_hash,nama_lengkap,role,no_pendaftaran FROM users WHERE username=?",
                            (u.strip(),))
                    if not row.empty and E.verifikasi_password(p, row.iloc[0].password_hash):
                        r = row.iloc[0]
                        masuk_sesi(r.username, r.nama_lengkap, r.role, r.no_pendaftaran)
                    else:
                        st.session_state.gagal_login += 1
                        st.error(f"Username atau password salah ({st.session_state.gagal_login}/5).")
        with t2:
            with st.form("reg"):
                nama = st.text_input("Nama lengkap (sesuai KTP/Ijazah)")
                nik = st.text_input("NIK (16 digit)", max_chars=16)
                pw = st.text_input("Password (min. 8 karakter)", type="password")
                ok = st.form_submit_button("Daftar & Masuk", type="primary", **W_FSB)
            if ok:
                if not nama.strip() or len(pw) < 8 or not (nik.isdigit() and len(nik) == 16):
                    st.error("Lengkapi nama, NIK 16 digit angka, dan password minimal 8 karakter.")
                elif not q("SELECT 1 FROM calon_pendaftar WHERE nik=?", (nik,)).empty:
                    st.error("NIK sudah terdaftar. Gunakan akun yang ada.")
                else:
                    def daftar(c):
                        urut = (c.execute("SELECT COALESCE(MAX(CAST(SUBSTR(no_pendaftaran,9) AS INTEGER)),0) "
                                          "FROM calon_pendaftar").fetchone()[0]) + 1
                        no = f"KIP2026-{urut:04d}"
                        c.execute("INSERT INTO calon_pendaftar(no_pendaftaran,nik,nama_siswa,status_verifikasi,updated_at) "
                                  "VALUES(?,?,?,'Belum Melengkapi Biodata',?)", (no, nik, nama.strip().title(), E.sekarang()))
                        c.execute("INSERT INTO users(username,password_hash,nama_lengkap,role,no_pendaftaran,created_at) "
                                  "VALUES(?,?,?,'pendaftar',?,?)", (no, E.hash_password(pw), nama.strip().title(), no, E.sekarang()))
                        E.catat_audit(c, no, "REGISTRASI", "")
                        c.commit()
                        return no
                    no = jalankan(daftar)
                    flash("success", f"Registrasi berhasil. Nomor Pendaftaran Anda: **{no}**. Lengkapi formulir di bawah.")
                    masuk_sesi(no, nama.strip().title(), "pendaftar", no)
    with c2:
        st.markdown("<div class='card'><b>Peran & hak akses</b><br><br>🎓 <b>Calon Pendaftar</b> — mengisi biodata, "
                    "melihat hasil FDSS sendiri<br>📋 <b>Operator</b> — verifikasi berkas, simulasi What-If, nominasi<br>"
                    "🛡️ <b>Administrator</b> — bobot aturan, Batch Re-Evaluation, penerbitan SK</div>", unsafe_allow_html=True)
        with st.expander("Akun demo (khusus penilaian UAS)"):
            st.code("admin / adminunived2026\noperator / unived2026\nKIP2026-0001 / 123456")
            st.caption("Ganti password setelah masuk (menu di sidebar).")


# ======================================================================================
# PORTAL 2 - CALON PENDAFTAR
# ======================================================================================
JENIS_DOKUMEN = ["Kartu KIP / KKS", "Bukti DTSEN / Desil", "Surat keterangan penghasilan", "Foto rumah (tampak depan)",
                 "Foto rumah (dapur / MCK)", "Surat keterangan domisili", "Sertifikat prestasi", "Lainnya"]


def portal_pendaftar():
    butuh_peran("pendaftar")
    no = st.session_state.no_pend
    me = q("SELECT * FROM calon_pendaftar WHERE no_pendaftaran=?", (no,))
    me = me.iloc[0].to_dict() if not me.empty else {}
    ev = q("SELECT * FROM hasil_evaluasi_fdss WHERE no_pendaftaran=?", (no,))
    sk = q("SELECT nomor_sk FROM penetapan_final WHERE no_pendaftaran=?", (no,))
    nom = q("SELECT 1 FROM calon_penerima WHERE no_pendaftaran=?", (no,))
    o = cfg["opsi_valid"]

    def v(key, default=None):
        x = me.get(key)
        return default if x is None or (isinstance(x, float) and np.isnan(x)) else x

    def pilih(label, opsi, key, field, **kw):
        nilai = v(field)  # default tetap (dari DB) agar identitas widget stabil antar-rerun
        return st.selectbox(label, opsi, index=opsi.index(nilai) if nilai in opsi else 0, key=key, **kw)

    tahap = 1 + int(not ev.empty) + int(v("status_verifikasi") == "Terverifikasi") + int(not nom.empty) + int(not sk.empty)
    st.markdown(f"#### 🎓 {st.session_state.nama} &nbsp; <span class='hint'>{no}</span>", unsafe_allow_html=True)
    stepper(tahap, ["Registrasi", "Biodata & FDSS", "Verifikasi Operator", "Nominasi", "SK Final"])
    if not sk.empty:
        st.success(f"🎉 Selamat! Anda ditetapkan sebagai penerima KIP Kuliah pada {sk.iloc[0].nomor_sk}.")

    t_form, t_hasil, t_dok = st.tabs(["📝 Formulir & Pembaruan Profil", "📊 Hasil FDSS Saya", "📎 Dokumen Pendukung"])

    # ---------------- Formulir (real-time) ----------------
    with t_form:
        st.caption("Ubah isian di kiri — hasil FDSS di kanan dihitung ulang **real-time** oleh `fdss_engine.py`. "
                   "Klik *Simpan* untuk menyimpan ke database.")
        col_f, col_p = st.columns([3, 2], gap="large")
        with col_f:
            with st.container(border=True):
                seksi("A. Identitas & Administrasi")
                a, b = st.columns(2)
                nama = a.text_input("Nama lengkap", value=str(v("nama_siswa", st.session_state.nama)), key="f_nama")
                nik = b.text_input("NIK (16 digit)", value=str(v("nik", "")), max_chars=16, key="f_nik")
                sekolah = a.text_input("Asal sekolah", value=str(v("asal_sekolah", "")), key="f_sek")
                with b:
                    prodi = pilih("Program studi pilihan", o["Pilihan Prodi 1"], "f_prodi", "prodi")
                with a:
                    dtsen = pilih("Status DTSEN", o["Aktif DTSEN"], "f_dtsen", "aktif_dtsen")
                with b:
                    desil = pilih("Desil DTSEN", o["Desil DTSEN"], "f_desil", "desil_dtsen",
                                  help="Desil 5–10 otomatis tidak memenuhi syarat administratif.")
                kip = a.text_input("No. KIP (isi - bila tidak ada)", value=str(v("no_kip", "-")), key="f_kip")
                kks = b.text_input("No. KKS (isi - bila tidak ada)", value=str(v("no_kks", "-")), key="f_kks")
            with st.container(border=True):
                seksi("B. Ekonomi Orang Tua")
                a, b = st.columns(2)
                pk_ayah = [p for p in E.PEKERJAAN_OPSI if p != "Ibu Rumah Tangga"]
                with a:
                    pk_a = pilih("Pekerjaan ayah", pk_ayah, "f_pka", "pekerjaan_ayah")
                    ph_a = pilih("Penghasilan ayah", o["Penghasilan Ayah"], "f_pha", "penghasilan_ayah")
                with b:
                    pk_i = pilih("Pekerjaan ibu", E.PEKERJAAN_OPSI, "f_pki", "pekerjaan_ibu")
                    ph_i = pilih("Penghasilan ibu", o["Penghasilan Ibu"], "f_phi", "penghasilan_ibu")
            with st.container(border=True):
                seksi("C. Kondisi Hunian & Sanitasi")
                a, b = st.columns(2)
                with a:
                    rmh = pilih("Kepemilikan rumah", o["Kepemilikan Rumah"], "f_rmh", "kepemilikan_rumah")
                    tnh = pilih("Luas tanah", o["Luas Tanah"], "f_tnh", "luas_tanah")
                    air = pilih("Sumber air", o["Sumber Air"], "f_air", "sumber_air")
                with b:
                    lst = pilih("Sumber listrik", o["Sumber Listrik"], "f_lst", "sumber_listrik")
                    bgn = pilih("Luas bangunan", o["Luas Bangunan"], "f_bgn", "luas_bangunan")
                    mck = pilih("MCK", o["MCK"], "f_mck", "mck")
            with st.container(border=True):
                seksi("D. Tanggungan, Prestasi & Wilayah")
                a, b = st.columns(2)
                with a:
                    tgg = pilih("Jumlah tanggungan keluarga", o["Jumlah Tanggungan"], "f_tgg", "jumlah_tanggungan")
                with b:
                    pres = pilih("Prestasi tertinggi", o["Prestasi Siswa"], "f_pres", "prestasi_siswa")
                jarak = st.slider("Jarak rumah ke pusat kota Pagar Alam (KM)", 1.0, 60.0,
                                  float(v("jarak_km", 10.0)), 0.5, key="f_jarak",
                                  help="> 30 km prioritas tertinggi; < 5 km prioritas terendah.")
            data = {"No_Pendaftaran": no, "NIK": nik, "Nama Siswa": nama, "Asal Sekolah": sekolah, "Pilihan Prodi 1": prodi,
                    "Aktif DTSEN": dtsen, "Desil DTSEN": desil, "No. KIP": kip, "No. KKS": kks, "Pekerjaan Ayah": pk_a,
                    "Pekerjaan Ibu": pk_i, "Penghasilan Ayah": ph_a, "Penghasilan Ibu": ph_i, "Kepemilikan Rumah": rmh,
                    "Sumber Listrik": lst, "Luas Tanah": tnh, "Luas Bangunan": bgn, "Sumber Air": air, "MCK": mck,
                    "Prestasi Siswa": pres, "Jumlah Tanggungan": tgg, E.KOL_JARAK: jarak}
            if tombol("💾 Simpan Profil & Hitung Ulang Peringkat", type="primary", key="f_simpan"):
                if not nama.strip() or not sekolah.strip():
                    st.error("Nama dan asal sekolah wajib diisi.")
                elif not (nik.isdigit() and len(nik) == 16):
                    st.error("NIK harus 16 digit angka.")
                else:
                    def simpan(c):
                        E.simpan_pendaftar(c, data)  # status kembali 'Menunggu Verifikasi' karena data berubah
                        c.commit()
                        return E.reevaluasi_massal(c, cfg, no, "Pembaruan profil pendaftar")
                    jalankan(simpan)
                    flash("success", "Profil tersimpan. Hasil FDSS dan peringkat telah diperbarui; berkas menunggu verifikasi operator.")
                    st.rerun()
        with col_p:
            with st.container(border=True):
                seksi("Pratinjau FDSS real-time")
                prev = E.evaluate_applicant(data, cfg)
                if prev["Flag_Gugur"]:
                    st.error(prev["Keterangan_Pakar"])
                gauge(prev["Indeks_Fuzzy"], prev["Kategori_FDSS"], cfg["fuzzy_membership"])
                st.markdown(badge(prev["Kategori_FDSS"]), unsafe_allow_html=True)
                if not prev["Flag_Gugur"]:
                    r_est, n_est = jalankan(E.perkiraan_peringkat, prev["Indeks_Fuzzy"], no)
                    st.markdown(f"<br>Perkiraan peringkat: <b>{r_est}</b> dari {n_est} kandidat lolos administrasi", unsafe_allow_html=True)
                for d in sorted(cfg["dimensi"]):
                    st.progress(float(prev[f"Dim_{d}"]), text=f"{d} • {cfg['dimensi'][d]['nama']} ({prev[f'Dim_{d}']:.2f})")
                if prev["Jumlah_Data_Kosong"]:
                    st.warning("Ada isian yang belum terbaca; dinilai konservatif dan wajib diverifikasi.")

    # ---------------- Hasil ----------------
    with t_hasil:
        if ev.empty:
            st.info("Lengkapi dan simpan formulir terlebih dahulu untuk melihat hasil FDSS.")
        else:
            e = ev.iloc[0]
            kpi_row([("Indeks FDSS", f"{e.indeks_fuzzy:.3f}", e.kategori_keputusan, KATEGORI_WARNA.get(e.kategori_keputusan, BLUE)),
                     ("Peringkat", e.status_peringkat or "-", "di antara kandidat lolos", BLUE),
                     ("Skor pakar", f"{e.skor_pakar:.0f}", f"dari maks. {E.hitung_batas_skor(cfg)['skor_max']:.0f}", AMBER),
                     ("Verifikasi", v("status_verifikasi", "-"), "status berkas", GREEN)])
            st.write("")
            c1, c2 = st.columns(2)
            with c1:
                gauge(e.indeks_fuzzy, e.kategori_keputusan, cfg["fuzzy_membership"])
            with c2:
                radar({d: float(e[f"dim_{d.lower()}"]) for d in sorted(cfg["dimensi"])})
            batang_kriteria(e.rincian_json)
            st.caption(f"Keterangan sistem: {e.keterangan} • dievaluasi {e.evaluated_at}")

    # ---------------- Dokumen ----------------
    with t_dok:
        st.caption("Unggah bukti pendukung (PDF/JPG/PNG, maks. 3 MB per berkas) untuk membantu verifikasi operator.")
        a, b = st.columns([1, 2])
        jenis = a.selectbox("Jenis dokumen", JENIS_DOKUMEN, key="f_jenis")
        files = b.file_uploader("Pilih berkas", type=["pdf", "png", "jpg", "jpeg"], accept_multiple_files=True, key="f_files")
        if tombol("⬆️ Unggah", key="f_unggah") and files:
            try:
                for f in files:
                    jalankan(E.simpan_dokumen, no, jenis, f.name, f.getvalue())
                flash("success", f"{len(files)} berkas diunggah.")
                st.rerun()
            except ValueError as err:
                st.error(str(err))
        docs = jalankan(E.daftar_dokumen, no)
        if docs.empty:
            st.info("Belum ada dokumen diunggah.")
        else:
            tabel(docs.drop(columns=["doc_id", "path"]).rename(columns={"jenis": "Jenis", "nama_file": "Nama berkas",
                                                                        "ukuran_kb": "Ukuran (KB)", "uploaded_at": "Diunggah"}))


# ======================================================================================
# PORTAL 3 - OPERATOR KEMAHASISWAAN
# ======================================================================================
def portal_operator():
    butuh_peran("operator", "admin")
    seksi("📋 Portal Operator Kemahasiswaan")
    allx = data_utama()
    data = allx[allx.kategori_keputusan.notna()].copy()
    data["flag_gugur"] = data["flag_gugur"].fillna(0).astype(int)
    data = data.sort_values(["flag_gugur", "peringkat", "indeks_fuzzy"], ascending=[True, True, False], na_position="last")
    n_nom = q("SELECT COUNT(*) n FROM calon_penerima").n.iloc[0]
    kpi_row([("Menunggu verifikasi", int((allx.status_verifikasi == "Menunggu Verifikasi").sum()), "perlu ditinjau", AMBER),
             ("Terverifikasi", int((allx.status_verifikasi == "Terverifikasi").sum()), "siap nominasi", GREEN),
             ("Perlu visitasi", int((allx.status_verifikasi == "Perlu Visitasi").sum()), "kunjungan lapangan", "#7C3AED"),
             ("Data tidak lengkap", int((data.jumlah_data_kosong.fillna(0) > 0).sum()), "wajib dicek fisik", RED),
             ("Nominasi", int(n_nom), "di calon_penerima", BLUE)])
    st.write("")
    t1, t2, t3, t4, t5 = st.tabs(["✅ Verifikasi Berkas", "🎚️ Simulasi What-If", "🏅 Nominasi", "🏠 Visitasi Zona Abu-abu", "📂 Import Excel"])

    # ---------------- Verifikasi ----------------
    with t1:
        f1, f2, f3, f4 = st.columns([1.4, 1, 1, 1.2])
        kat = f1.multiselect("Keputusan FDSS", list(KATEGORI_WARNA), key="op_kat")
        stt = f2.selectbox("Status berkas", ["Semua"] + STATUS_VERIFIKASI, key="op_stt")
        prd = f3.multiselect("Prodi", sorted(data.prodi.dropna().unique()), key="op_prd")
        cari = f4.text_input("Cari no. / nama", key="op_cari")
        tampil = data
        if kat: tampil = tampil[tampil.kategori_keputusan.isin(kat)]
        if stt != "Semua": tampil = tampil[tampil.status_verifikasi == stt]
        if prd: tampil = tampil[tampil.prodi.isin(prd)]
        if cari: tampil = tampil[tampil.no_pendaftaran.str.contains(cari, case=False) | tampil.nama_siswa.str.contains(cari, case=False, na=False)]
        st.caption(f"{len(tampil)} dari {len(data)} pendaftar")
        tb = tampil[["peringkat", "no_pendaftaran", "nama_siswa", "prodi", "desil_dtsen", "jarak_km", "skor_pakar", "indeks_fuzzy",
                     "kategori_keputusan", "status_verifikasi", "jumlah_data_kosong"]].copy()
        tb.columns = ["Peringkat", "No. Pendaftaran", "Nama", "Prodi", "Desil", "Jarak (km)", "Skor Pakar", "Indeks", "Keputusan",
                      "Status Berkas", "Data Kosong"]
        tabel(tb, column_config={"Indeks": st.column_config.ProgressColumn(min_value=0, max_value=1, format="%.3f")}, height=300)
        unduh("⬇️ Unduh daftar (CSV)", csv_bytes(tb), "daftar_verifikasi.csv")
        if not tampil.empty:
            seksi("Detail & keputusan verifikasi")
            peta_nama = dict(zip(tampil.no_pendaftaran, tampil.nama_siswa))
            nomor = st.selectbox("Pilih pendaftar", tampil.no_pendaftaran.tolist(), key="op_pilih",
                                 format_func=lambda x: f"{x} — {peta_nama.get(x, '')}")
            b = data[data.no_pendaftaran == nomor].iloc[0]
            full = q("SELECT * FROM calon_pendaftar WHERE no_pendaftaran=?", (nomor,)).iloc[0]
            c1, c2 = st.columns([1.3, 1])
            with c1:
                prof = pd.DataFrame({"Isian": [E.DB_KE_EXCEL[k] for k in E.DB_KE_EXCEL if k not in ("nik",)],
                                     "Nilai": [str(full[k]) for k in E.DB_KE_EXCEL if k not in ("nik",)]})
                tabel(prof, height=330)
            with c2:
                st.markdown(badge(b.kategori_keputusan), unsafe_allow_html=True)
                gauge(b.indeks_fuzzy, f"Indeks • {b.status_peringkat}", cfg["fuzzy_membership"])
                if b.jumlah_data_kosong:
                    st.warning(f"Data tidak lengkap pada {int(b.jumlah_data_kosong)} isian — periksa berkas fisik.")
                st.caption(b.keterangan)
            with st.expander("Capaian poin per kriteria & dokumen pendukung"):
                batang_kriteria(b.rincian_json)
                docs = jalankan(E.daftar_dokumen, nomor)
                if docs.empty:
                    st.info("Pendaftar belum mengunggah dokumen.")
                for _, d in docs.iterrows():
                    isi = E.baca_dokumen(d.path)
                    if isi:
                        unduh(f"📎 {d.jenis} — {d.nama_file} ({d.ukuran_kb} KB)", isi, d.nama_file, "application/octet-stream")
            a1, a2 = st.columns([1, 2])
            status = a1.selectbox("Keputusan berkas", STATUS_VERIFIKASI, index=STATUS_VERIFIKASI.index(b.status_verifikasi)
                                  if b.status_verifikasi in STATUS_VERIFIKASI else 0, key=f"op_status_{nomor}")
            cat = a2.text_input("Catatan verifikasi lapangan", value=b.catatan_operator or "", key=f"op_cat_{nomor}")
            if tombol("💾 Simpan Verifikasi", type="primary", key="op_simpan"):
                def simpan(c):
                    c.execute("UPDATE calon_pendaftar SET status_verifikasi=?,catatan_operator=?,updated_at=? WHERE no_pendaftaran=?",
                              (status, cat, E.sekarang(), nomor))
                    if status != "Terverifikasi":
                        c.execute("DELETE FROM calon_penerima WHERE no_pendaftaran=?", (nomor,))
                    E.catat_audit(c, st.session_state.username, "VERIFIKASI", f"{nomor} -> {status}")
                    c.commit()
                jalankan(simpan)
                flash("success", f"Verifikasi {nomor} tersimpan: {status}.")
                st.rerun()
            with st.expander("Verifikasi massal"):
                ids = st.multiselect("Pendaftar", tampil.no_pendaftaran.tolist(), key="op_bulk_ids")
                s2 = st.selectbox("Set status", STATUS_VERIFIKASI, index=1, key="op_bulk_status")
                if tombol("Terapkan ke pilihan", key="op_bulk_go") and ids:
                    def massal(c):
                        c.executemany("UPDATE calon_pendaftar SET status_verifikasi=?,updated_at=? WHERE no_pendaftaran=?",
                                      [(s2, E.sekarang(), i) for i in ids])
                        E.catat_audit(c, st.session_state.username, "VERIFIKASI_MASSAL", f"{len(ids)} berkas -> {s2}")
                        c.commit()
                    jalankan(massal)
                    flash("success", f"{len(ids)} berkas diperbarui.")
                    st.rerun()

    # ---------------- What-If ----------------
    with t2:
        st.markdown("Geser ambang **fuzzy_membership** dan kuota untuk melihat dampak langsung pada jumlah kandidat yang lolos. "
                    "Ini **simulasi** — tidak mengubah database maupun `rules_config.json`.")
        fm0 = cfg["fuzzy_membership"]
        c1, c2, c3, c4 = st.columns(4)
        sl = c1.slider("Sangat Layak ≥", 0.50, 0.95, float(fm0["sangat_layak_min"]), 0.01, key="wi_sl")
        ly = c2.slider("Layak ≥", 0.20, 0.90, float(fm0["layak_min"]), 0.01, key="wi_ly")
        dp = c3.slider("Dipertimbangkan ≥", 0.05, 0.80, float(fm0["dipertimbangkan_min"]), 0.01, key="wi_dp")
        kuota = c4.number_input("Kuota KIP", 1, 1000, 30, key="wi_kuota")
        if not (dp < ly < sl):
            st.error("Ambang harus berurutan: Dipertimbangkan < Layak < Sangat Layak.")
        elif data.empty:
            st.info("Belum ada data evaluasi.")
        else:
            w = E.simulasi_what_if(data.rename(columns={"indeks_fuzzy": "Indeks_Fuzzy", "flag_gugur": "Flag_Gugur"}),
                                   {"sangat_layak_min": sl, "layak_min": ly, "dipertimbangkan_min": dp}, int(kuota), fm0)
            kpi_row([("Lolos (ambang aktif)", w["lolos_lama"], "Sangat Layak + Layak", BLUE),
                     ("Lolos (simulasi)", w["lolos_baru"], f"{w['lolos_baru'] - w['lolos_lama']:+d} dari aktif", GREEN if w["lolos_baru"] >= w["lolos_lama"] else RED),
                     ("Tertampung kuota", w["dalam_kuota"], f"kuota {int(kuota)}", AMBER),
                     ("Status kuota", "Terlampaui" if w["melebihi_kuota"] else "Belum penuh",
                      f"{w['melebihi_kuota']} kandidat melebihi kuota" if w["melebihi_kuota"] else f"{w['kekurangan_kuota']} kursi kosong",
                      RED if w["melebihi_kuota"] else GREEN)])
            st.write("")
            g1, g2 = st.columns(2)
            with g1:
                kb = pd.DataFrame({"Aktif": w["dist_lama"], "Simulasi": w["dist_baru"]}).fillna(0).reset_index()
                kb.columns = ["Kategori", "Aktif", "Simulasi"]
                grafik(px.bar(kb.melt("Kategori", var_name="Skenario", value_name="Jumlah"), x="Kategori", y="Jumlah",
                              color="Skenario", barmode="group", text_auto=True, title="Distribusi kategori: aktif vs simulasi",
                              color_discrete_map={"Aktif": GREY, "Simulasi": BLUE}))
            with g2:
                cur = data[data.flag_gugur == 0].sort_values("indeks_fuzzy", ascending=False).reset_index(drop=True)
                cur["Urutan"] = cur.index + 1
                fc = px.area(cur, x="Urutan", y="indeks_fuzzy", title="Kurva indeks kandidat & ambang simulasi",
                             labels={"indeks_fuzzy": "Indeks Fuzzy"})
                fc.update_traces(line_color=BLUE, fillcolor="rgba(30,62,98,.15)")
                for nilai, nm, wr in [(sl, "Sangat Layak", GREEN), (ly, "Layak", "#2563EB"), (dp, "Dipertimbangkan", AMBER)]:
                    fc.add_hline(y=nilai, line_dash="dash", line_color=wr, annotation_text=nm)
                fc.add_vline(x=int(kuota), line_color=RED, annotation_text="kuota")
                grafik(fc)
            if not w["berubah"].empty:
                st.markdown(f"**{len(w['berubah'])} kandidat berpindah kategori:**")
                tabel(w["berubah"][["no_pendaftaran", "nama_siswa", "Indeks_Fuzzy", "Kategori_Lama", "Kategori_Baru"]])
            else:
                st.success("Tidak ada kandidat yang berpindah kategori pada ambang ini.")

    # ---------------- Nominasi ----------------
    with t3:
        pool = data[(data.status_verifikasi == "Terverifikasi") & (data.flag_gugur == 0)]
        st.caption(f"{len(pool)} kandidat terverifikasi & lolos administrasi tersedia untuk dinominasikan.")
        if pool.empty:
            st.info("Belum ada kandidat terverifikasi.")
        else:
            n_top = st.number_input("Nominasikan Top-N (urut peringkat FDSS)", 1, len(pool), min(20, len(pool)), key="nom_n")
            kt = pool.head(int(n_top))[["peringkat", "no_pendaftaran", "nama_siswa", "prodi", "indeks_fuzzy", "kategori_keputusan"]]
            tabel(kt, column_config={"indeks_fuzzy": st.column_config.ProgressColumn("Indeks", min_value=0, max_value=1, format="%.3f")}, height=260)
            if tombol("📤 Ekspor Nominasi ke tabel calon_penerima", type="primary", key="nom_go"):
                n = jalankan(E.nominasikan, st.session_state.username, kt.no_pendaftaran.tolist())
                flash("success", f"{n} kandidat dinominasikan ke calon_penerima.")
                st.rerun()
        nm = q("SELECT * FROM calon_penerima ORDER BY indeks_fuzzy DESC")
        seksi(f"Daftar nominasi saat ini ({len(nm)})")
        if nm.empty:
            st.info("Belum ada nominasi.")
        else:
            tabel(nm, height=260)
            grafik(px.bar(nm.head(20), x="indeks_fuzzy", y="nama_siswa", color="prodi", orientation="h",
                          title="Top 20 nominasi").update_layout(yaxis=dict(autorange="reversed")), 520)
            unduh("⬇️ Unduh nominasi (Excel)", excel_bytes({"Nominasi": nm}), "nominasi_kip.xlsx",
                  "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

    # ---------------- Visitasi ----------------
    with t4:
        abu = data[data.kategori_keputusan == "DIPERTIMBANGKAN"].copy()
        st.markdown(f"**{len(abu)} kandidat zona abu-abu (DIPERTIMBANGKAN)** wajib verifikasi faktual lapangan (visitasi rumah).")
        if abu.empty:
            st.info("Tidak ada kandidat di zona abu-abu.")
        else:
            abu["Selisih ke Layak"] = (cfg["fuzzy_membership"]["layak_min"] - abu.indeks_fuzzy).round(4)
            abu["Prioritas"] = np.where((abu["Selisih ke Layak"] <= 0.05) | (abu.jumlah_data_kosong.fillna(0) > 0), "TINGGI", "Normal")
            abu = abu.sort_values(["Prioritas", "Selisih ke Layak"], ascending=[True, True])
            vt = abu[["Prioritas", "no_pendaftaran", "nama_siswa", "prodi", "indeks_fuzzy", "Selisih ke Layak", "jumlah_data_kosong",
                      "jarak_km", "status_verifikasi"]]
            tabel(vt, height=300, column_config={"indeks_fuzzy": st.column_config.ProgressColumn("Indeks", min_value=0, max_value=1, format="%.3f")})
            unduh("⬇️ Unduh daftar visitasi (CSV)", csv_bytes(vt), "daftar_visitasi.csv")
            tinggi = abu[abu.Prioritas == "TINGGI"].no_pendaftaran.tolist()
            ids = st.multiselect("Tandai 'Perlu Visitasi'", abu.no_pendaftaran.tolist(), default=tinggi, key="vis_ids")
            if tombol("📌 Jadwalkan visitasi", type="primary", key="vis_go") and ids:
                def tandai(c):
                    c.executemany("UPDATE calon_pendaftar SET status_verifikasi='Perlu Visitasi',updated_at=? WHERE no_pendaftaran=?",
                                  [(E.sekarang(), i) for i in ids])
                    E.catat_audit(c, st.session_state.username, "JADWAL_VISITASI", f"{len(ids)} kandidat")
                    c.commit()
                jalankan(tandai)
                flash("success", f"{len(ids)} kandidat ditandai Perlu Visitasi.")
                st.rerun()

    # ---------------- Import Excel ----------------
    with t5:
        a, b = st.columns([2, 1])
        up = a.file_uploader("Unggah Excel pendaftar (.xlsx)", type=["xlsx"], key="imp_file")
        with b:
            st.write("")
            unduh("⬇️ Unduh template Excel", excel_bytes({"Pendaftar": E.generate_dataset(5)}), "template_pendaftar_kip.xlsx",
                  "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        if up is not None:
            df_u = pd.read_excel(up)
            prof = E.profil_data(df_u)
            st.markdown(f"**Data profiling:** {len(df_u)} baris, {int(prof.Sel_Kosong.sum())} sel kosong")
            if prof.Sel_Kosong.sum():
                tabel(prof[prof.Sel_Kosong > 0].reset_index().rename(columns={"index": "Kolom"}))
            if tombol("🧹 Bersihkan, Evaluasi & Simpan", type="primary", key="imp_go"):
                bersih, lap = E.bersihkan_data(df_u, cfg)

                def simpan(c):
                    base = c.execute("SELECT COUNT(*) FROM calon_pendaftar").fetchone()[0]
                    for i, (_, r) in enumerate(bersih.iterrows()):
                        d = r.to_dict()
                        if d.get("No_Pendaftaran") in (None, E.NILAI_TIDAK_DIKETAHUI):
                            d["No_Pendaftaran"] = f"KIP2026-{base + i + 1:04d}"
                        E.simpan_pendaftar(c, d)
                    c.commit()
                    return E.reevaluasi_massal(c, cfg, st.session_state.username, f"Import Excel {len(bersih)} baris")
                jalankan(simpan)
                flash("success", f"{len(bersih)} baris diproses • sel kosong diisi: {lap['sel_diisi_tidak_diketahui']} • "
                                 f"sel dirapikan: {lap['sel_dirapikan']} • tidak ada baris dihapus.")
                st.rerun()


# ======================================================================================
# PORTAL 4 - ADMINISTRATOR
# ======================================================================================
def bersihkan_editor():
    """Reset seluruh isian editor dengan menaikkan 'versi' key widget (tanpa menghapus key widget)."""
    st.session_state["ed_ver"] = st.session_state.get("ed_ver", 0) + 1


def status_sinkron():
    tersimpan = jalankan(lambda c: E.meta_get(c, "rules_hash"))
    return tersimpan == E.hash_file(E.RULES_PATH)


def portal_admin():
    butuh_peran("admin")
    seksi("🛡️ Portal Administrator Utama")
    ev_ = st.session_state.get("ed_ver", 0)
    t0, t1, t2, t3, t4, t5 = st.tabs(["🧭 Ringkasan Sistem", "⚙️ Editor Bobot & Aturan", "📜 Penerbitan SK",
                                      "🔁 Batch Re-Evaluation", "🧾 Audit Trail", "👥 Akun & Backup"])
    # ---------------- Ringkasan ----------------
    with t0:
        c = E.get_conn()
        mode = c.execute("PRAGMA journal_mode").fetchone()[0]
        c.close()
        ukuran = os.path.getsize(E.DB_FILE) / 1024 if os.path.exists(E.DB_FILE) else 0
        sinkron = status_sinkron()
        kpi_row([("Versi aturan", cfg["version"], f"diperbarui {cfg.get('last_updated', '-')}", BLUE),
                 ("Mode database", mode.upper(), f"{ukuran:,.0f} KB", GREEN),
                 ("Backup aturan", len(E.daftar_backup_rules()), "05_SISTEM_UPDATE_AMAN", AMBER),
                 ("Sinkron aturan ↔ hasil", "Sinkron" if sinkron else "Perlu evaluasi ulang", f"evaluasi terakhir {meta_sync}",
                  GREEN if sinkron else RED)])
        st.write("")
        bs = E.hitung_batas_skor(cfg)
        a, b = st.columns(2)
        with a:
            seksi("Batas skor dinamis (dibaca dari rules_config.json)")
            rows = [{"Dimensi": f"{d} • {cfg['dimensi'][d]['nama']}", "Min": lo, "Maks": hi} for d, (lo, hi) in sorted(bs["dimensi"].items())]
            rows.append({"Dimensi": "TOTAL (SKOR_MIN / SKOR_MAX)", "Min": bs["skor_min"], "Maks": bs["skor_max"]})
            tabel(pd.DataFrame(rows))
        with b:
            seksi("Aktivitas terbaru")
            tabel(q("SELECT waktu, aktor, aksi, detail FROM audit_log ORDER BY log_id DESC LIMIT 8"))
        if not sinkron and tombol("🔁 Sinkronkan sekarang", type="primary", key="ad_sync"):
            h = jalankan(E.sinkronkan_jika_aturan_berubah, cfg)
            flash("success", f"{h['jumlah'] if h else 0} pendaftar dievaluasi ulang.")
            st.rerun()

    # ---------------- Editor ----------------
    with t1:
        st.caption("Ubah bobot secara visual. Pratinjau dampak dihitung **sebelum** disimpan. Saat disimpan, versi lama otomatis "
                   "di-backup ke `05_SISTEM_UPDATE_AMAN/backup_otomatis/` lalu seluruh pendaftar dievaluasi ulang (Batch Re-Evaluation).")
        baru = copy.deepcopy(cfg)
        with st.expander("① Bobot khusus (DTSEN, KIP, KKS) & Desil", expanded=True):
            cols = st.columns(4)
            for col, (k, lbl) in zip(cols[:3], [("aktif_dtsen", "Aktif DTSEN"), ("no_kip", "No. KIP"), ("no_kks", "No. KKS")]):
                baru["bobot_khusus"][k] = col.number_input(lbl, 0, 500, int(cfg["bobot_khusus"][k]), key=f"ed{ev_}_bk_{k}")
            dcols = st.columns(4)
            for col, d in zip(dcols, ["1", "2", "3", "4"]):
                baru["bobot_khusus"]["desil"][d] = col.number_input(f"Desil {d}", 0, 500, int(cfg["bobot_khusus"]["desil"][d]), key=f"ed{ev_}_d_{d}")
        with st.expander("② Bobot prioritas P1–P6 & ambang jarak (kriteria ke-15)"):
            pcols = st.columns(6)
            for col, p in zip(pcols, sorted(cfg["bobot_prioritas_umum"])):
                baru["bobot_prioritas_umum"][p] = col.number_input(p, 0, 200, int(cfg["bobot_prioritas_umum"][p]), key=f"ed{ev_}_bp_{p}")
            jcols = st.columns(4)
            ar, ar0 = baru["jarak_pusat_kota"]["aturan"], cfg["jarak_pusat_kota"]["aturan"]
            for i, (col, lbl, kk) in enumerate(zip(jcols, ["P1 jika > (km)", "P2 jika > (km)", "P3 jika > (km)", "P4 jika ≥ (km)"],
                                                   ["jarak_lebih_dari"] * 3 + ["jarak_minimal"])):
                ar[i][kk] = col.number_input(lbl, 0, 200, int(ar0[i][kk]), key=f"ed{ev_}_j_{i}")
        with st.expander("③ Bobot dimensi & ambang keputusan"):
            wc = st.columns(4)
            for col, d in zip(wc, sorted(cfg["dimensi"])):
                baru["dimensi"][d]["bobot"] = col.number_input(f"{d} • {cfg['dimensi'][d]['nama'][:24]}", 0.0, 1.0,
                                                               float(cfg["dimensi"][d]["bobot"]), 0.05, key=f"ed{ev_}_w_{d}")
            fc = st.columns(3)
            fm = baru["fuzzy_membership"]
            fm["sangat_layak_min"] = fc[0].slider("Sangat Layak ≥", 0.5, 0.95, float(cfg["fuzzy_membership"]["sangat_layak_min"]), 0.01, key=f"ed{ev_}_f_sl")
            fm["layak_min"] = fc[1].slider("Layak ≥", 0.2, 0.9, float(cfg["fuzzy_membership"]["layak_min"]), 0.01, key=f"ed{ev_}_f_ly")
            fm["dipertimbangkan_min"] = fc[2].slider("Dipertimbangkan ≥", 0.05, 0.8, float(cfg["fuzzy_membership"]["dipertimbangkan_min"]), 0.01, key=f"ed{ev_}_f_dp")
        with st.expander("④ Pengali bobot per kriteria (skenario afirmasi)"):
            st.caption("1,0 = bobot standar. Contoh UAS: Pekerjaan & Penghasilan Ortu 1,5; No. KIP & No. KKS 0,7; Jarak Pusat Kota 2,0.")
            mcols = st.columns(3)
            pengali = {}
            for i, nm in enumerate(cfg["struktur_kriteria"]):
                val = mcols[i % 3].number_input(nm, 0.0, 5.0, float(cfg.get("pengali_bobot", {}).get(nm, 1.0)), 0.1, key=f"ed{ev_}_m_{nm}")
                if abs(val - 1.0) > 1e-9:
                    pengali[nm] = val
            baru["pengali_bobot"] = pengali

        bs0, bs1 = E.hitung_batas_skor(cfg), E.hitung_batas_skor(baru)
        kpi_row([("SKOR_MIN dinamis", f"{bs1['skor_min']:.0f}", f"{bs1['skor_min'] - bs0['skor_min']:+.0f} vs aktif", BLUE),
                 ("SKOR_MAX dinamis", f"{bs1['skor_max']:.0f}", f"{bs1['skor_max'] - bs0['skor_max']:+.0f} vs aktif", BLUE),
                 ("Total bobot dimensi", f"{sum(d['bobot'] for d in baru['dimensi'].values()):.2f}", "harus 1,00", AMBER)])
        masalah = E.validasi_rules(baru)
        for m in masalah:
            st.error(m)
        berubah = json.dumps(baru, sort_keys=True) != json.dumps(cfg, sort_keys=True)
        if berubah and not masalah:
            seksi("Pratinjau dampak perubahan (belum disimpan)")
            bers, _ = E.bersihkan_data(jalankan(E.df_pendaftar), cfg)
            dmp = E.dampak_perubahan_aturan(bers, cfg, baru)
            kpi_row([("Kategori berpindah", len(dmp["berubah"]), f"dari {dmp['jumlah']} pendaftar", AMBER),
                     ("Rata-rata |Δ peringkat|", f"{dmp['rata_geser']:.1f}", "posisi", BLUE),
                     ("Spearman ρ", f"{dmp['rho']:.3f}", E.interpretasi_spearman(dmp["rho"]) if dmp["rho"] == dmp["rho"] else "-", GREEN),
                     ("Irisan Top-10", f"{dmp['irisan_top10']}/10", "lama vs baru", "#7C3AED")])
            if len(dmp["pergerakan"]):
                mv = dmp["pergerakan"][["No_Pendaftaran", "Nama Siswa", "Peringkat_lama", "Peringkat_baru", "Geser"]]
                tabel(mv)
        elif not berubah:
            st.info("Belum ada perubahan dari konfigurasi aktif.")
        b1, b2 = st.columns([2, 1])
        with b1:
            if tombol("💾 Simpan Aturan + Auto-Backup + Batch Re-Evaluation", type="primary", key="ed_simpan", disabled=bool(masalah) or not berubah):
                backup = E.simpan_rules_aman(baru)
                cfg2 = E.load_rules()

                def aksi(cn):
                    E.catat_audit(cn, st.session_state.username, "UBAH_ATURAN", f"backup={os.path.basename(backup or '-')}")
                    hasil = E.reevaluasi_massal(cn, cfg2, st.session_state.username, "Perubahan aturan oleh Administrator")
                    E.meta_set(cn, "rules_hash", E.hash_file(E.RULES_PATH))
                    cn.commit()
                    return hasil
                h = jalankan(aksi)
                bersihkan_editor()
                flash("success", f"Aturan disimpan. Backup: {os.path.basename(backup or '-')}. {h['jumlah']} pendaftar dievaluasi ulang ({h['waktu']}).")
                st.rerun()
        with b2:
            if tombol("↩️ Reset isian ke nilai aktif", key="ed_reset"):
                bersihkan_editor()
                st.rerun()
        with st.expander("♻️ Pulihkan dari backup"):
            daftar = E.daftar_backup_rules()
            if daftar:
                pil = st.selectbox("Pilih backup", daftar, key="ed_pilih_backup")
                if tombol("Pulihkan & Evaluasi Ulang", key="ed_restore"):
                    cfg_b = json.load(open(os.path.join(E.BACKUP_DIR, pil), encoding="utf-8"))
                    E.simpan_rules_aman(cfg_b)
                    jalankan(lambda cn: (E.reevaluasi_massal(cn, E.load_rules(), st.session_state.username, f"Restore {pil}"),
                                         E.meta_set(cn, "rules_hash", E.hash_file(E.RULES_PATH)), cn.commit()))
                    bersihkan_editor()
                    flash("success", f"Dipulihkan dari {pil}.")
                    st.rerun()
            else:
                st.caption("Belum ada backup.")
        with st.expander("📄 Lihat rules_config.json aktif"):
            st.code(json.dumps(cfg, indent=2, ensure_ascii=False), language="json")

    # ---------------- SK ----------------
    with t2:
        nom = q("""SELECT e.peringkat, c.no_pendaftaran, c.nama_siswa, c.prodi, c.indeks_fuzzy, e.kategori_keputusan
                   FROM calon_penerima c JOIN hasil_evaluasi_fdss e USING(no_pendaftaran)
                   WHERE e.flag_gugur=0 ORDER BY c.indeks_fuzzy DESC, e.skor_pakar DESC""")
        a, b = st.columns(2)
        no_sk = a.text_input("Nomor SK Rektor", "SK/042/UNIVED-KIP/2026", key="sk_no")
        kuota = b.number_input("Kuota penerima", 1, 1000, min(10, max(len(nom), 1)), key="sk_kuota")
        if nom.empty:
            st.warning("Belum ada nominasi dari Operator.")
        else:
            nom["Status"] = np.where(np.arange(len(nom)) < int(kuota), "DITETAPKAN", "Cadangan")
            tabel(nom, height=300)
            ok = st.checkbox("Saya telah memeriksa daftar penerima dan kuota di atas.", key="sk_ok")
            if tombol("🏅 Terbitkan SK & Publikasikan", type="primary", key="sk_go", disabled=not ok):
                n = jalankan(E.terbitkan_sk, st.session_state.username, no_sk, int(kuota))
                flash("success", f"{n} penerima ditetapkan pada {no_sk}.")
                st.rerun()
        fin = q("SELECT * FROM penetapan_final ORDER BY indeks_fuzzy DESC")
        if not fin.empty:
            seksi(f"SK terbit saat ini: {fin.nomor_sk.iloc[0]} ({len(fin)} penerima)")
            tabel(fin, height=240)
            unduh("⬇️ Unduh lampiran SK (Excel)", excel_bytes({"Lampiran_SK": fin}), "lampiran_sk_kip.xlsx",
                  "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

    # ---------------- Batch ----------------
    with t3:
        st.write(f"Evaluasi massal terakhir: **{meta_sync}** • status: **{'Sinkron' if status_sinkron() else 'Perlu evaluasi ulang'}**")
        if tombol("🔁 Jalankan Batch Re-Evaluation Sekarang", type="primary", key="ba_go"):
            h = jalankan(E.reevaluasi_massal, cfg, st.session_state.username, "Manual oleh Administrator")
            flash("success", f"{h['jumlah']} pendaftar dievaluasi ulang pada {h['waktu']}.")
            st.rerun()
        seksi("Riwayat evaluasi massal")
        tabel(q("SELECT waktu, aktor, detail FROM audit_log WHERE aksi='BATCH_REEVALUASI' ORDER BY log_id DESC LIMIT 15"))

    # ---------------- Audit ----------------
    with t4:
        aud = q("SELECT * FROM audit_log ORDER BY log_id DESC LIMIT 1000")
        f1, f2 = st.columns([2, 1])
        fa = f1.multiselect("Filter aksi", sorted(aud.aksi.unique()), key="au_aksi")
        fq = f2.text_input("Cari", key="au_q")
        if fa: aud = aud[aud.aksi.isin(fa)]
        if fq: aud = aud[aud.detail.str.contains(fq, case=False, na=False) | aud.aktor.str.contains(fq, case=False, na=False)]
        tabel(aud, height=420)
        unduh("⬇️ Unduh audit trail (CSV)", csv_bytes(aud), "audit_trail.csv")

    # ---------------- Akun & Backup ----------------
    with t5:
        usr = q("SELECT user_id,username,nama_lengkap,role,no_pendaftaran,created_at FROM users")
        tabel(usr, height=220)
        a, b = st.columns(2)
        with a:
            with st.form("staf"):
                seksi("Tambah staf")
                u = st.text_input("Username baru")
                n = st.text_input("Nama lengkap")
                r = st.selectbox("Peran", ["operator", "admin"])
                p = st.text_input("Password (min. 8 karakter)", type="password")
                if st.form_submit_button("Tambah", type="primary", **W_FSB):
                    if u and n and len(p) >= 8:
                        def tambah(c):
                            c.execute("INSERT OR IGNORE INTO users(username,password_hash,nama_lengkap,role,created_at) VALUES(?,?,?,?,?)",
                                      (u.strip(), E.hash_password(p), n.strip(), r, E.sekarang()))
                            E.catat_audit(c, st.session_state.username, "TAMBAH_AKUN", f"{u} ({r})")
                            c.commit()
                        jalankan(tambah)
                        flash("success", "Akun ditambahkan.")
                        st.rerun()
                    else:
                        st.error("Lengkapi data; password minimal 8 karakter.")
        with b:
            with st.form("resetpw"):
                seksi("Reset password pengguna")
                ru = st.selectbox("Pengguna", usr.username.tolist())
                rp = st.text_input("Password baru (min. 8 karakter)", type="password")
                if st.form_submit_button("Reset", **W_FSB):
                    if len(rp) >= 8:
                        jalankan(lambda c: (c.execute("UPDATE users SET password_hash=? WHERE username=?", (E.hash_password(rp), ru)), c.commit()))
                        audit("RESET_PASSWORD", ru)
                        st.success(f"Password {ru} direset.")
                    else:
                        st.error("Password minimal 8 karakter.")
        seksi("Backup & ekspor")
        d1, d2, d3 = st.columns(3)
        if os.path.exists(E.DB_FILE):
            cx = E.get_conn()
            cx.execute("PRAGMA wal_checkpoint(FULL)")
            cx.close()
            with open(E.DB_FILE, "rb") as fdb:
                with d1:
                    unduh("🛡️ Backup database (.db)", fdb.read(), f"Backup_KIP_{datetime.now():%Y%m%d_%H%M}.db", "application/octet-stream")
        with d2:
            unduh("⚙️ rules_config.json aktif", json.dumps(cfg, indent=2, ensure_ascii=False).encode("utf-8"), "rules_config.json", "application/json")
        exp = q("""SELECT p.*, e.skor_pakar, e.indeks_fuzzy, e.kategori_keputusan, e.peringkat, f.nomor_sk
                   FROM calon_pendaftar p LEFT JOIN hasil_evaluasi_fdss e USING(no_pendaftaran)
                   LEFT JOIN penetapan_final f USING(no_pendaftaran)""")
        with d3:
            unduh("📥 Ekspor seluruh data (Excel)", excel_bytes({"Database_KIP": exp}), f"Laporan_KIP_{datetime.now():%Y%m%d}.xlsx",
                  "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


# ======================================================================================
# PENGARAH HALAMAN
# ======================================================================================
if portal == PORTAL_PUBLIK:
    portal_publik()
elif portal == PORTAL_LOGIN:
    halaman_login()
elif portal == PORTAL_PENDAFTAR:
    portal_pendaftar()
elif portal == PORTAL_OPERATOR:
    portal_operator()
elif portal == PORTAL_ADMIN:
    portal_admin()

st.markdown(f"<div class='foot'>SPK KIP Kuliah • Program Studi S1 Sistem Informasi • Universitas Lembah Dempo • "
            f"UAS Sistem Pendukung Keputusan (MPP215205) • Data pada sistem ini adalah simulasi</div>", unsafe_allow_html=True)
