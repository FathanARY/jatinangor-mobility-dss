# Dataset DSS Mobilitas Jatinangor (`data/`)

## 1. Ringkasan & Batasan Klaim

Aplikasi ini **tidak menggunakan database (SQL/NoSQL)** maupun koneksi API eksternal. Seluruh data masukan sistem tersimpan sebagai **4 berkas CSV** di folder `data/` ini (ditambah 1 berkas kunci jawaban regresi di `tests/fixtures/expected_rankings.csv`).

> **Penting — Sifat Data Sintetis:**
> Seluruh angka kinerja di `data/performance.csv` dan matriks perbandingan berpasangan di `data/ahp_pairwise.csv` adalah **data sintetis** yang ditranskripsi dari *Paper UTS*. Hasil perhitungan dashboard berfungsi sebagai **ilustrasi mekanisme komputasi dan sensitivitas model MCDM**, **bukan** hasil survei lapangan Jatinangor, bukti empiris efektivitas intervensi, ataupun rekomendasi kebijakan resmi.

---

## 2. Asal-Usul Data (*Provenance*)

Dataset di folder ini tidak muncul secara tiba-tiba, melainkan merupakan hasil akhir dari rangkaian riset UTS pada direktori induk mata kuliah (`~/Kuliah/SMT5/DSS/`):

1. **Tahap 1 — Scoping Review PRISMA-ScR (`tahap-1/`):** Pencarian literatur Scopus rentang publikasi 2021–2026 (dilakukan pada 28 September 2026). Penapisan 76 rekaman menghasilkan 22 eksklusi dan 54 rekaman relevan (15 acuan inti + 39 acuan pendukung).
2. **Tahap 2 — Ekstraksi 15 Paper Acuan (`tahap-2/`):** Ekstraksi indikator mobilitas, kriteria benefit/cost, serta metode pembobotan & pemeringkatan.
3. **Tahap 3 — Taksonomi & Formulasi Konseptual (`tahap-3/`):** Penyusunan 5 paket intervensi dan 7 kriteria untuk konteks transfer koridor pendidikan tinggi Jatinangor.
4. **Paper UTS (`paper-ieee/paper-dss-jatinangor-ieee.md`):** Naskah berjudul *"Smart Mobility Decision Support System for Higher Education Urban Corridors: A PRISMA-ScR Scoping Review and Conceptual MCDM Formulation for Jatinangor"* (Section IV) mendefinisikan tabel model dan ilustrasi numerik sintetisnya.
5. **Transkripsi ke Repo Ini (`data/*.csv`):** Tabel-tabel dari Section IV paper tersebut disalin persis ke CSV di folder ini dengan encoding UTF-8 dan pemisah titik desimal.

### Pemetaan Sumber Paper → Berkas CSV → Kode Python

| Berkas di Repo | Sumber di Paper UTS (Section IV) | Dibaca oleh Modul | Fungsi Utama |
|---|---|---|---|
| `data/alternatives.csv` | Tabel II (Alternatif intervensi) | `prototype/data.py` | `load_alternatives()` |
| `data/criteria.csv` | Tabel III (Kriteria & arah) | `prototype/data.py` | `load_criteria()`, `load_benefit_mask()` |
| `data/ahp_pairwise.csv` | Persamaan matriks 7×7 (§IV.C, tanpa nomor tabel) | `prototype/ahp.py` | `load_pairwise_matrix()`, `calculate_ahp()` |
| `data/performance.csv` | Tabel IV (Matriks kinerja sintetis) | `prototype/data.py` | `load_performance()`, `reset_performance()` |
| `tests/fixtures/expected_rankings.csv` | Tabel V & VI (Hasil TOPSIS S0–S3 & SAW S0) | `tests/test_ranking_integration.py` | Verifikasi regresi 4 desimal & peringkat |

---

## 3. Kamus Data & Isi Dataset

### A. `alternatives.csv` — 5 Paket Intervensi (`A1`–`A5`)

Kolom: `alternative`, `name`, `description`.

| ID | Nama Paket (`name`) | Deskripsi di CSV (`description`) |
|---|---|---|
| `A1` | Titik henti dan drop-off | Penataan titik naik-turun, sirkulasi antar-jemput internal, dan parkir. |
| `A2` | Trotoar dan penyeberangan inklusif | Kontinuitas trotoar, ramp, taktil, peneduh, dan penyeberangan bersinyal. |
| `A3` | Rekayasa arus dan sinyal | Koordinasi sinyal dan pengaturan gerakan pada titik konflik. |
| `A4` | Feeder dan parkir komunal | Feeder kampus terintegrasi dengan simpul parkir atau perpindahan moda yang diusulkan. |
| `A5` | Paket terpadu | Penggabungan elemen A1–A4 secara bertahap. |

*(Catatan: **A0 / Status quo** hanya dicatat sebagai pembanding konseptual di kamus UI dan tidak memiliki baris kinerja pada matriks.)*

---

### B. `criteria.csv` — 7 Kriteria Penilaian (`C1`–`C7`)

Kolom: `criterion`, `name`, `unit`, `direction`. Arah `benefit`/`cost` dibaca dinamis dari berkas ini (tidak di-hardcode di algoritma).

