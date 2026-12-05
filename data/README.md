# Dataset DSS Mobilitas Jatinangor (`data/`)

## 1. Ringkasan & Batasan Klaim

Aplikasi ini **tidak menggunakan database (SQL/NoSQL)** maupun API eksternal. Seluruh masukan sistem tersimpan sebagai **7 berkas CSV** di folder `data/` ini (4 berkas model MCDM dari *Paper UTS* dan 3 berkas peta & kondisi koridor Jatinangor), ditambah 1 berkas kunci jawaban regresi di `tests/fixtures/expected_rankings.csv`.

> **Penting — Sifat Data Sintetis & Konseptual:**
> Seluruh angka kinerja di `data/performance.csv` dan matriks perbandingan berpasangan di `data/ahp_pairwise.csv` adalah **data sintetis** yang ditranskripsi dari *Paper UTS*. Koordinat pada `corridor_nodes.csv` merujuk lokasi publik landmark koridor Jatinangor (WGS-84), sedangkan pemetaan alur pada `corridor_transfers.csv` serta skor kondisi 12 titik pada `corridor_node_conditions.csv` merupakan **ilustrasi konseptual sensitivitas model**—**bukan** hasil survei lapangan atau rekomendasi kebijakan resmi.

---

## 2. Asal-Usul Data (*Provenance*)

Dataset utama MCDM lahir dari rangkaian riset UTS pada direktori induk mata kuliah (`~/Kuliah/SMT5/DSS/`):

1. **Tahap 1 — Scoping Review PRISMA-ScR (`tahap-1/`):** Pencarian literatur Scopus rentang publikasi 2021–2026 (28 September 2026). Penapisan 76 rekaman menghasilkan 22 eksklusi dan 54 rekaman relevan (15 acuan inti + 39 acuan pendukung).
2. **Tahap 2 — Ekstraksi 15 Paper Acuan (`tahap-2/`):** Ekstraksi indikator mobilitas, klasifikasi benefit/cost, serta metode pembobotan dan pemeringkatan.
3. **Tahap 3 — Taksonomi & Formulasi Konseptual (`tahap-3/`):** Penyusunan 5 paket intervensi dan 7 kriteria untuk koridor pendidikan tinggi Jatinangor.
4. **Paper UTS (`paper-ieee/paper-dss-jatinangor-ieee.md`):** Naskah *"Smart Mobility Decision Support System for Higher Education Urban Corridors: A PRISMA-ScR Scoping Review and Conceptual MCDM Formulation for Jatinangor"* (Section IV) mendefinisikan tabel model dan ilustrasi numerik sintetisnya.
5. **Transkripsi & Ekstensi Spasial di Repo:** Tabel Section IV disalin ke 4 berkas CSV baku (`utf-8`, titik desimal), lalu dilengkapi 3 berkas koridor (`corridor_nodes.csv`, `corridor_transfers.csv`, dan `corridor_node_conditions.csv`) untuk visualisasi peta `pydeck` dan prioritas per titik.

### Pemetaan Sumber → Berkas CSV → Kode Python

| Berkas di Repo | Sumber | Dibaca oleh Modul | Fungsi Utama |
|---|---|---|---|
| `data/alternatives.csv` | Paper UTS Tabel II | `prototype/data.py` | `muat_alternatif()` |
| `data/criteria.csv` | Paper UTS Tabel III | `prototype/data.py` | `muat_kriteria()`, `muat_penanda_manfaat()` |
| `data/ahp_pairwise.csv` | Paper UTS §IV.C (persamaan 7×7 tak bernomor) | `prototype/ahp.py` | `muat_matriks_perbandingan()`, `hitung_ahp()` |
| `data/performance.csv` | Paper UTS Tabel IV | `prototype/data.py` | `muat_kinerja()`, `reset_kinerja()` |
| `data/corridor_nodes.csv` | Landmark publik koridor Jl. Raya Jatinangor | `prototype/spatial.py` | `muat_simpul_koridor()` |
| `data/corridor_node_conditions.csv` | Ilustrasi konseptual skor kondisi 12 titik `N1`–`N12` | `prototype/data.py` | `muat_kondisi_simpul()`, `validasi_kondisi_simpul()` |
| `data/corridor_transfers.csv` | Pemetaan konseptual segmen tiap paket A1–A5 | `prototype/spatial.py` | `muat_alur_koridor()` |
| `tests/fixtures/expected_rankings.csv` | Paper UTS Tabel V & VI (TOPSIS S0–S3, SAW S0) | `tests/test_ranking_integration.py`, `tests/test_fixture_regression.py` | Verifikasi regresi 4 desimal & peringkat |

