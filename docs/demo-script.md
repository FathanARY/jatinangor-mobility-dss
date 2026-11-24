# Naskah Uji & Demo — Role 5 (QA & demo)

Dokumen ini dipakai dua kali: sebagai **checklist uji manual** di browser (O5-6) dan sebagai **urutan demo ±4 menit** (O5-7). Angka acuan diambil dari `tests/fixtures/expected_rankings.csv` dan [model-reference.md](model-reference.md). Jangan menulis angka lain di sini tanpa sumber.

> Status: draf. Langkah 3–5 baru bermakna setelah `prototype/scenarios.py` (Role 2) dan `prototype/ranking.py` (Role 3) masuk ke `main`. Selama banner **"Mode Pratinjau (Stub)"** masih muncul, skor di layar adalah salinan fixture dan **tidak** berubah saat sel diedit. Itu bukan bukti mesin benar.

## 0. Persiapan (laptop demo / laptop kedua)

1. Ikuti bagian *Setup and run locally* di [README.md](../README.md) dari nol: buat `.venv`, install `prototype/requirements.txt`, install `pytest`.
2. `python -m pytest -v` harus hijau. Catat jumlah `passed` / `skipped`. Tes regresi di `tests/test_fixture_regression.py` di-skip selama modul Role 2/3 belum ada; setelah keduanya masuk, **tidak boleh ada skip** di file itu.
3. `python -m streamlit run prototype/app.py`, buka `http://localhost:8501`.
4. Catat OS, versi Python, dan hasil langkah 2 untuk laporan uji laptop kedua.

## 1. Alur utama: S0 → S1 → edit → reset

| # | Aksi | Hasil yang diharapkan |
| --- | --- | --- |
| 1 | Buka app tanpa mengubah apa pun | Status data: *Data asli paper (Tabel IV)*. Skenario `S0 · Dasar`. CR dasar `0.0059 (aproksimasi)`. Bobot C1–C7 `0.1837, 0.1045, 0.1837, 0.3031, 0.1045, 0.0602, 0.0602`. Total bobot `1.0000`. |
| 2 | Lihat tabel TOPSIS S0 | A5 `0.8665` (1), A2 `0.5911` (2), A4 `0.4585` (3), A3 `0.2532` (4), A1 `0.2314` (5). |
| 3 | Lihat tabel SAW S0 | A5 `0.9639` (1), A2 `0.6712` (2), A4 `0.6191` (3), A1 `0.5752` (4), A3 `0.5739` (5). A1 dan A3 bertukar posisi dibanding TOPSIS; ini **bukan bug**. |
| 4 | Pilih `S1 · Biaya` | Bobot C6 = `0.2500`, C7 = `0.0500`, total tetap `1.0000`. TOPSIS: A2 `0.6138` (1), A5 `0.5547` (2), A1 `0.4970` (3), A4 `0.4140` (4), A3 `0.3895` (5). Grafik menampilkan S0 vs S1. |
| 5 | Masih di S1, ubah sel **A5 / C6** dari `5` ke `1` | Status data berubah ke *Simulasi hasil edit*. TOPSIS: **A5 peringkat 1, skor `1.0000`**. |
| 6 | Klik **Reset ke data paper & S0** | Matriks kembali ke Tabel IV, skenario kembali `S0 · Dasar`, status *Data asli paper*, A5 `0.8665` peringkat 1. |

Opsional: pilih `S2 · Kelancaran arus` (A5 `0.8939` peringkat 1) dan `S3 · Pejalan kaki` (A5 `0.8976` peringkat 1, A2 naik ke 2 dengan `0.6657`).

Fixture paper hanya memuat SAW untuk S0. Skor SAW pada S1–S3 tidak punya acuan resmi, jadi jangan dipresentasikan sebagai angka paper.

## 2. Input tidak valid (O5-2)

Lakukan satu per satu dari kondisi bersih (klik reset di antara kasus). Untuk setiap kasus: muncul pesan error yang **menyebut sel atau kriteria**, dan tabel peringkat serta grafik **tersembunyi**.

| Kasus | Aksi | Pesan harus menyebut |
| --- | --- | --- |
| Sel kosong | Hapus isi A1 / C1 | A1, C1 |
| Skor di luar 1–5 | A2 / C4 = `7` | A2, C4, rentang 1–5 |
| Indeks negatif | A3 / C3 = `-5` | A3, C3, rentang 0–100 |
| Pembagi nol | A1 / C2 = `0` | A1, C2, harus > 0 |
| Kolom benefit nol semua | C5 = `0` untuk A1–A5 | C5, minimal satu nilai positif |
| Pecahan valid | A4 / C7 = `2.5` | **Tidak ada** error; hasil tetap tampil |

Aturan ini sudah dites otomatis di `tests/test_data.py`. Uji manual di sini memastikan pesannya benar-benar sampai ke UI.

## 3. Urutan demo ±4 menit

1. **(30 dtk) Konteks.** Lima paket intervensi A1–A5, tujuh kriteria C1–C7. Data kinerja **sintetis** dari Tabel IV *Paper UTS*; hasil adalah ilustrasi sensitivitas model, bukan rekomendasi kebijakan.
2. **(45 dtk) Bobot AHP.** Tunjukkan bobot S0 dan CR `0.0059`. Sebut bahwa CR adalah **estimasi aproksimasi** (λmax dari rata-rata `(A·w)/w`).
3. **(45 dtk) Hasil S0.** A5 (paket terintegrasi) unggul di TOPSIS `0.8665` dan SAW `0.9639`. Jelaskan singkat pertukaran A1/A3 antarmetode.
4. **(45 dtk) Skenario S1.** Prioritas biaya menaikkan C6. A2 (trotoar & penyeberangan inklusif) naik ke peringkat 1 dengan `0.6138`.
5. **(45 dtk) Edit langsung.** A5/C6 `5 → 1`: kalau beban biaya A5 rendah, A5 kembali unggul dengan skor `1.0000`. Lalu tunjukkan satu input tidak valid dan hasil yang tersembunyi.
6. **(30 dtk) Reset & penutup.** Reset ke data paper dan S0. Tes otomatis memastikan 25 skor paper tereproduksi; itu membuktikan implementasi sesuai rumus, **bukan** validitas ilmiah model.

## 4. Laporan uji

Isi setelah uji selesai.

| Tanggal | Laptop / OS | Python | `pytest` | Alur §1 | Kasus §2 | Catatan |
| --- | --- | --- | --- | --- | --- | --- |
| | | | | | | |
