# Naskah Uji & Demo — Role 5 (QA & demo)

Dokumen ini dipakai dua kali: sebagai **checklist uji manual** di browser (O5-6) dan sebagai **urutan demo ±4 menit** (O5-7). Angka acuan diambil dari `tests/fixtures/expected_rankings.csv` dan [model-reference.md](model-reference.md). Jangan menulis angka lain di sini tanpa sumber.

> Semua modul Role 1–4 sudah ada di `main`. Kalau banner **"Mode Pratinjau (Stub)"** muncul di layar, berarti `prototype/ranking.py` gagal diimpor di laptop itu. Hentikan uji dan cek instalasi, karena skor stub tidak berubah saat sel diedit.

## 0. Persiapan (laptop demo / laptop kedua)

1. Ikuti bagian *Setup and run locally* di [README.md](../README.md) dari nol: buat `.venv`, install `prototype/requirements.txt`, install `pytest`.
2. `python -m pytest -v -rs` harus hijau dengan **0 skipped, 0 failed**. Catat jumlah `passed`; pada 2026-12-05 hasilnya 205 passed di Windows.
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

## 3. Fitur ekstensi

Alur utama fitur ekstensi sudah dites otomatis di `tests/test_app.py` (lihat [skenario-uji-e2e.md](skenario-uji-e2e.md)). Uji manual di sini fokus pada hal yang **tidak bisa** dicek AppTest: expander *Kondisi 12 Titik*, berkas unduhan sungguhan, dan tampilan peta. Mulai dari kondisi bersih (klik **Reset ke data paper & S0**).

