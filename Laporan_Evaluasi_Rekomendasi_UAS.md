# Laporan Evaluasi & Rekomendasi UAS — SPK KIP-Kuliah Universitas Lembah Dempo (FDSS)
**Mahasiswa:** ISI NAMA  
**NIM:** ISI_NIM  
**Mata kuliah:** Sistem Pendukung Keputusan (MPP215205) • 3 SKS  
**Dosen pengampu:** Idi Hermansyah, S.Kom., M.Kom  
**Tanggal laporan:** 22-12-2026  
**Repositori:** SPK-FDSS-KIP-UNIVED (GitHub)  
**Aplikasi web:** Streamlit Community Cloud


## Ringkasan Hasil

Laporan ini menjawab seluruh butir Bagian A–D soal UAS secara berurutan. Seluruh angka dihitung dari dataset simulasi sebanyak **150 pendaftar** yang dibuat generator pada notebook, sehingga konsisten dengan kode (`fdss_engine.py`), web Streamlit, dan notebook. Angka dapat berbeda antar-simulasi; yang dinilai adalah kelengkapan dan kebenaran jawaban.

**Tabel 1. Ringkasan indikator utama**

| Indikator | Nilai |
|---|---|
| Pendaftar / lolos administrasi / gugur (Desil 5–10) | 150 / 129 / 21 |
| Kategori FDSS (lolos administrasi) | Sangat Layak: 16, Layak: 59, Dipertimbangkan: 44, Kurang Layak: 10 |
| SKOR_MIN / SKOR_MAX dinamis (15 kriteria) | 140 / 840 |
| Korelasi Spearman ρ antar-skenario | 0.974 – 0.989 (sangat stabil) |
| Korelasi Spearman ρ FDSS vs SAW / irisan Top-10 | 0.858 / 4 dari 10 |
| Kuota inti / kuota maksimum yang direkomendasikan | 15 / 72 |
| Kandidat zona abu-abu (DIPERTIMBANGKAN) untuk visitasi | 44 |


## 1. Pendahuluan & Arsitektur Sistem


### 1.1 Studi kasus & tujuan

Peran: Lead Decision Systems Engineer Universitas Lembah Dempo. Purwarupa baseline (FDSS KIP-Kuliah berbasis web, 8 tahap) diaudit, dimodifikasi, dan diuji. Tujuan: (1) menutup empat celah teknis hasil code review; (2) membangun mesin fuzzy sejati dengan 15 kriteria; (3) menyediakan web empat portal; (4) menguji sensitivitas dan menyusun rekomendasi bagi pimpinan.


### 1.2 Lima belas kriteria & empat dimensi

**Tabel 2. Struktur kriteria dibaca dari rules_config.json**

| Kriteria | Dimensi | Jenis | Poin (min–maks) |
|---|---|---|---|
| Aktif DTSEN | C1 – Administrasi & Desil DTSEN | kartu/status | 0 – 100 |
| Desil DTSEN | C1 – Administrasi & Desil DTSEN | desil | 0 – 150 |
| No. KIP | C1 – Administrasi & Desil DTSEN | kartu/status | 0 – 100 |
| No. KKS | C1 – Administrasi & Desil DTSEN | kartu/status | 0 – 100 |
| Pekerjaan Ortu | C2 – Kerentanan Ekonomi Orang Tua | tingkat prioritas | 10 – 60 |
| Penghasilan Ortu | C2 – Kerentanan Ekonomi Orang Tua | tingkat prioritas | 20 – 60 |
| Kepemilikan Rumah | C3 – Kondisi Fisik Hunian & Sanitasi | tingkat prioritas | 15 – 30 |
| Sumber Listrik | C3 – Kondisi Fisik Hunian & Sanitasi | tingkat prioritas | 15 – 30 |
| Luas Tanah | C3 – Kondisi Fisik Hunian & Sanitasi | tingkat prioritas | 10 – 30 |
| Luas Bangunan | C3 – Kondisi Fisik Hunian & Sanitasi | tingkat prioritas | 10 – 30 |
| Sumber Air | C3 – Kondisi Fisik Hunian & Sanitasi | tingkat prioritas | 15 – 30 |
| MCK | C3 – Kondisi Fisik Hunian & Sanitasi | tingkat prioritas | 20 – 30 |
| Prestasi Siswa | C4 – Beban Tanggungan, Prestasi, & Jarak Wilayah | tingkat prioritas | 10 – 30 |
| Jumlah Tanggungan | C4 – Beban Tanggungan, Prestasi, & Jarak Wilayah | tingkat prioritas | 5 – 30 |
| Jarak Pusat Kota | C4 – Beban Tanggungan, Prestasi, & Jarak Wilayah | tingkat prioritas | 10 – 30 |

**Tabel 3. Empat dimensi FDSS**

| Dimensi | Nama | Bobot dimensi (FDSS) | Rentang poin |
|---|---|---|---|
| C1 | Administrasi & Desil DTSEN | 35% | 0 – 450 |
| C2 | Kerentanan Ekonomi Orang Tua | 25% | 30 – 120 |
| C3 | Kondisi Fisik Hunian & Sanitasi | 25% | 85 – 180 |
| C4 | Beban Tanggungan, Prestasi, & Jarak Wilayah | 15% | 25 – 90 |


### 1.3 Arsitektur 8 tahap & empat portal

![Gambar 1. Arsitektur sistem: pipeline 8 tahap dan empat portal berbasis peran](./laporan_gambar/fig_arsitektur.png)
*Gambar 1. Arsitektur sistem: pipeline 8 tahap dan empat portal berbasis peran*


### 1.4 Peta jawaban soal → bagian laporan → kode

**Tabel 4. Pemetaan butir soal**

| Butir | Pertanyaan | Dijawab di | Implementasi |
|---|---|---|---|
| A.1 | Audit hardcoded SKOR_MIN/MAX + rumus dinamis | Bagian 2.1–2.2 | hitung_batas_skor() |
| A.2 | FDSS vs SAW vs TOPSIS | Bagian 2.3 | evaluate_dataframe(), hitung_saw() |
| B.1 | Data profiling & cleaning | Bagian 3.1 | profil_data(), bersihkan_data() |
| B.2 | Kriteria ke-15 Jarak Pusat Kota | Bagian 3.2 | _tier_jarak(), rules_config.json |
| B.3 | Fuzzy sejati trapmf/trimf + Centroid | Bagian 3.3 | trapmf(), trimf(), inferensi_fuzzy() |
| B.4 | Tie-breaking ranking | Bagian 3.4 | beri_peringkat() |
| B.5 | Sinkron DB WAL + audit trail | Bagian 3.5 | reevaluasi_massal(), sinkronkan_jika_aturan_berubah() |
| C.1–C.4 | Web empat portal | Bagian 4 | app.py |
| D.1 | Sensitivitas 3 skenario + Spearman | Bagian 5.1 | jalankan_sensitivitas() |
| D.2 | FDSS vs SAW + rank reversal | Bagian 5.2 | bandingkan_fdss_saw() |
| D.3 | Executive Summary | Bagian 5.3 | notebook, sel D.3 |