---

## 3. Kamus Data & Isi Dataset

### A. `alternatives.csv` — 5 Paket Intervensi (`A1`–`A5`)

Kolom: `alternative`, `name`, `description`.

| ID | Nama Baku CSV (`name`) | Label Sehari-hari di UI (`dashboard.py`) | Deskripsi Baku CSV |
|---|---|---|---|
| `A1` | Titik henti dan drop-off | Tempat antar-jemput | Penataan titik naik-turun, sirkulasi antar-jemput internal, dan parkir. |
| `A2` | Trotoar dan penyeberangan inklusif | Trotoar dan tempat menyeberang | Kontinuitas trotoar, ramp, taktil, peneduh, dan penyeberangan bersinyal. |
| `A3` | Rekayasa arus dan sinyal | Atur lampu dan arus lalu lintas | Koordinasi sinyal dan pengaturan gerakan pada titik konflik. |
| `A4` | Feeder dan parkir komunal | Angkutan kampus dan parkir bersama | Feeder kampus terintegrasi dengan simpul parkir atau perpindahan moda yang diusulkan. |
| `A5` | Paket terpadu | Gabungan empat paket (A1–A4) | Penggabungan elemen A1–A4 secara bertahap. |

*(Catatan: **A0** / Kondisi sekarang hanya pembanding konseptual di UI dan tidak memiliki baris kinerja. Label UI sehari-hari dipetakan di `prototype/dashboard.py` tanpa mengubah isi `alternatives.csv` agar transkripsi paper tetap terjaga.)*

---

### B. `criteria.csv` — 7 Kriteria Baku (`C1`–`C7`)

Kolom: `criterion`, `name`, `unit`, `direction`. Arah dibaca dinamis dari berkas ini.

| ID | Nama (`name`) | Satuan (`unit`) | Arah (`direction`) | Validasi (`data.py`) | Bobot Dasar S0 (4 desimal) |
|---|---|---|---|---|---|
| `C1` | Rata-rata tundaan | detik/kendaraan | `cost` | `> 0` | `0.1837` |
| `C2` | Antrean maksimum | meter | `cost` | `> 0` | `0.1045` |
| `C3` | Kelayakan berjalan kaki | indeks 0–100 | `benefit` | `0–100`, min. 1 sel `> 0` | `0.1837` |
| `C4` | Risiko konflik penyeberangan | skor 1–5 | `cost` | `1–5` (boleh pecahan) | `0.3031` |
| `C5` | Akses/keterandalan feeder | indeks 0–100 | `benefit` | `0–100`, min. 1 sel `> 0` | `0.1045` |
| `C6` | Beban biaya CAPEX–OPEX | skor 1–5 | `cost` | `1–5` (boleh pecahan) | `0.0602` |
| `C7` | Keselarasan antar-lembaga | skor 1–5 | `benefit` | `1–5` (boleh pecahan) | `0.0602` |

*(Jika pengguna menambahkan kriteria kustom `C8–C15` di UI, kriteria tambahan tersebut hanya hidup sementara di `st.session_state` dan tidak mengubah `data/criteria.csv`.)*

---

### C. `ahp_pairwise.csv` — Matriks Perbandingan Berpasangan AHP (7×7)

Kolom: `criterion`, `C1`–`C7`.

| | C1 | C2 | C3 | C4 | C5 | C6 | C7 |
|---|---|---|---|---|---|---|---|
| **C1** | 1 | 2 | 1 | 0.5 | 2 | 3 | 3 |
| **C2** | 0.5 | 1 | 0.5 | 0.333 | 1 | 2 | 2 |
| **C3** | 1 | 2 | 1 | 0.5 | 2 | 3 | 3 |
| **C4** | 2 | 3 | 2 | 1 | 3 | 4 | 4 |
| **C5** | 0.5 | 1 | 0.5 | 0.333 | 1 | 2 | 2 |
| **C6** | 0.333 | 0.5 | 0.333 | 0.25 | 0.5 | 1 | 1 |
| **C7** | 0.333 | 0.5 | 0.333 | 0.25 | 0.5 | 1 | 1 |

