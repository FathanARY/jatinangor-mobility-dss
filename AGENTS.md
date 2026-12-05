# AGENTS.md — Jatinangor Mobility DSS

Panduan bersama untuk semua agent (dan anggota) tim. Tujuannya satu: semua orang membangun **produk yang sama** dengan angka yang sama. Jika instruksi pengguna bertentangan dengan file ini, ikuti pengguna, lalu sebutkan konfliknya.

## 1. Visi & Ruang Lingkup

Dashboard Streamlit lokal untuk membandingkan **5 paket intervensi mobilitas** (A1–A5) di koridor pendidikan tinggi Jatinangor menurut **7 kriteria** (C1–C7).

- **AHP** → bobot 7 kriteria dari matriks perbandingan berpasangan.
- **TOPSIS** → peringkat alternatif (metode utama).
- **SAW** → pembanding peringkat antarmetode.
- **Skenario S0–S3** → preset bobot untuk analisis sensitivitas.

Ini proyek akademik (DSS, Semester 5). Data kinerja bersifat **sintetis** dari Tabel IV *Paper UTS*. Hasil adalah ilustrasi sensitivitas model, **bukan** rekomendasi kebijakan atau bukti lapangan.

**Di luar lingkup:** survei lapangan, data nyata, autentikasi, database, deployment cloud, metode MCDM lain (VIKOR, PROMETHEE, dll.) kecuali diminta pengguna.

## 2. Sumber Kebenaran & Acuan Tugas (urutan prioritas)

1. [docs/model-reference.md](docs/model-reference.md): rumus, format data, aturan validasi, target penerimaan. **Baca dulu sebelum mengubah logika.**
2. `tests/fixtures/expected_rankings.csv`: skor dan peringkat resmi dari paper (20 TOPSIS + 5 SAW).
3. `data/*.csv`: input default.
4. [README.md](README.md): cara setup dan menjalankan aplikasi/tes.

Jika kode dan dokumen bertentangan, **jangan memilih diam-diam**. Laporkan ke pengguna. Perubahan rumus atau angka harus diperbarui di `docs/model-reference.md` pada commit yang sama.

### Notion Tracker (`Tracker UAS · DSS Mobilitas Jatinangor`)

Jika agent memiliki akses MCP Notion saat diminta mengerjakan, mengecek, atau menyelesaikan tugas proyek:

- **Halaman utama tracker:** `Tracker UAS · DSS Mobilitas Jatinangor` (`417a07a1f55981919df7c4e68e0612ab`, `https://app.notion.com/p/Tracker-UAS-DSS-Mobilitas-Jatinangor-417a07a1f55981919df7c4e68e0612ab`)
- **Database `Tugas UAS DSS`:** `collection://e78f127c-09c9-49c5-83b5-0c9a6599fc9d`
- **Kolom SQLite:** `url`, `"Hari"`, `"Minggu"`, `"Peran"`, `"Status"`, `"Tugas"`, `"PIC"`
- **Nilai `Status` valid:** `Belum mulai`, `Dikerjakan`, `Terhambat`, `Siap ditinjau`, `Selesai`
- **Alur wajib:**
  1. **Sebelum mulai bekerja:** Buka halaman tracker dan ambil detail kartu tugas dari `Tugas UAS DSS` untuk membaca bagian `Pekerjaan`, `Serah terima`, dan `Syarat selesai`.
  2. **Saat mulai:** Segera ubah properti `Status` kartu menjadi **`Dikerjakan`**.
  3. **Saat selesai:** Setelah PR dibuka ubah ke **`Siap ditinjau`**, atau setelah masuk ke `main` ubah ke **`Selesai`** dan centang checklist `Syarat selesai` (`- [x]`).
  4. Jika environment lokal memiliki skill `jatinangor-notion-task`, rujuk skill tersebut untuk detail skema Notion dan format pembaruan halaman.

## 3. Struktur Repo