## 2. BAGIAN A — Code Review, Diagnostik & Audit Arsitektur


### 2.1 Audit logika matematis & kerentanan hardcoded (A.1)

Baseline menghitung `indeks = clip((skor − 115) / (810 − 115), 0, 1)`. Konstanta 115 dan 810 hanyalah hasil penjumlahan bobot pada saat kode ditulis, bukan turunan dari `rules_config.json`. Kerentanannya secara teknis:

- **Saturasi atas (clip).** Bila Admin menaikkan bobot (mis. `no_kip` 100→150) atau menambah kriteria, skor riil dapat melampaui 810. Semua skor di atas batas dipotong menjadi indeks 1,0 sehingga **kandidat berbeda mendapat indeks sama** dan informasi pembeda hilang.
- **Bias skala saat kriteria ditambah.** Penyebut tetap, pembilang bertambah: seluruh indeks naik tanpa dasar dan ambang 0,75/0,55/0,40 bergeser diam-diam.
- **Bias bawah saat bobot diturunkan.** Skor maksimum riil < 810 sehingga indeks 1,0 tak pernah tercapai dan kategori SANGAT LAYAK sulit terbentuk.
- **Skala tidak komparabel.** Dua konfigurasi bobot memakai penyebut yang sama sehingga analisis sensitivitas (Bagian D) menjadi tidak valid.

**Bukti pada data simulasi.** Pada konfigurasi standar (15 kriteria) skor pakar tertinggi adalah **785** dan **0 kandidat** melewati 810, sehingga saturasi belum tampak. Namun bila bobot `no_kip` dinaikkan menjadi 150 (contoh pada soal), skor tertinggi menjadi **835** dan **1 kandidat** melampaui 810. Pada rumus baseline skornya dipotong menjadi indeks 1,0 sehingga keunggulan **25 poin** hilang dan ia tidak dapat dibedakan dari kandidat yang bernilai tepat 810; rumus dinamis tetap membedakannya (Tabel 5).

**Tabel 5. Saturasi baseline vs indeks dinamis (bobot no_kip dinaikkan menjadi 150)**

| Skor | Indeks baseline (115–810) | Indeks dinamis (140–890, bobot KIP 150) |
|---|---|---|
| 810 | 1 | 0.8933 |
| 860 | 1 | 0.96 |
| 890 | 1 | 1 |

**Tabel 6. Batas skor berubah mengikuti skenario bobot; konstanta baseline tidak**

| Skenario bobot | SKOR_MIN dinamis | SKOR_MAX dinamis | Konstanta baseline |
|---|---|---|---|
| S1 Baseline | 140.0 | 840.0 | 115 / 810 |
| S2 Afirmasi Ekonomi Ekstrem | 155.0 | 840.0 | 115 / 810 |
| S3 Afirmasi Wilayah Pelosok | 150.0 | 870.0 | 115 / 810 |


### 2.2 Rumus SKOR_MIN dan SKOR_MAX dinamis (A.1)

Misalkan K = himpunan kriteria pada `cfg['struktur_kriteria']`; T_k = himpunan tingkat prioritas kriteria k; w_t = bobot tingkat t (`bobot_prioritas_umum`); a_k = jumlah anggota (ayah+ibu = 2, lainnya 1); m_k = pengali bobot skenario (default 1).

> **SKOR_MIN = Σ_k  m_k · a_k · min_{t ∈ T_k} w_t**

> **SKOR_MAX = Σ_k  m_k · a_k · max_{t ∈ T_k} w_t**

Kriteria kartu/status (DTSEN, KIP, KKS): min = 0, maks = bobot di `bobot_khusus`. Desil: min = 0, maks = bobot desil tertinggi. Per dimensi d: x_d = clip((S_d − S_d_min) / (S_d_max − S_d_min), 0, 1), dengan penjumlahan terbatas pada kriteria dimensi d.

**Tabel 7. Penerapan rumus pada konfigurasi standar (dibaca langsung dari cfg)**

| Kriteria | Dimensi | Min | Maks |
|---|---|---|---|
| Aktif DTSEN | C1 | 0 | 100 |
| Desil DTSEN | C1 | 0 | 150 |
| No. KIP | C1 | 0 | 100 |
| No. KKS | C1 | 0 | 100 |
| Pekerjaan Ortu | C2 | 10 | 60 |
| Penghasilan Ortu | C2 | 20 | 60 |
| Kepemilikan Rumah | C3 | 15 | 30 |
| Sumber Listrik | C3 | 15 | 30 |
| Luas Tanah | C3 | 10 | 30 |
| Luas Bangunan | C3 | 10 | 30 |
| Sumber Air | C3 | 15 | 30 |
| MCK | C3 | 20 | 30 |
| Prestasi Siswa | C4 | 10 | 30 |
| Jumlah Tanggungan | C4 | 5 | 30 |
| Jarak Pusat Kota | C4 | 10 | 30 |
| TOTAL | - | 140 | 840 |

Contoh: SKOR_MAX = 100 + 150 + 100 + 100 + 60 + 60 + 30 + 30 + 30 + 30 + 30 + 30 + 30 + 30 + 30 = **840**. Tanpa kriteria ke-15, rumus yang sama menghasilkan SKOR_MAX = **810** (cocok dengan konstanta baseline 810) dan SKOR_MIN = **130**, berbeda dari konstanta 115 pada baseline. Selisih ini menunjukkan konstanta hardcoded tidak dapat diverifikasi terhadap konfigurasi bobot dan karenanya berisiko.


#### Ringkasan audit empat temuan code review

**Tabel 8. Status perbaikan temuan audit**

