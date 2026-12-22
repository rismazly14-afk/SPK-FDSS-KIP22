# SPK KIP-Kuliah Universitas Lembah Dempo — FDSS Multi-Portal

Sistem Pendukung Keputusan seleksi KIP-Kuliah dengan **Fuzzy Decision Support System (Mamdani)**:
15 kriteria → 4 dimensi (C1–C4) → fuzzifikasi `trapmf/trimf` → 81 aturan (konsekuen diinterpolasi antar-himpunan output)
→ defuzzifikasi **Centroid** → Indeks_Fuzzy [0,1].

Link Streamlit: _isi setelah deploy_ • Alur kerja: **Google Colab → GitHub → Streamlit Community Cloud**

## Struktur repositori
| Berkas | Fungsi |
|---|---|
| `app.py` | Web 4 portal berbasis peran (UI) |
| `fdss_engine.py` | Mesin FDSS, data cleaning, ranking, SAW, sensitivitas, lapisan SQLite (WAL) |
| `rules_config.json` | Basis pengetahuan pakar: bobot, kriteria ke-15 (jarak), fungsi keanggotaan, ambang |
| `laporan_uas.py` | Pembangun laporan otomatis (PDF + Markdown + grafik) dari hasil notebook |
| `.streamlit/config.toml` | Tema tampilan & konfigurasi server |
| `05_SISTEM_UPDATE_AMAN/backup_otomatis/` | Backup otomatis `rules_config.json` setiap Admin menyimpan aturan |
| `UAS_Capstone_FDSS_KIP_Unived_[NIM]_[Nama].ipynb` | Notebook Colab (Tahap 1–8 + sensitivitas) |
| `Laporan_Evaluasi_Rekomendasi_UAS.pdf` / `.md` | Laporan lengkap Bagian A–D (audit, sensitivitas, FDSS vs SAW, rekomendasi) + folder `laporan_gambar/` |

## Empat portal
| Portal | Fitur utama |
|---|---|
| 🌐 **Publik** | KPI pendaftar, grafik distribusi keputusan FDSS, sebaran desil/jarak, pengumuman SK (nama disamarkan), cek status via `No_Pendaftaran` dengan **NIK tersamar**, halaman metodologi |
| 🎓 **Calon Pendaftar** | Registrasi mandiri, formulir 4 bagian dengan **pratinjau FDSS real-time** (gauge, perkiraan peringkat, 4 dimensi), simpan ke SQLite, hasil lengkap (radar & capaian per kriteria), unggah dokumen pendukung |
| 📋 **Operator** | Filter & verifikasi berkas (satuan/massal), **Simulasi What-If** (geser ambang `fuzzy_membership` + kuota, kurva indeks), ekspor nominasi ke `calon_penerima`, daftar visitasi zona abu-abu, import Excel dengan data cleaning |
| 🛡️ **Administrator** | Ringkasan sistem, **editor visual bobot** dengan **pratinjau dampak sebelum disimpan**, **auto-backup** ke `05_SISTEM_UPDATE_AMAN`, **Batch Re-Evaluation**, penerbitan SK ke `penetapan_final`, audit trail, akun & backup database |

## Perbaikan terhadap baseline (4 temuan code review)
1. **Batas skor dinamis** — `SKOR_MIN = Σ min_poin(k)`, `SKOR_MAX = Σ max_poin(k)` dihitung dari `rules_config.json` (`hitung_batas_skor`); konstanta 115/810 dihapus.
2. **Data cleaning otomatis** — profiling NaN, strip/spasi ganda, normalisasi huruf & typo (`Provensi`, `0 M2 `), nilai kosong teks → `Tidak Diketahui` (baris tidak dihapus), jarak kosong → median.
3. **Kriteria ke-15: Jarak Pusat Kota (KM)** — >30 km P1 (30), 21–30 P2 (25), 11–20 P3 (20), 5–10 P4 (15), <5 P5 (10).
4. **Fuzzy sejati** — NumPy murni (setara `skfuzzy.trapmf/trimf`), defuzzifikasi Centroid dikalibrasi dinamis ke [0,1].
5. **Tie-breaking ranking** — `rank(ascending=False, method='min')` atas Indeks_Fuzzy lalu Skor_Pakar; Desil 5–10 → `GUGUR ADMINISTRATIF`.
6. **Batch Re-Evaluation otomatis** — hash `rules_config.json` dipantau; berubah → `hasil_evaluasi_fdss` dihitung ulang + timestamp + `audit_log`.
7. **Sensitivitas & SAW** — `jalankan_sensitivitas()` (3 skenario, Spearman ρ) dan `bandingkan_fdss_saw()` (rank reversal).

## Menjalankan lokal
```bash
pip install -r requirements.txt
streamlit run app.py
```
Database SQLite (mode WAL) dibuat otomatis dan diisi 120 data simulasi saat pertama dijalankan.

## Deploy ke Streamlit Community Cloud
1. Push repositori ke GitHub. 2. share.streamlit.io → *New app* → repositori, branch `main`, file `app.py`. 3. Salin URL ke README ini.

## Akun demo (ganti sebelum produksi)
`admin / adminunived2026` • `operator / unived2026` • `KIP2026-0001 / 123456`
Password disimpan dengan PBKDF2-SHA256 + salt; setiap pengguna dapat mengganti password dari sidebar.

> Catatan: sistem berkas Streamlit Community Cloud bersifat sementara. Unduh backup `.db` dari Portal Administrator secara berkala.
> `scikit-fuzzy` bersifat opsional (validasi silang di notebook); aplikasi memakai NumPy murni agar deploy ringan dan stabil.