```text
prototype/          app.py (Streamlit) dan modul Python murni (data, ahp, scenarios, ranking, spatial, dashboard)
data/               README.md (kamus data), 4 CSV Paper UTS (alternatives, criteria, performance, ahp_pairwise),
                    serta 2 CSV spasial konseptual (corridor_nodes, corridor_transfers)
tests/              test_*.py dan fixtures/expected_rankings.csv (regresi dari paper)
docs/               model-reference.md, work-plan.md, peta-kode-tim.md, demo-script.md,
                    catatan-temuan-lanjutan.md, ringkasan-proyek-dan-role1.md,
                    panduan-data-nyata.md, laporan-audit-role1.md, serah-terima-dataset-role1.md,
                    paper/ (naskah paper UAS + img/ gambar)
tools/              audit_paper_vs_repo.py (audit data/*.csv terhadap naskah paper)
```

Status saat ini: seluruh modul inti (`data.py`, `ahp.py`, `scenarios.py`, `ranking.py`, `spatial.py`, `dashboard.py`, dan `app.py`) sudah terimplementasi dan terintegrasi di `main`, termasuk dukungan kriteria AHP dinamis (`C8–C15`) serta peta transit koridor Jatinangor (`pydeck`). Seluruh file Python di `prototype/`, `tests/`, dan `tools/` memakai sintaks ringkas serta penamaan bahasa Indonesia tanpa komentar maupun docstring penjelasan.

## 4. Perintah, Dependensi, & Dokumentasi Setup

Jalankan dari root repo dengan virtual environment `.venv` (`.venv/` sudah di-gitignore):

```sh
python -m pip install -r prototype/requirements.txt
python -m streamlit run prototype/app.py     # http://localhost:8501
python -m pytest -v                          # di Windows tanpa aktivasi venv: .\.venv\Scripts\python.exe -m pytest -v
```

- Saat ini `prototype/requirements.txt` mem-pin `numpy==2.5.4`, `pydeck==0.9.3`, dan `streamlit==1.67.0` (`pytest` dipasang terpisah untuk pengujian lokal).
- Jangan menambah dependensi tanpa alasan. Jika sebuah modul membutuhkan dependensi runtime baru, wajib pin versinya di `prototype/requirements.txt` (sesuai versi yang terpasang dan teruji di `.venv`).
- **Wajib perbarui panduan setup di `README.md` atau `docs/`:** Setiap kali selesai mengerjakan sesuatu yang memerlukan langkah setup atau konfigurasi tambahan (misalnya pembuatan/aktivasi `.venv`, paket atau tool dev baru seperti `pytest`, environment variable, data/aset eksternal, atau perintah baru untuk menjalankan/menguji fitur), **tambahkan atau perbarui arahannya di [README.md](README.md) atau dokumen relevan di `docs/`** pada commit/PR yang sama agar anggota tim lain langsung tahu cara menjalankannya.

## 5. Invariant Model (JANGAN dilanggar)

- **ID dan urutan** selalu A1–A5 dan C1–C7. Pertahankan urutan baris/kolom CSV saat konversi ke NumPy. A0 (status quo) tidak punya baris kinerja.
- **Arah kriteria** dibaca dari `data/criteria.csv`, bukan hardcode: C1, C2, C4, C6 = *cost*; C3, C5, C7 = *benefit*.
- **Presisi:** hitung dengan float penuh, tanpa pembulatan antara. Bulatkan hanya untuk tampilan (skor 4 desimal). Jangan melonggarkan toleransi tes demi menutupi selisih pembulatan.
- **AHP:** pertahankan `0.333` apa adanya (jangan diganti 1/3). Normalisasi kolom → rata-rata baris = bobot. λmax aproksimasi = rata-rata `(A @ w) / w`. `CR = ((lambda_max - 7) / 6) / 1.32`. CR baseline = `0.00586460`; bobot C1–C7 = `0.1837, 0.1045, 0.1837, 0.3031, 0.1045, 0.0602, 0.0602`.
- **Skenario:** S0 = baseline AHP. S1/S2/S3 selalu dimulai dari S0, set bobot tetap, lalu skala sisa bobot secara proporsional ke total yang ditentukan (lihat tabel di [docs/model-reference.md](docs/model-reference.md)).
- **TOPSIS:** normalisasi vektor; jarak Euklides; jika kedua jarak 0 → skor netral `0.5`.
- **SAW:** benefit = nilai / maks kolom; cost = min kolom / nilai.
- **Peringkat:** urut skor menurun pada presisi penuh; selisih ≤ `1e-12` berbagi peringkat (competition ranking: 1, 1, 3).
- **Validasi input** (hanya 35 sel kinerja yang boleh diedit): semua sel finite dan numerik; C1, C2 > 0; C3, C5 dalam 0–100 dan masing-masing minimal satu nilai positif; C4, C6, C7 dalam 1–5 (boleh pecahan). Pesan error harus menyebut **sel atau kriteria** yang salah. **Sembunyikan hasil** saat input tidak valid.
- **Reset** mengembalikan matriks paper dan skenario S0.
- **CSV:** UTF-8, titik desimal.