| Temuan | Dampak | Perbaikan | Lokasi kode |
|---|---|---|---|
| 1. Fuzzifikasi masih min-max linear; SKOR_MAX hardcoded | Indeks linear, bukan fuzzy sejati; batas tak dinamis | trapmf/trimf, 81 aturan Mamdani, Centroid; batas skor dinamis | inferensi_fuzzy(), hitung_batas_skor() |
| 2. NaN/typo lapangan tidak ditangani | Skor bias / kategori gagal terdeteksi | Profiling NaN, strip, normalisasi huruf & ejaan, isi 'Tidak Diketahui', imputasi median jarak | profil_data(), bersihkan_data() |
| 3. Tidak ada sensitivitas & komparasi metode | Stabilitas peringkat tak teruji | 3 skenario bobot, Spearman ρ, FDSS vs SAW, rank reversal | jalankan_sensitivitas(), bandingkan_fdss_saw() |
| 4. Peringkat tie tidak adil; tak ada What-If | Peringkat berbasis index+1 tanpa menangani skor kembar | rank(method='min') atas indeks lalu skor; gugur ≠ peringkat; What-If interaktif | beri_peringkat(), simulasi_what_if(), app.py |


### 2.3 Evaluasi ketepatan metode: FDSS vs SAW vs TOPSIS (A.2)

**Ambiguitas batas penghasilan & kondisi hunian.** Kategori seperti 'Rp 2.500.000' versus 'Rp 2.500.001' atau 'Sederhana' versus 'Menengah' adalah variabel linguistik tanpa batas tegas. SAW dan TOPSIS memperlakukan skor kriteria sebagai bilangan tegas yang dijumlahkan (SAW) atau diukur jaraknya ke solusi ideal (TOPSIS), sehingga perbedaan satu langkah tingkat selalu bernilai konstan dan kekurangan pada satu dimensi dapat ditutup penuh oleh dimensi lain (*fully compensatory*).

FDSS memetakan skor tiap dimensi ke himpunan *rendah/sedang/tinggi* yang saling tumpang-tindih, lalu memutuskan melalui 81 aturan IF–THEN. Akibatnya: (1) respons indeks bersifat **non-linier dan bergantung posisi** terhadap perubahan dimensi (Gambar 2, Tabel 9); (2) pengaruh dimensi dikendalikan **bobot dimensi eksplisit** dan aturan, bukan oleh banyaknya poin yang kebetulan dimiliki suatu dimensi; (3) logikanya dapat dijelaskan (aturan IF–THEN) kepada pendaftar dan Rektorat; (4) TOPSIS rentan *rank reversal* ketika alternatif ditambah atau dikurangi, sedangkan indeks FDSS dihitung per kandidat secara independen.

![Gambar 2. Respons indeks terhadap C2 (dimensi lain = median data): FDSS non-linier vs SAW linier](./laporan_gambar/fig_respon.png)
*Gambar 2. Respons indeks terhadap C2 (dimensi lain = median data): FDSS non-linier vs SAW linier*

**Tabel 9. Efek satu langkah tingkat (P3→P4 = 5 poin) pada C2 di berbagai posisi**

| Posisi C2 (x) | ΔIndeks SAW (konstan) | ΔIndeks FDSS |
|---|---|---|
| 0.1 | 0.0071 | 0 |
| 0.3 | 0.0071 | 0.0227 |
| 0.5 | 0.0071 | 0.0354 |
| 0.7 | 0.0071 | 0.0239 |
| 0.9 | 0.0071 | 0 |

Satu langkah tingkat selalu menggeser skor SAW sebesar 0.0071, sedangkan pada FDSS efeknya bergantung posisi C2: terbesar pada x = 0.5 (0.0354, sekitar 5.0× SAW) dan hanya 0.0000 pada x = 0.9. FDSS tidak memperlakukan setiap langkah tingkat sama: sensitif di zona transisi (sedang) dan tumpul di ujung ekstrem, sesuai sifat himpunan yang tumpang-tindih.

> **Batasan yang perlu dinyatakan secara jujur.** Pada implementasi ini fuzzifikasi dilakukan pada level **dimensi**; penetapan tingkat prioritas tiap kriteria (mis. batas Rp 2.500.000) masih tegas. Penghalusan di level kriteria (MF atas penghasilan dalam rupiah) adalah pengembangan lanjutan yang layak. Bobot dimensi dan bentuk kurva keanggotaan adalah **asumsi pakar** yang perlu divalidasi (mis. AHP/Delphi) sebelum dipakai untuk keputusan nyata.


## 3. BAGIAN B — Modifikasi Engine FDSS & Pipeline Data


### 3.1 Data profiling & data cleaning otomatis (B.1)

Modul `profil_data()` mendeteksi sel kosong; `bersihkan_data()` merapikan spasi (`strip`, spasi ganda), menyeragamkan huruf dan ejaan terhadap opsi baku (alias typo + pencocokan `difflib`), mengisi kolom teks kosong dengan **'Tidak Diketahui'** tanpa menghapus baris, dan mengimputasi jarak kosong dengan median. Pada dataset lapangan simulasi (150 baris): **49 sel kosong** terdeteksi, **44 sel dirapikan**, **42 sel diisi 'Tidak Diketahui'**, **7 nilai jarak diimputasi** (median 28.0 km). Tidak ada baris yang dihapus.

![Gambar 3. Sel kosong per kolom sebelum cleaning](./laporan_gambar/fig_cleaning.png)
*Gambar 3. Sel kosong per kolom sebelum cleaning*

**Tabel 10. Contoh transformasi cleaning (sebelum → sesudah)**

| Kolom | Sebelum | Sesudah |
|---|---|---|
| Nama Siswa | '  calon   mahasiswa  30' | 'Calon Mahasiswa 30' |
| Desil DTSEN | nan | 'Tidak Diketahui' |
| Pekerjaan Ayah | nan | 'Tidak Diketahui' |
| Penghasilan Ibu | nan | 'Tidak Diketahui' |
| Kepemilikan Rumah | '  milik   SENDIRI ' | 'Milik Sendiri' |
| Luas Tanah | '0 M2 ' | 'Tidak Memiliki Tanah (0 M2)' |
| Sumber Air | nan | 'Tidak Diketahui' |
| MCK | nan | 'Tidak Diketahui' |
| Prestasi Siswa | 'Tingkat Provensi' | 'Tingkat Provinsi' |

Nilai kosong pada kriteria dinilai **konservatif** (poin tingkat terendah) dan ditandai pada `Keterangan_Pakar` serta kolom `Jumlah_Data_Kosong` agar tidak menaikkan skor secara bias; terdapat **40 kandidat** dengan data tidak lengkap yang wajib diverifikasi berkas.


### 3.2 Kriteria ke-15: Jarak Pusat Kota (B.2)

