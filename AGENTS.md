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

## 2. Sumber Kebenaran (urutan prioritas)

1. [docs/model-reference.md](docs/model-reference.md): rumus, format data, aturan validasi, target penerimaan. **Baca dulu sebelum mengubah logika.**
2. `tests/fixtures/expected_rankings.csv`: skor dan peringkat resmi dari paper (20 TOPSIS + 5 SAW).
3. `data/*.csv`: input default.
4. [README.md](README.md): cara menjalankan.

Jika kode dan dokumen bertentangan, **jangan memilih diam-diam**. Laporkan ke pengguna. Perubahan rumus atau angka harus diperbarui di `docs/model-reference.md` pada commit yang sama.

## 3. Struktur Repo

```text
prototype/          app.py (Streamlit) dan modul Python; requirements.txt
data/               alternatives.csv, criteria.csv, performance.csv, ahp_pairwise.csv
tests/fixtures/     expected_rankings.csv (regresi dari paper)
docs/               model-reference.md
```

Status saat ini: **tahap scaffold**. `app.py` baru menampilkan matriks dan selector skenario. AHP, TOPSIS, SAW, validasi, dan tes otomatis belum diimplementasi.

## 4. Perintah

Jalankan dari root repo dengan venv aktif (`.venv/` sudah di-gitignore).

```sh
python -m pip install -r prototype/requirements.txt
python -m streamlit run prototype/app.py     # http://localhost:8501
python -m pytest                              # setelah tes ditambahkan
```

Jangan menambah dependensi tanpa alasan. Saat ini hanya `streamlit==1.67.0` (NumPy akan dibutuhkan untuk perhitungan, tambahkan dengan versi di-pin ke `requirements.txt`).

## 5. Invariant Model (JANGAN dilanggar)

- **ID dan urutan** selalu A1–A5 dan C1–C7. Pertahankan urutan baris/kolom CSV saat konversi ke NumPy. A0 (status quo) tidak punya baris kinerja.
- **Arah kriteria** dibaca dari `data/criteria.csv`, bukan hardcode: C1, C2, C4, C6 = *cost*; C3, C5, C7 = *benefit*.
- **Presisi:** hitung dengan float penuh, tanpa pembulatan antara. Bulatkan hanya untuk tampilan (skor 4 desimal). Jangan melonggarkan toleransi tes demi menutupi selisih pembulatan.
- **AHP:** pertahankan `0.333` apa adanya (jangan diganti 1/3). Normalisasi kolom → rata-rata baris = bobot. λmax aproksimasi = rata-rata `(A @ w) / w`. `CR = ((λmax − 7) / 6) / 1.32`. CR baseline = `0.00586460`; bobot C1–C7 = `0.1837, 0.1045, 0.1837, 0.3031, 0.1045, 0.0602, 0.0602`.
- **Skenario:** S0 = baseline AHP. S1/S2/S3 selalu dimulai dari S0, set bobot tetap, lalu skala sisa bobot secara proporsional ke total yang ditentukan (lihat tabel di model-reference).
- **TOPSIS:** normalisasi vektor; jarak Euklides; jika kedua jarak 0 → skor netral `0.5`.
- **SAW:** benefit = nilai / maks kolom; cost = min kolom / nilai.
- **Peringkat:** urut skor menurun pada presisi penuh; selisih ≤ `1e-12` berbagi peringkat (competition ranking: 1, 1, 3).
- **Validasi input** (hanya 35 sel kinerja yang boleh diedit): semua sel finite dan numerik; C1, C2 > 0; C3, C5 dalam 0–100 dan masing-masing minimal satu nilai positif; C4, C6, C7 dalam 1–5 (boleh pecahan). Pesan error harus menyebut **sel atau kriteria** yang salah. **Sembunyikan hasil** saat input tidak valid.
- **Reset** mengembalikan matriks paper dan skenario S0.
- **CSV:** UTF-8, titik desimal.

## 6. Pembagian Peran & Batas Modul

Tetap pada lane masing-masing. Kontrak antarmuka mengikuti [docs/model-reference.md](docs/model-reference.md) (bagian *Team handoffs*).