## 6. Pembagian Peran, Batas Modul, & Deliverable

Tetap pada lane masing-masing. Kontrak antarmuka mengikuti [docs/model-reference.md](docs/model-reference.md) (bagian *Team handoffs*).

| # | Peran | Menyerahkan |
| --- | --- | --- |
| 1 | Data & validasi | Loader CSV default (`prototype/data.py`); validasi edit dengan error per sel/kolom |
| 2 | AHP & skenario | Bobot baseline + CR (`prototype/ahp.py`); bobot aktif per ID skenario |
| 3 | TOPSIS & SAW | Skor dan peringkat per alternatif dari `(matriks, bobot, arah)` (`prototype/ranking.py`) |
| 4 | Dashboard & integrasi | Editor, selector, tabel bobot/peringkat, grafik perbandingan S0 vs aktif, reset (`prototype/app.py`) |
| 5 | QA & demo | Tes otomatis dari fixture; skenario S0 → S1 → edit → reset; dokumentasi README & uji di laptop kedua |

Aturan lintas-peran & deliverable wajib per modul baru di `prototype/`:
- Implementasikan modul sebagai **Python murni** (tanpa import `streamlit`, tanpa state global mutabel, presisi float penuh) sesuai [docs/model-reference.md](docs/model-reference.md). `app.py` hanya UI dan pemanggilan.
- Sertakan file tes otomatis di `tests/test_<modul>.py` dan verifikasi seluruh suite lulus via `python -m pytest -v` (atau `.\.venv\Scripts\python.exe -m pytest -v`).
- Perbarui `prototype/requirements.txt` dengan versi ter-pin jika modul memakai dependensi runtime baru.
- Perbarui [README.md](README.md) atau `docs/` jika pekerjaan menambah kebutuhan setup, dependensi, atau perintah eksekusi baru.
- Jangan mengubah fungsi/signature milik peran lain tanpa memberi tahu pengguna. Jika perlu, usulkan perubahan, bukan menimpa.
- Jangan menggandakan logika yang sudah ada di modul lain.

## 7. Target Penerimaan (acceptance)

- Baseline TOPSIS (S0): A5 peringkat 1, skor **0.8665**. S1: A2 peringkat 1, skor **0.6138**.
- Di S1, mengubah A5/C6 dari `5` ke `1` → A5 ke peringkat 1 dengan TOPSIS `1.0000`.
- Hasil harus cocok dengan seluruh `tests/fixtures/expected_rankings.csv` pada 4 desimal dan peringkat identik.

## 8. Konvensi Kode & Bahasa

- **Bahasa UI:** Indonesia (konsisten dengan `app.py`; label skenario `S0 · Dasar`, `S1 · Biaya`, `S2 · Kelancaran arus`, `S3 · Pejalan kaki`). Dokumentasi teknis boleh Inggris atau Indonesia, ikuti file yang diedit.
- **Penamaan kode berbahasa Indonesia:** Gunakan bahasa Indonesia yang jelas untuk semua nama fungsi, variabel, parameter, kelas, dan konstanta di seluruh file Python (`prototype/`, `tests/`, `tools/`), mis. `muat_kinerja`, `validasi_kinerja`, `hitung_ahp`, `bobot_aktif`, `skor_topsis`, `skor_saw`, `urutkan_skor`, `HasilAHP`, `RingkasanDasbor`.
  - **Pengecualian tetap (jangan diubah):** nama file modul yang sudah ada (`data.py`, `ahp.py`, `scenarios.py`, `ranking.py`, `spatial.py`, `dashboard.py`, `app.py`, `audit_paper_vs_repo.py`), nama kolom CSV (`alternative`, `criterion`, `direction`, dll.), kunci hasil peringkat (`score`, `rank`), kunci `st.session_state`/widget Streamlit, awalan tes `test_` untuk `pytest`, serta istilah baku metode/pustaka (`AHP`, `TOPSIS`, `SAW`, `CR`, `CI`, `RI`, `lambda_max`).