**Tabel 11. Aturan kriteria ke-15 di rules_config.json**

| Jarak ke pusat kota | Prioritas | Poin |
|---|---|---|
| > 30 km | Prioritas Utama (P1) | 30 |
| 21–30 km | Prioritas Kedua (P2) | 25 |
| 11–20 km | Prioritas Ketiga (P3) | 20 |
| 5–10 km | Prioritas Keempat (P4) | 15 |
| < 5 km | Prioritas Kelima (P5) | 10 |

![Gambar 4. Sebaran jarak dan rata-rata indeks per tingkat jarak](./laporan_gambar/fig_jarak.png)
*Gambar 4. Sebaran jarak dan rata-rata indeks per tingkat jarak*

Kriteria ini masuk ke dimensi C4 dan otomatis ikut dalam SKOR_MAX dinamis (kenaikan +30 poin). Makin jauh domisili dari pusat kota Pagar Alam, makin tinggi prioritas afirmasi wilayah.


### 3.3 Mesin inferensi fuzzy sejati & defuzzifikasi Centroid (B.3)

Alur: (1) skor tiap dimensi C1–C4 dinormalisasi ke [0,1] dengan batas dinamis; (2) **fuzzifikasi** dengan `trapmf` (rendah, tinggi) dan `trimf` (sedang); (3) **81 aturan** Mamdani (AND = min); konsekuen tiap aturan ditempatkan pada posisi r = 4·Σ(w_d·level_d)/2 di antara lima himpunan output (derajat dibagi ke dua himpunan bertetangga bila r tak bulat); (4) agregasi (max); (5) **defuzzifikasi Centroid**; (6) kalibrasi ke [0,1] memakai centroid skenario ekstrem (seluruh dimensi = 0 dan = 1).

![Gambar 5. Fungsi keanggotaan input dan output](./laporan_gambar/fig_mf.png)
*Gambar 5. Fungsi keanggotaan input dan output*

**Tabel 12. Parameter fungsi keanggotaan (rules_config.json)**

| Himpunan | Tipe | Parameter |
|---|---|---|
| input: rendah | trapmf | [0.0, 0.0, 0.25, 0.5] |
| input: sedang | trimf | [0.25, 0.5, 0.75] |
| input: tinggi | trapmf | [0.5, 0.75, 1.0, 1.0] |
| output: sangat rendah | trapmf | [0.0, 0.0, 0.1, 0.3] |
| output: rendah | trimf | [0.1, 0.3, 0.5] |
| output: sedang | trimf | [0.3, 0.5, 0.7] |
| output: tinggi | trimf | [0.5, 0.7, 0.9] |
| output: sangat tinggi | trapmf | [0.7, 0.9, 1.0, 1.0] |


#### Contoh perhitungan langkah demi langkah — KIP2026-0062

Dimensi ternormalisasi: C1 = 0.556, C2 = 0.667, C3 = 0.789, C4 = 0.385.

**Tabel 13. Derajat keanggotaan μ tiap dimensi**

| Dimensi | rendah | sedang | tinggi |
|---|---|---|---|
| C1 | 0 | 0.778 | 0.222 |
| C2 | 0 | 0.333 | 0.667 |
| C3 | 0 | 0 | 1 |
| C4 | 0.462 | 0.538 | 0 |

**Tabel 14. Enam aturan dengan kekuatan tertinggi dari 8 aturan yang aktif**

| Anteseden (AND = min) | Kekuatan α | Posisi konsekuen r (0–4) | Himpunan output |
|---|---|---|---|
| C1=sedang, C2=tinggi, C3=tinggi, C4=sedang | 0.5384 | 3 | tinggi |
| C1=sedang, C2=tinggi, C3=tinggi, C4=rendah | 0.4616 | 2.7 | sedang + tinggi |
| C1=sedang, C2=sedang, C3=tinggi, C4=sedang | 0.3332 | 2.5 | sedang + tinggi |
| C1=sedang, C2=sedang, C3=tinggi, C4=rendah | 0.3332 | 2.2 | sedang + tinggi |
| C1=tinggi, C2=sedang, C3=tinggi, C4=rendah | 0.2224 | 2.9 | sedang + tinggi |
| C1=tinggi, C2=sedang, C3=tinggi, C4=sedang | 0.2224 | 3.2 | tinggi + sangat tinggi |

Centroid agregasi = **0.6559**; centroid ekstrem: batas bawah = 0.1070, batas atas = 0.8930. Indeks = (centroid − bawah)/(atas − bawah) = **0.6983**, sama dengan keluaran engine (**0.6983**).

**Validasi silang dengan scikit-fuzzy:** scikit-fuzzy tidak terpasang pada lingkungan ini sehingga validasi silang dilewati (mesin memakai NumPy murni).

![Gambar 6. Distribusi Indeks Fuzzy, hubungan dengan skor pakar, dan jumlah kandidat per kategori](./laporan_gambar/fig_distribusi.png)
*Gambar 6. Distribusi Indeks Fuzzy, hubungan dengan skor pakar, dan jumlah kandidat per kategori*

Indeks kandidat lolos berada pada rentang [0.1069, 1.0000] (valid dalam [0,1]). Korelasi Spearman skor pakar vs indeks = 0.858: monoton tetapi tidak identik, karena FDSS mengaplikasikan bobot dimensi dan aturan non-linier.


### 3.4 Pemeringkatan dengan tie-breaking (B.4)

Kandidat lolos (`Flag_Gugur == False`) diperingkat dengan `rank(ascending=False, method='min')` pada kunci komposit **Indeks_Fuzzy (4 desimal) lalu Skor_Pakar**; skor yang benar-benar kembar mendapat peringkat sama dan peringkat berikutnya melompat (1, 1, 3). Kandidat Desil 5–10 berstatus **'GUGUR ADMINISTRATIF'** tanpa peringkat sehingga tidak merusak urutan kandidat valid. Pada data ini: 129 kandidat berperingkat, 21 gugur, dan 0 kandidat berbagi peringkat.

**Tabel 15. Ilustrasi tie-breaking (data buatan): indeks kembar dipisahkan skor pakar; yang benar-benar kembar berbagi peringkat**

| Indeks_Fuzzy | Skor_Pakar | Flag_Gugur | Peringkat | Status_Peringkat |
|---|---|---|---|---|
| 0.5 | 300 | 0 | 1 | PERINGKAT 1 |
| 0.5 | 300 | 0 | 1 | PERINGKAT 1 |
| 0.5 | 280 | 0 | 3 | PERINGKAT 3 |
| 0.4 | 200 | 0 | 4 | PERINGKAT 4 |
| 0 | 500 | 1 | - | GUGUR ADMINISTRATIF |