| # | Aksi | Hasil yang diharapkan |
| --- | --- | --- |
| 1 | Buka *Edit Pairwise AHP C1–C7*, pilih **C1 terhadap C4**, ubah rasio ke `2` | Teks resiprokal C4 terhadap C1 menjadi `0.500000`. CR dasar berubah dari `0.0059`, total bobot tetap `1.0000`, status data *Simulasi hasil edit*. |
| 2 | Ubah rasio yang sama ke `9` | Muncul peringatan CR aproksimasi ≥ 0.10, tetapi tabel peringkat dan peta tetap tampil. |
| 3 | Klik **Pulihkan pairwise** | CR kembali `0.0059`, A5 TOPSIS `0.8665`. |
| 4 | Pilih **Mode Per Titik** di peta | Tabel *Prioritas Urgensi & Rekomendasi Paket Per Titik (#1–#12)* berisi N1–N12; titik berwarna merah/jingga/abu-abu sesuai legenda. |
| 5 | Buka *Kondisi 12 Titik*, ubah kelima skor **N5** menjadi `1` | Peringkat urgensi N5 turun ke bawah tabel; warna N5 di peta berubah. |
| 6 | Di editor yang sama, isi skor kemacetan N5 = `7` | Error menyebut `N5, congestion_score harus di antara 1 dan 5`. Peta Mode Per Titik dan tabel #1–#12 **tersembunyi**. Kembalikan ke `1`. *(Tidak bisa dites otomatis.)* |
| 7 | Buka *Profil simulasi*, klik **Unduh .json** | Berkas `profil-dss-jatinangor.json` terunduh dan bisa dibuka sebagai teks JSON. |
| 8 | Klik **Reset ke data paper & S0**, lalu **Unggah .json** berkas dari langkah 7 | Pesan *berhasil diimpor*; perubahan N5 kembali dan tabel #1–#12 sama dengan sebelum reset. |
| 9 | Unggah berkas yang bukan JSON (mis. ganti nama `.txt` jadi `.json`) | Pesan *Profil .json tidak valid*, state dashboard tidak berubah. |
| 10 | Klik **Simpan Profil Lokal**, lalu **Reset**, lalu **Muat Profil Lokal** | Pesan sukses menyebut `local_profiles/profil_lokal.json`; state sebelum reset kembali. `git status` tidak menunjukkan berkas baru (folder di-ignore). |

Angka CR dan urgensi pada langkah 1, 2, dan 5 **tidak punya acuan paper**. Cek arah perubahannya saja, jangan dipresentasikan sebagai hasil paper.

## 4. Urutan demo ±4 menit

1. **(30 dtk) Konteks.** Lima paket intervensi A1–A5, tujuh kriteria C1–C7. Data kinerja **sintetis** dari Tabel IV *Paper UTS*; hasil adalah ilustrasi sensitivitas model, bukan rekomendasi kebijakan.
2. **(45 dtk) Bobot AHP.** Tunjukkan bobot S0 dan CR `0.0059`. Sebut bahwa CR adalah **estimasi aproksimasi** (λmax dari rata-rata `(A·w)/w`).
3. **(45 dtk) Hasil S0.** A5 (paket terintegrasi) unggul di TOPSIS `0.8665` dan SAW `0.9639`. Jelaskan singkat pertukaran A1/A3 antarmetode.
4. **(45 dtk) Skenario S1.** Prioritas biaya menaikkan C6. A2 (trotoar & penyeberangan inklusif) naik ke peringkat 1 dengan `0.6138`.
5. **(45 dtk) Edit langsung.** A5/C6 `5 → 1`: kalau beban biaya A5 rendah, A5 kembali unggul dengan skor `1.0000`. Lalu tunjukkan satu input tidak valid dan hasil yang tersembunyi.
6. **(30 dtk) Reset & penutup.** Reset ke data paper dan S0. Tes otomatis memastikan 25 skor paper tereproduksi; itu membuktikan implementasi sesuai rumus, **bukan** validitas ilmiah model.

Kalau waktu tersisa, tambahkan demo singkat fitur ekstensi: Mode Per Titik lalu simpan dan muat profil (§3 langkah 4, 5, dan 10). Tetap tegaskan bahwa skor kondisi 12 titik adalah ilustrasi konseptual, bukan survei lapangan.

## 5. Laporan uji

Isi setelah uji selesai.

| Tanggal | Laptop / OS | Python | `pytest` | Alur §1 | Kasus §2 | Ekstensi §3 | Catatan |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-12-05 | Laptop utama (Syamil) / Windows 11 Pro, Chrome headless otomatis | 3.13.5 | 205 passed, 0 skipped | Lulus | Lulus | Lulus, 1 temuan UI | `main` @ `c9fdd93`. Rincian di bawah. |

### Rincian uji 2026-12-05 (laptop utama)

- **§1:** semua angka sesuai tabel di atas, termasuk opsional S2 (A5 `0.8939`) dan S3 (A5 `0.8976`, A2 `0.6657`). Setelah reset, skor A5 kembali `0.8665`, yang hanya mungkin jika matriks kembali ke Tabel IV.
- **§2:** kelima kasus tidak valid menampilkan pesan dengan sel/kriteria yang tepat. Tabel peringkat, grafik, dan peta tersembunyi. A4/C7 = `2.5` diterima.
- **§3:**
  - Pairwise C1/C4 = `2` memberi resiprokal `0.500000` dan CR `0.0215`. Rasio `9` memberi peringatan CR `0.1215` dengan hasil tetap tampil. *Pulihkan pairwise* mengembalikan CR `0.0059`.
  - N5 = `1` menurunkan N5 dari #2 ke #12 (urgensi `0.00`). N5 kemacetan = `7` memunculkan error `N5, congestion_score harus di antara 1 dan 5 (diterima 7).` dan menyembunyikan peta serta tabel Per Titik.
  - Unggah ulang JSON setelah reset memulihkan tabel #1–#12 persis sama. File bukan JSON ditolak tanpa mengubah state. Simpan → reset → muat profil lokal berhasil, dan `git status` tetap bersih.
- **Terverifikasi sebagian:** Chrome headless membatalkan unduhan *Unduh .json*. URL yang dibuka tombol itu sudah dicek: mengembalikan `profil-dss-jatinangor.json` (`Content-Disposition: attachment`, JSON valid, bisa diunggah ulang). Klik sekali di browser biasa saat uji laptop kedua.
- **Temuan UI:** panel *Edit Pairwise AHP C1–C7* tertutup sendiri saat peringatan CR muncul atau hilang. Dicatat di [catatan-temuan-lanjutan.md](catatan-temuan-lanjutan.md).
- Screenshot bukti (termasuk cadangan presentasi S0 dan S1) disimpan di luar repo, di folder `bukti-uji-manual/` milik Syamil.

Uji **laptop kedua** belum dilakukan.