| ID | Nama (`name`) | Satuan (`unit`) | Arah (`direction`) | Aturan Validasi Input (`data.py`) | Bobot Dasar S0 (4 desimal) |
|---|---|---|---|---|---|
| `C1` | Rata-rata tundaan | detik/kendaraan | `cost` | `> 0` | `0.1837` |
| `C2` | Antrean maksimum | meter | `cost` | `> 0` | `0.1045` |
| `C3` | Kelayakan berjalan kaki | indeks 0–100 | `benefit` | `0–100`, min. satu nilai `> 0` per kolom | `0.1837` |
| `C4` | Risiko konflik penyeberangan | skor 1–5 | `cost` | `1–5` (boleh pecahan) | `0.3031` |
| `C5` | Akses/keterandalan feeder | indeks 0–100 | `benefit` | `0–100`, min. satu nilai `> 0` per kolom | `0.1045` |
| `C6` | Beban biaya CAPEX–OPEX | skor 1–5 | `cost` | `1–5` (boleh pecahan) | `0.0602` |
| `C7` | Keselarasan antar-lembaga | skor 1–5 | `benefit` | `1–5` (boleh pecahan) | `0.0602` |

---

### C. `ahp_pairwise.csv` — Matriks Perbandingan Berpasangan AHP (7×7)

Kolom: `criterion`, `C1`, `C2`, `C3`, `C4`, `C5`, `C6`, `C7`.

| | C1 | C2 | C3 | C4 | C5 | C6 | C7 |
|---|---|---|---|---|---|---|---|
| **C1** | 1 | 2 | 1 | 0.5 | 2 | 3 | 3 |
| **C2** | 0.5 | 1 | 0.5 | 0.333 | 1 | 2 | 2 |
| **C3** | 1 | 2 | 1 | 0.5 | 2 | 3 | 3 |
| **C4** | 2 | 3 | 2 | 1 | 3 | 4 | 4 |
| **C5** | 0.5 | 1 | 0.5 | 0.333 | 1 | 2 | 2 |
| **C6** | 0.333 | 0.5 | 0.333 | 0.25 | 0.5 | 1 | 1 |
| **C7** | 0.333 | 0.5 | 0.333 | 0.25 | 0.5 | 1 | 1 |

Dari matriks ini diperoleh aproksimasi $\lambda_{\max} \approx 7.04644765$, $CI \approx 0.00774128$, dan $CR \approx 0.00586460$ (`0.0059`, konsisten $< 0.10$ dengan $RI_7 = 1.32$).

---

### D. `performance.csv` — Matriks Kinerja Sintetis (5×7)

Kolom: `alternative`, `C1`–`C7`.

| Alternatif | C1 | C2 | C3 | C4 | C5 | C6 | C7 |
|---|---|---|---|---|---|---|---|
| `A1` | 68.5 | 185.0 | 52.0 | 3.2 | 65.0 | 2.0 | 4.0 |
| `A2` | 78.0 | 210.0 | 88.0 | 1.8 | 45.0 | 3.0 | 4.0 |
| `A3` | 52.4 | 120.0 | 48.0 | 3.5 | 50.0 | 3.0 | 3.0 |
| `A4` | 62.0 | 160.0 | 60.0 | 2.4 | 85.0 | 4.0 | 2.0 |
| `A5` | 44.8 | 95.0 | 92.0 | 1.2 | 90.0 | 5.0 | 5.0 |

---

## 4. Pertanyaan yang Sering Muncul

1. **Kenapa tidak memakai database SQL/NoSQL?**
   Ukuran dataset bersifat statis dan sangat kecil (hanya 5 alternatif × 7 kriteria + 1 matriks AHP 7×7). Berkas CSV jauh lebih transparan untuk diaudit terhadap angka paper dan sesuai dengan ruang lingkup prototipe lokal di `AGENTS.md`.
2. **Kenapa data sintetis diperbolehkan di proyek ini?**
   Fokus UAS adalah membangun **perangkat lunak prototipe DSS** beserta fitur analisis sensitivitas *what-if* (ubah skenario bobot & ubah nilai sel di editor) untuk memverifikasi perilaku model dari Paper UTS—bukan melakukan survei lapangan.
3. **Kenapa `A0` (Status quo) tidak masuk `performance.csv`?**
   Di Paper UTS Tabel II dan Tabel IV, `A0` hanya berfungsi sebagai titik acuan konseptual dan tidak diberi skor numerik kinerja, sehingga matriks model berdimensi `5 × 7` (`A1`–`A5`).
4. **Kenapa angka `0.333` di `ahp_pairwise.csv` tidak diganti `1/3` (`0.333333...`)?**
   Di paper aslinya nilai resiprokal ditulis `0.333`. Mengubahnya ke `1/3` menggeser digit desimal kelima pada bobot dan CR serta mematahkan kecocokan dengan tabel acuan paper.
5. **Kenapa kolom `description` di `alternatives.csv` sedikit lebih ringkas daripada Tabel II paper?**
   Kolom `name` (`alternatives.csv`) serta kolom `name` dan `unit` (`criteria.csv`) disalin *verbatim* dari paper, sedangkan kolom `description` sengaja diringkas agar ringkas saat tampil di kamus UI.
6. **Bagaimana jika suatu saat ingin mengganti CSV ini dengan data survei nyata?**
   Spesifikasi rumus dan aturan validasi ada di `docs/model-reference.md`. Jika nilai di `data/*.csv` diganti, berkas `tests/fixtures/expected_rankings.csv` serta beberapa tes regresi yang mengunci angka paper juga harus disesuaikan.