**Tabel 16. Top-10 kandidat FDSS (skenario baseline)**

| Rank | No. Pendaftaran | Nama | Skor Pakar | Indeks | Kategori |
|---|---|---|---|---|---|
| 1 | KIP2026-0144 | Calon Mahasiswa 144 | 785 | 1 | SANGAT LAYAK |
| 2 | KIP2026-0119 | Calon Mahasiswa 119 | 685 | 0.9641 | SANGAT LAYAK |
| 3 | KIP2026-0135 | Calon Mahasiswa 135 | 660 | 0.8699 | SANGAT LAYAK |
| 4 | KIP2026-0089 | Calon Mahasiswa 89 | 665 | 0.8503 | SANGAT LAYAK |
| 5 | KIP2026-0019 | Calon Mahasiswa 19 | 705 | 0.8425 | SANGAT LAYAK |
| 6 | KIP2026-0142 | Calon Mahasiswa 142 | 755 | 0.8404 | SANGAT LAYAK |
| 7 | KIP2026-0094 | Calon Mahasiswa 94 | 595 | 0.8119 | SANGAT LAYAK |
| 8 | KIP2026-0132 | Calon Mahasiswa 132 | 630 | 0.7993 | SANGAT LAYAK |
| 9 | KIP2026-0035 | Calon Mahasiswa 35 | 650 | 0.7902 | SANGAT LAYAK |
| 10 | KIP2026-0116 | Calon Mahasiswa 116 | 645 | 0.7857 | SANGAT LAYAK |


### 3.5 Sinkronisasi SQLite (WAL) & audit trail (B.5)

Database berjalan pada mode **WAL** (`busy_timeout` 30 detik) sehingga pembacaan portal publik tidak terblokir oleh penulisan. Lima tabel inti: `calon_pendaftar`, `hasil_evaluasi_fdss`, `calon_penerima`, `penetapan_final`, `users`; tabel pendukung: `sistem_meta`, `audit_log`, `dokumen_pendaftar`. `sinkronkan_jika_aturan_berubah()` membandingkan hash SHA-256 `rules_config.json` dengan `sistem_meta`; bila berbeda, **Batch Re-Evaluation** menghitung ulang seluruh pendaftar ke `hasil_evaluasi_fdss` (UPSERT, data pendaftar tidak dihapus) dan mencatat timestamp terakhir.

**Tabel 17. Demonstrasi sinkronisasi otomatis**

| Langkah | Hasil | Timestamp |
|---|---|---|
| Evaluasi awal | 150 pendaftar | 2026-12-22 12:36:26 |
| Perubahan aturan oleh Admin (P1: 30→40, P2: 25→28) | backup otomatis: rules_config_backup_20261222_123626.json | - |
| Batch Re-Evaluation otomatis terpicu | 150 pendaftar; 129 indeks berubah | 2026-12-22 12:36:26 |

**Tabel 18. Cuplikan audit_log**

| waktu | aktor | aksi | detail |
|---|---|---|---|
| 2026-12-22 12:36:26 | sistem | BATCH_REEVALUASI | Perubahan rules_config.json terdeteksi otomatis / 150 pendaftar / aturan v4.0.0-UAS |
| 2026-12-22 12:36:26 | colab | BATCH_REEVALUASI | Evaluasi awal / 150 pendaftar / aturan v4.0.0-UAS |


## 4. BAGIAN C — Aplikasi Web Interaktif Streamlit (4 Portal)

Aplikasi (`app.py`) hanya mengurus antarmuka; seluruh perhitungan dan akses data berada di `fdss_engine.py`. Deploy melalui GitHub ke Streamlit Community Cloud (tautan diisi setelah deploy).

**Tabel 19. Pemenuhan butir Bagian C**

| Portal (butir soal) | Fitur yang diimplementasikan |
|---|---|
| C.1 Publik & Transparansi | KPI pendaftar; grafik distribusi keputusan FDSS; pengumuman SK dengan nama tersamar; cek status via No_Pendaftaran dengan NIK tersamar; halaman metodologi |
| C.2 Calon Pendaftar | Registrasi mandiri; formulir 4 bagian dengan **pratinjau FDSS real-time** (gauge, perkiraan peringkat, 4 dimensi); simpan ke SQLite; hasil & radar; unggah dokumen |
| C.3 Operator Kemahasiswaan | Verifikasi berkas (satuan/massal) + dokumen; **Simulasi What-If** (geser ambang fuzzy_membership + kuota, kurva indeks); ekspor nominasi ke `calon_penerima`; daftar visitasi; import Excel + cleaning |
| C.4 Administrator | Editor visual bobot dengan **pratinjau dampak sebelum simpan**; **auto-backup** ke `05_SISTEM_UPDATE_AMAN`; **Batch Re-Evaluation**; penerbitan SK ke `penetapan_final`; audit trail; akun & backup |


#### Keamanan, privasi, dan keandalan

- Password disimpan dengan PBKDF2-SHA256 + salt; batas 5 percobaan login per sesi; setiap pengguna dapat mengganti password.
- Privasi: NIK dan nama disamarkan di portal publik; berkas unggahan dibatasi PDF/JPG/PNG ≤ 3 MB dan dibaca hanya dari folder dokumen (cegah path traversal).
- Kueri SQL berparameter (tanpa interpolasi string) untuk mencegah SQL injection; penulisan `rules_config.json` atomik (`os.replace`) dengan backup sebelum timpa.
- Keterbatasan: penyimpanan Streamlit Community Cloud bersifat sementara, sehingga backup `.db` perlu diunduh berkala dari Portal Administrator.


#### Uji otomatis engine (dijalankan pada notebook)

**Tabel 20. Hasil uji otomatis**