Hasil aproksimasi: $\lambda_{\max} \approx 7.04644765$, $CI \approx 0.00774128$, dan $CR \approx 0.00586460$ (`0.0059`, konsisten $< 0.10$ dengan $RI_7 = 1.32$).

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

### E. `corridor_nodes.csv` & `corridor_transfers.csv` — Data Peta Koridor Jatinangor

- **`corridor_nodes.csv` (12 simpul, `N1`–`N12`):** Kolom `node_id`, `short_label`, `name`, `modes`, `zone`, `latitude`, `longitude`, `corridor_role`, `description`. Mencakup simpul angkutan di sepanjang Jl. Raya Jatinangor dari kawasan IPDN (`N1`–`N3`), IKOPIN (`N4`), Halte ITB (`N5`), Toserba Griya (`N6`), Jatos (`N7`), Halte Unpad (`N8`), klaster shuttle Arnes/Lintas/Bhisa (`N9`–`N11`), hingga Gerbang Lama Unpad (`N12`), dengan moda `Bus`, `Angkot`, dan `Shuttle Bus`. Koordinat divalidasi dalam batas wilayah Jatinangor (`lat` `-6.96..-6.90`, `lon` `107.73..107.80`).
- **`corridor_transfers.csv` (37 segmen alur perpindahan):** Kolom `alternative`, `transfer_id`, `from_node`, `to_node`, `transfer_type`, `phase`, `action_summary`. Menghubungkan simpul `from_node` → `to_node` untuk paket `A1`–`A5` agar peta interaktif di Streamlit otomatis menyorot titik prioritas dan menampilkan detail keterkaitan segmen sesuai pemenang TOPSIS aktif (atau preview paket lain).
- **`corridor_node_conditions.csv` (12 baris kondisi simpul, `N1`–`N12`):** Kolom `node_id`, `congestion_score`, `pedestrian_conflict_score`, `dropoff_disorder_score`, `feeder_gap_score`, `implementation_complexity`. Seluruh skor berada pada rentang `1–5` (boleh pecahan) dan bersifat **ilustrasi konseptual** untuk mendukung analisis urgensi per titik serta editor kondisi simpul di dashboard.

---

## 4. Pertanyaan yang Sering Muncul

1. **Kenapa tidak memakai database SQL/NoSQL?**
   Ukuran data kecil dan statis; CSV transparan untuk diaudit terhadap angka paper (`tools/audit_paper_vs_repo.py`) dan sesuai ruang lingkup prototipe lokal di `AGENTS.md`.
2. **Kenapa angka `0.333` di `ahp_pairwise.csv` tidak diganti `1/3`?**
   Di paper aslinya ditulis `0.333`. Mengubahnya ke `1/3` menggeser digit desimal kelima pada bobot/CR dan mematahkan kecocokan dengan tabel paper.
3. **Apakah edit di dashboard atau profil simulasi mengubah berkas di `data/`?**
   Tidak. Edit matriks, kriteria tambahan `C8+`, edit pairwise, dan kondisi 12 titik hanya hidup di sesi browser. *Simpan Profil Lokal* menulis JSON ke `local_profiles/profil_lokal.json` (di-ignore git), dan *Unduh .json* menyimpan ke folder unduhan browser. Tombol **Reset** selalu memuat ulang nilai dari CSV di folder ini. Tes `alur_ekstensi_lengkap` di `tests/test_app.py` memeriksa hash SHA-256 semua `data/*.csv` sebelum dan sesudah alur edit → simpan → reset → impor.
4. **Bagaimana jika ingin mengganti dataset dengan hasil survei nyata?**
   Lihat dampak teknis, langkah modifikasi fixture/tes, dan opsi bertahap di `docs/panduan-data-nyata.md` serta `docs/model-reference.md`.