| # | Peran | Menyerahkan |
| --- | --- | --- |
| 1 | Data & validasi | Loader CSV default; validasi edit dengan error per sel/kolom |
| 2 | AHP & skenario | Bobot baseline + CR; bobot aktif per ID skenario |
| 3 | TOPSIS & SAW | Skor dan peringkat per alternatif dari (matriks, bobot, arah) |
| 4 | Dashboard & integrasi | Editor, selector, tabel bobot/peringkat, grafik perbandingan S0 vs aktif, reset |
| 5 | QA & demo | Tes otomatis dari fixture; skenario S0 → S1 → edit → reset; uji di laptop kedua |

Aturan lintas-peran:
- Logika perhitungan hidup di **modul Python murni** (tanpa import Streamlit) agar bisa dites. `app.py` hanya UI dan pemanggilan.
- Jangan mengubah fungsi/signature milik peran lain tanpa memberi tahu pengguna. Jika perlu, usulkan perubahan, bukan menimpa.
- Jangan menggandakan logika yang sudah ada di modul lain.

## 7. Target Penerimaan (acceptance)

- Baseline TOPSIS (S0): A5 peringkat 1, skor **0.8665**. S1: A2 peringkat 1, skor **0.6138**.
- Di S1, mengubah A5/C6 dari `5` ke `1` → A5 ke peringkat 1 dengan TOPSIS `1.0000`.
- Hasil harus cocok dengan seluruh `expected_rankings.csv` pada 4 desimal dan peringkat identik.

## 8. Konvensi Kode & Bahasa

- **Bahasa UI:** Indonesia (konsisten dengan `app.py`; label skenario `S0 · Dasar`, `S1 · Biaya`, `S2 · Kelancaran arus`, `S3 · Pejalan kaki`). Dokumentasi teknis boleh Inggris atau Indonesia, ikuti file yang diedit.
- Python 3, type hints pada fungsi publik, fungsi kecil dan murni, tanpa state global.
- Perubahan kecil dan terfokus. Jangan refactor atau memformat ulang kode di luar tugas.
- Nama modul baru di `prototype/` dengan huruf kecil dan underscore (mis. `ahp.py`, `topsis.py`, `saw.py`, `validation.py`), sesuaikan dengan peran Anda.

## 9. Etika Data & Klaim

- **Jangan mengarang** angka, referensi, atau bukti lapangan. Bedakan data sintetis/usulan konseptual dari hasil empiris.
- Jangan mengubah nilai di `data/*.csv` atau `expected_rankings.csv` tanpa persetujuan pengguna. Nilai itu transkripsi dari paper.
- Konsistensi AHP yang dipakai adalah **estimasi aproksimasi**. Nyatakan demikian di UI/dokumen.
- Hasil tes PASS hanya berlaku untuk yang dicakup tes, bukan validitas ilmiah model.

## 10. Alur Kerja Tim (git)

- Branch fitur dari `main`: `feat/<peran>-<topik>`, lalu buka PR. Jangan push langsung ke `main`.
- **Pengecualian:** pemilik repo (akun GitHub `FathanARY`) boleh meminta commit/push langsung ke `main`, kapan pun. Berlaku hanya jika pemilik sendiri yang memintanya; anggota lain tetap lewat branch dan PR.
- Satu PR = satu peran/tujuan. Sebutkan file contract yang disentuh.
- Jalankan app dan tes yang relevan sebelum PR. Cantumkan hasilnya di deskripsi PR.
- Jangan commit `.venv/`, `.env*`, atau `secrets.toml`. Jangan membaca atau menyimpan kredensial.

## 11. Cara Bekerja sebagai Agent

- Pertanyaan status atau "apa langkah berikutnya" cukup dijawab dari file ini dan docs. Jangan mulai audit atau edit tanpa diminta.
- Baca `docs/model-reference.md` dan modul terkait sebelum mengedit. Jangan menebak kontrak.
- Jangan dump CSV besar ke percakapan, ambil bagian relevan saja.
- Jika ada ambiguitas pada rumus, data, atau batas peran, **tanyakan ke pengguna** daripada berasumsi.
- Saat selesai, laporkan: apa yang diubah, apa yang dites, dan apa yang belum diverifikasi.