| Uji | Lulus | Bukti |
|---|---|---|
| Indeks_Fuzzy kandidat lolos berada di [0, 1] | LULUS | min=0.1069, maks=1.0000 |
| Cleaning tidak menghapus baris pendaftar | LULUS | 150 → 150 baris |
| Tidak ada sel kosong (NaN) setelah cleaning | LULUS | NaN sisa = 0 |
| SKOR_MAX ikut berubah saat bobot no_kip dinaikkan 100→150 | LULUS | 840 → 890 |
| Kriteria ke-15 (Jarak Pusat Kota) terbaca untuk seluruh pendaftar | LULUS | 150 dari 150 baris |
| Kandidat Desil 5–10 berstatus GUGUR ADMINISTRATIF & tanpa peringkat | LULUS | 21 kandidat gugur |
| Peringkat = rank(method='min') atas Indeks_Fuzzy lalu Skor_Pakar (uji brute-force) | LULUS | 0 kandidat berbagi peringkat |
| Diagonal matriks Spearman = 1 dan simetris | LULUS | 3×3 |
| Database SQLite berjalan dalam mode WAL | LULUS | journal_mode=wal |
| Perubahan rules_config.json memicu Batch Re-Evaluation otomatis | LULUS | 150 pendaftar dievaluasi ulang |
| Auto-backup rules_config.json tersimpan sebelum perubahan | LULUS | rules_config_backup_20261222_123626.json |

**11 dari 11 uji lulus.** Uji antarmuka web (klik tiap portal) dilakukan manual saat deploy; daftar akun demo tercantum di README repositori.


## 5. BAGIAN D — Analisis Sensitivitas & Rekomendasi Manajerial


### 5.1 Pengujian sensitivitas bobot (D.1)

**Tabel 21. Tiga skenario pengujian pada dataset yang sama**

| Skenario | Perubahan bobot | SKOR_MAX dinamis |
|---|---|---|
| S1 Baseline | Bobot standar rules_config.json | 840 |
| S2 Afirmasi Ekonomi Ekstrem | Pekerjaan & Penghasilan Ortu +50% (×1,5); No. KIP & No. KKS −30% (×0,7) | 840.0 |
| S3 Afirmasi Wilayah Pelosok | Jarak Pusat Kota +100% (×2,0) | 870 |

**Tabel 22. Perbandingan Top-10 (4 digit akhir No_Pendaftaran · Indeks Fuzzy)**

| Peringkat | S1 | S2 | S3 |
|---|---|---|---|
| 1 | 0144 · 1.000 | 0144 · 1.000 | 0144 · 1.000 |
| 2 | 0119 · 0.964 | 0119 · 0.964 | 0119 · 1.000 |
| 3 | 0135 · 0.870 | 0135 · 0.870 | 0135 · 0.921 |
| 4 | 0089 · 0.850 | 0089 · 0.850 | 0089 · 0.850 |
| 5 | 0019 · 0.843 | 0019 · 0.843 | 0019 · 0.843 |
| 6 | 0142 · 0.840 | 0142 · 0.840 | 0094 · 0.812 |
| 7 | 0094 · 0.812 | 0094 · 0.827 | 0142 · 0.811 |
| 8 | 0132 · 0.799 | 0035 · 0.787 | 0132 · 0.807 |
| 9 | 0035 · 0.790 | 0116 · 0.786 | 0038 · 0.796 |
| 10 | 0116 · 0.786 | 0038 · 0.778 | 0063 · 0.795 |

**Tabel 23. Matriks korelasi peringkat Spearman antar-skenario (kandidat lolos di semua skenario)**

| ρ Spearman | S1 | S2 | S3 |
|---|---|---|---|
| S1 | 1 | 0.985 | 0.9893 |
| S2 | 0.985 | 1 | 0.9738 |
| S3 | 0.9893 | 0.9738 | 1 |

![Gambar 7. Heatmap Spearman ρ dan pergeseran peringkat Top-10 baseline](./laporan_gambar/fig_sensitivitas.png)
*Gambar 7. Heatmap Spearman ρ dan pergeseran peringkat Top-10 baseline*

**Tabel 24. Rata-rata |pergeseran peringkat| menurut kelompok peringkat baseline**

| Peringkat baseline | S2 Ekonomi | S3 Wilayah |
|---|---|---|
| Top-10 | 1.1 | 0.6 |
| 11–40 | 3.83 | 4 |
| 41–80 | 5.38 | 4.88 |
| >80 | 4.96 | 3.88 |

![Gambar 8. Pergeseran peringkat per kelompok](./laporan_gambar/fig_geser.png)
*Gambar 8. Pergeseran peringkat per kelompok*

**Tabel 25.1. Lima kandidat dengan pergeseran terbesar pada S2 Afirmasi Ekonomi Ekstrem**

| No_Pendaftaran | Peringkat S1 | Peringkat S2 | Δ |
|---|---|---|---|
| KIP2026-0008 | 88 | 107 | 19 |
| KIP2026-0103 | 53 | 71 | 18 |
| KIP2026-0126 | 45 | 60 | 15 |
| KIP2026-0068 | 109 | 94 | -15 |
| KIP2026-0065 | 81 | 96 | 15 |

**Tabel 25.2. Lima kandidat dengan pergeseran terbesar pada S3 Afirmasi Wilayah Pelosok**

| No_Pendaftaran | Peringkat S1 | Peringkat S3 | Δ |
|---|---|---|---|
| KIP2026-0069 | 69 | 52 | -17 |
| KIP2026-0071 | 36 | 20 | -16 |
| KIP2026-0049 | 44 | 58 | 14 |
| KIP2026-0051 | 90 | 103 | 13 |
| KIP2026-0036 | 35 | 48 | 13 |

**Interpretasi.** ρ(S1,S2) = **0.985** (sangat stabil); ρ(S1,S3) = **0.989** (sangat stabil); ρ(S2,S3) = **0.974**. Skenario yang paling mengubah urutan terhadap baseline adalah **S2 (afirmasi ekonomi)**. Irisan Top-10 terhadap baseline: S2 = 9/10, S3 = 8/10. Pergeseran rata-rata terbesar terjadi pada kelompok peringkat **41–80** (5.1 posisi). Model dinilai **sangat stabil** secara global karena perubahan bobot satu kriteria hanya mengubah satu dimensi yang kemudian diredam oleh basis aturan Mamdani. Konsekuensi praktis: kandidat yang berada di sekitar batas kuota harus dilengkapi verifikasi lapangan.


### 5.2 Komparasi lintas metode: FDSS vs SAW klasik (D.2)

SAW dihitung pada data yang sama: r_ij = poin_ij / max_j, w_j = max_j / Σ max, sehingga V_i = Skor_Pakar_i / SKOR_MAX (linier, tanpa fungsi keanggotaan).

**Tabel 26. Top-10 FDSS beserta peringkatnya menurut SAW**