- **Sintaks simpel dan mudah dijelaskan:** Tulis alur yang lurus, eksplisit, dan mudah dipresentasikan. Pecah logika panjang menjadi fungsi kecil dengan satu tanggung jawab jelas; hindari abstraksi berlebihan, comprehension berlapis yang rumit, atau trik syntax yang sulit dijelaskan.
- **Tanpa komentar dan docstring di file `.py`:** Jangan menambahkan komentar penjelasan kode (`# ...`) maupun docstring di dalam `prototype/`, `tests/`, dan `tools/`. Biarkan nama fungsi dan variabel bahasa Indonesia menjelaskan alurnya, lalu catat kontrak atau penjelasan teknis di `docs/` (mis. `docs/model-reference.md`, `docs/peta-kode-tim.md`).
- **Standar Python:** Python 3, type hints pada fungsi publik, fungsi kecil dan murni, tanpa state global.
- **Lingkup edit:** Perubahan kecil dan terfokus. Jangan refactor atau memformat ulang kode di luar tugas.
- **Nama modul baru:** Di `prototype/` gunakan huruf kecil dan underscore (`snake_case`) sesuai peran; untuk modul baru gunakan nama yang jelas dan ringkas.

## 9. Etika Data & Klaim

- **Jangan mengarang** angka, referensi, atau bukti lapangan. Bedakan data sintetis/usulan konseptual dari hasil empiris.
- Jangan mengubah nilai di `data/*.csv` atau `tests/fixtures/expected_rankings.csv` tanpa persetujuan pengguna. Nilai itu transkripsi dari paper.
- Konsistensi AHP yang dipakai adalah **estimasi aproksimasi**. Nyatakan demikian di UI/dokumen.
- Hasil tes PASS hanya berlaku untuk yang dicakup tes, bukan validitas ilmiah model.

## 10. Alur Kerja Tim (git)

- **Cek branch aktif terlebih dahulu (`git branch --show-current`):** Buat branch fitur baru dari `main` (`feat/<topik>` atau `feat/<peran>-<topik>`) sebelum mulai mengedit, lalu buka PR. Jangan menumpuk pekerjaan baru di branch milik tugas/PR lain, dan jangan push langsung ke `main`.
- **Pengecualian:** pemilik repo (akun GitHub `FathanARY`) boleh meminta commit/push langsung ke `main`, kapan pun. Berlaku hanya jika pemilik sendiri yang memintanya; anggota lain tetap lewat branch dan PR.
- Satu PR = satu peran/tujuan. Sebutkan file kontrak yang disentuh.
- Jalankan app dan tes yang relevan sebelum PR, pastikan `git status` bersih dari file sementara maupun `.venv/`, dan cantumkan hasilnya di deskripsi PR.
- Jika perubahan menambah langkah setup baru, pastikan arahannya sudah ditulis di `README.md` atau `docs/` sebelum membuka PR / push.
- Jangan commit `.venv/`, `.env*`, atau `secrets.toml`. Jangan membaca atau menyimpan kredensial.

## 11. Cara Bekerja sebagai Agent

- Pertanyaan status atau "apa langkah berikutnya" cukup dijawab dari file ini, `docs/`, dan tracker Notion. Jangan mulai audit atau mengedit tanpa diminta.
- Baca [docs/model-reference.md](docs/model-reference.md) dan modul terkait sebelum mengedit. Jangan menebak kontrak.
- Jangan dump CSV besar ke percakapan, ambil bagian relevan saja.
- Jika ada ambiguitas pada rumus, data, atau batas peran, **tanyakan ke pengguna** daripada berasumsi.
- Saat selesai, laporkan: apa yang diubah, apa yang dites, dan apa yang belum diverifikasi.