| No_Pendaftaran | Peringkat_FDSS | Indeks_Fuzzy | Peringkat_SAW | Skor_SAW |
|---|---|---|---|---|
| KIP2026-0144 | 1 | 1 | 1 | 0.9345 |
| KIP2026-0119 | 2 | 0.9641 | 9 | 0.8155 |
| KIP2026-0135 | 3 | 0.8699 | 13 | 0.7857 |
| KIP2026-0089 | 4 | 0.8503 | 12 | 0.7917 |
| KIP2026-0019 | 5 | 0.8425 | 7 | 0.8393 |
| KIP2026-0142 | 6 | 0.8404 | 2 | 0.8988 |
| KIP2026-0094 | 7 | 0.8119 | 34 | 0.7083 |
| KIP2026-0132 | 8 | 0.7993 | 21 | 0.75 |
| KIP2026-0035 | 9 | 0.7902 | 16 | 0.7738 |
| KIP2026-0116 | 10 | 0.7857 | 18 | 0.7679 |

**Tabel 27. Top-10 SAW beserta peringkatnya menurut FDSS**

| No_Pendaftaran | Peringkat_SAW | Skor_SAW | Peringkat_FDSS | Indeks_Fuzzy |
|---|---|---|---|---|
| KIP2026-0144 | 1 | 0.9345 | 1 | 1 |
| KIP2026-0142 | 2 | 0.8988 | 6 | 0.8404 |
| KIP2026-0063 | 3 | 0.8869 | 12 | 0.7761 |
| KIP2026-0123 | 4 | 0.8631 | 22 | 0.7184 |
| KIP2026-0109 | 4 | 0.8631 | 31 | 0.6988 |
| KIP2026-0137 | 6 | 0.8512 | 43 | 0.6533 |
| KIP2026-0050 | 7 | 0.8393 | 48 | 0.6426 |
| KIP2026-0019 | 7 | 0.8393 | 5 | 0.8425 |
| KIP2026-0119 | 9 | 0.8155 | 2 | 0.9641 |
| KIP2026-0100 | 9 | 0.8155 | 20 | 0.7219 |

![Gambar 9. Perbandingan peringkat FDSS dan SAW](./laporan_gambar/fig_fdss_saw.png)
*Gambar 9. Perbandingan peringkat FDSS dan SAW*

Korelasi Spearman FDSS–SAW seluruh kandidat lolos = **0.858**; irisan Top-10 = **4/10**. Terdapat **120 kandidat** yang peringkatnya bergeser ≥ 2 posisi (rank reversal).

**Tabel 28. Kandidat rank reversal pada zona atas (selisih = peringkat SAW − peringkat FDSS; positif = dinaikkan FDSS)**

| No_Pendaftaran | Rank_FDSS | Rank_SAW | Selisih | Dim_C1 | Dim_C2 | Dim_C3 | Dim_C4 | Skor_Pakar |
|---|---|---|---|---|---|---|---|---|
| KIP2026-0050 | 48 | 7 | -41 | 1 | 0.4444 | 0.4737 | 0.4615 | 705 |
| KIP2026-0038 | 11 | 51 | 40 | 0.5111 | 0.7222 | 0.7895 | 0.6923 | 555 |
| KIP2026-0137 | 43 | 6 | -37 | 1 | 0.3889 | 0.5263 | 0.6154 | 715 |
| KIP2026-0094 | 7 | 34 | 27 | 0.6 | 0.6667 | 0.7368 | 0.8462 | 595 |
| KIP2026-0109 | 31 | 4 | -27 | 1 | 0.6667 | 0.5263 | 0.3846 | 725 |

**KIP2026-0050** — peringkat SAW 7 → FDSS 48 (diturunkan 41 posisi). Dimensi: C1=1.00, C2=0.44, C3=0.47, C4=0.46. Analisis: SAW menjumlahkan poin secara linier, dan dimensi C1 menyumbang 54% dari poin maksimum sehingga menutupi kelemahan di C2 (kompensasi penuh). FDSS membatasi pengaruh C1 pada bobot dimensi 35% serta mensyaratkan beberapa dimensi tinggi sekaligus melalui aturan IF–THEN, sehingga indeks lebih rendah. Keputusan FDSS lebih adil karena kekuatan administrasi tidak otomatis menggantikan kerentanan hunian/ekonomi yang rendah.

**KIP2026-0038** — peringkat SAW 51 → FDSS 11 (dinaikkan 40 posisi). Dimensi: C1=0.51, C2=0.72, C3=0.79, C4=0.69. Analisis: profil kerentanannya relatif merata (dimensi terlemah C1 = 0.51), sehingga banyak aturan berkonsekuen tinggi aktif sekaligus; SAW menahan kandidat ini karena total poinnya biasa saja. FDSS lebih adil karena tidak terlalu menghukum kandidat yang kerentanannya tersebar di beberapa dimensi.

**KIP2026-0137** — peringkat SAW 6 → FDSS 43 (diturunkan 37 posisi). Dimensi: C1=1.00, C2=0.39, C3=0.53, C4=0.62. Analisis: SAW menjumlahkan poin secara linier, dan dimensi C1 menyumbang 54% dari poin maksimum sehingga menutupi kelemahan di C2 (kompensasi penuh). FDSS membatasi pengaruh C1 pada bobot dimensi 35% serta mensyaratkan beberapa dimensi tinggi sekaligus melalui aturan IF–THEN, sehingga indeks lebih rendah. Keputusan FDSS lebih adil karena kekuatan administrasi tidak otomatis menggantikan kerentanan hunian/ekonomi yang rendah.

**Tabel 29. Profil rata-rata dimensi menurut arah perubahan peringkat FDSS vs SAW**

| Kelompok | n | Dim_C1 | Dim_C2 | Dim_C3 | Dim_C4 | Min_Dim |
|---|---|---|---|---|---|---|
| Dinaikkan FDSS (Δ ≥ 2) | 57 | 0.504 | 0.61 | 0.689 | 0.534 | 0.392 |
| Diturunkan FDSS (Δ ≤ −2) | 63 | 0.657 | 0.443 | 0.54 | 0.448 | 0.331 |
| Stabil (/Δ/ < 2) | 9 | 0.469 | 0.451 | 0.626 | 0.462 | 0.334 |

**Pola agregat.** Rata-rata dimensi terlemah kandidat yang dinaikkan FDSS = 0.392 vs 0.331 pada yang diturunkan. Kandidat yang dinaikkan memang memiliki profil lebih merata. Dimensi C1 (administrasi) menyerap 54% dari poin maksimum dalam SAW tetapi hanya 35% bobot dimensi dalam FDSS; inilah sumber utama rank reversal. Istilah 'lebih adil' di sini berarti pengaruh tiap dimensi mengikuti bobot kebijakan yang eksplisit, bukan jumlah poin yang kebetulan; kewajaran bobot tersebut tetap perlu divalidasi pakar.


### 5.3 Dokumen rekomendasi akhir untuk pimpinan (D.3)

**Tabel 30. Dasar kuantitatif rekomendasi**

| Dasar rekomendasi | Jumlah | Keterangan |
|---|---|---|
| Kuota inti (SANGAT LAYAK di ketiga skenario) | 15 | ≈ 12% dari kandidat lolos administrasi |
| Daftar perluasan (Layak ke atas di ketiga skenario) | 57 | kuota maksimum 72 bila anggaran tersedia |
| Zona abu-abu DIPERTIMBANGKAN → wajib visitasi | 44 | prioritas tinggi: 14 dekat batas Layak, 14 data tidak lengkap, 8 berubah kategori antar-skenario |

**Kepada Yth. Rektor dan Wakil Rektor Bidang Kemahasiswaan Universitas Lembah Dempo**

**1. Gambaran hasil.** Dari 150 pendaftar KIP-Kuliah (data simulasi), 21 orang (14%) gugur administratif karena berada pada Desil 5–10. Dari 129 kandidat yang lolos administrasi, FDSS mengelompokkan 16 SANGAT LAYAK, 59 LAYAK, 44 DIPERTIMBANGKAN, dan 10 KURANG LAYAK. Seluruh kandidat dinilai dengan 15 kriteria termasuk jarak tempat tinggal ke pusat kota Pagar Alam, dan dipetakan melalui fungsi keanggotaan fuzzy sehingga perbedaan kecil pada batas penghasilan atau kondisi hunian tidak menimbulkan lompatan keputusan.

**2. Rekomendasi kuota.** Berdasarkan distribusi skor FDSS kami merekomendasikan **kuota inti 15 penerima** (≈12% dari kandidat lolos administrasi), yaitu kandidat yang berkategori SANGAT LAYAK pada ketiga skenario pembobotan; daftar Top-15 konsisten 87% antar-skenario. Terdapat 57 kandidat LAYAK yang tetap berkategori Layak ke atas di ketiga skenario; mereka menjadi **daftar perluasan** sehingga kuota maksimum 72 hanya bila anggaran Universitas memungkinkan. Menambah kuota sebaiknya dilakukan dari daftar perluasan yang telah lolos visitasi, bukan dengan menurunkan ambang indeks.

**3. Kebijakan verifikasi faktual (visitasi rumah).** Kandidat DIPERTIMBANGKAN (44 orang) berada di zona abu-abu dan wajib melalui verifikasi lapangan. Prioritas visitasi: (a) 14 kandidat yang indeksnya hanya 0,05 atau kurang di bawah batas LAYAK (0.55); (b) 14 kandidat dengan data tidak lengkap; (c) 8 kandidat yang kategorinya berubah pada skenario sensitivitas. Visitasi difokuskan pada bukti fisik hunian, sumber listrik dan air, serta kebenaran penghasilan orang tua.

**4. Ketahanan model.** Korelasi peringkat Spearman antar-skenario berada pada ρ = 0.974–0.989, yang menunjukkan model sangat stabil. Perbedaan dengan metode SAW klasik (ρ = 0.858) terlihat dari irisan Top-10 yang hanya 4/10: SAW memberi bobot implisit lebih besar pada dimensi administrasi (kompensasi linear), sedangkan FDSS menyeimbangkannya dengan bobot dimensi dan aturan non-linier. Sebagai catatan, fungsi keanggotaan dan bobot dimensi ditetapkan pakar, sehingga perlu ditinjau berkala oleh Panitia.

**5. Tindak lanjut.** (i) Tetapkan hasil melalui SK Rektor setelah visitasi zona abu-abu selesai; (ii) gunakan Portal Operator untuk simulasi What-If sebelum menetapkan ambang akhir; (iii) setiap perubahan aturan hanya melalui Portal Administrator sehingga tercatat pada audit trail dan di-backup otomatis; (iv) ganti data simulasi dengan data pendaftar riil dan lakukan kalibrasi ulang sebelum dipakai untuk keputusan sebenarnya.


## 6. Kesimpulan, Keterbatasan & Saran

- Empat celah baseline tertutup: batas skor dinamis, cleaning otomatis, fuzzy sejati dengan Centroid, serta pemeringkatan tie-breaking dengan sinkronisasi DB.
- Model FDSS stabil terhadap perubahan bobot (ρ 0.974–0.989) namun berbeda dari SAW (ρ 0.858); perbedaan bersumber dari bobot dimensi dan aturan non-linier.
- Web empat portal memenuhi seluruh butir Bagian C, termasuk What-If, auto-backup, Batch Re-Evaluation, dan SK.


#### Keterbatasan

- Data adalah simulasi; angka tidak boleh dipakai sebagai keputusan nyata sebelum dikalibrasi dengan data pendaftar riil.
- Bentuk kurva keanggotaan dan bobot dimensi adalah asumsi pakar; perlu validasi (AHP/Delphi) dan uji dengan keputusan panitia sebelumnya.
- Penentuan tingkat tiap kriteria masih tegas; penghalusan di level kriteria belum dilakukan.
- Spearman ρ menilai kestabilan urutan, bukan ketepatan keputusan terhadap kebutuhan nyata mahasiswa.
- Penyimpanan Streamlit Cloud sementara; akun demo harus diganti sebelum dipakai publik.


#### Saran pengembangan

- MF atas penghasilan numerik (rupiah) dan jarak kontinu; kalibrasi bobot dimensi dengan AHP.
- Uji beban dan pemindaian keamanan sebelum produksi.
- Integrasi DTSEN resmi melalui API serta penyimpanan database terkelola (mis. PostgreSQL) untuk produksi.


## Lampiran — Struktur repositori & cara menjalankan

`app.py`, `fdss_engine.py`, `rules_config.json`, `requirements.txt`, `laporan_uas.py`, folder `05_SISTEM_UPDATE_AMAN/backup_otomatis/`, `.streamlit/config.toml`, notebook `UAS_Capstone_FDSS_KIP_Unived_[NIM]_[Nama].ipynb`, dan laporan ini. Jalankan lokal: `pip install -r requirements.txt` lalu `streamlit run app.py`. Laporan ini dibuat otomatis oleh sel terakhir notebook (`bangun_laporan`) sehingga seluruh angka konsisten dengan hasil eksekusi.
