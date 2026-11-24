# Panduan Mengganti Data Sintetis dengan Data Lapangan

Dokumen ini menjelaskan cara mengganti seluruh angka sintetis di `data/*.csv`
dengan data nyata Jatinangor, supaya dashboard bisa dipakai untuk keputusan
sungguhan, bukan hanya ilustrasi.

**Baca dulu bagian "Kabar yang harus didengar"** — pekerjaan ini bukan pekerjaan
ganti file CSV. Bagian itu menjelaskan kenapa.

Terakhir diperbarui: setelah PR #11 dibuka (commit `da293ba`).

---

## Kabar yang harus didengar dulu

### Mengganti CSV bukan bagian tersulit

Kalau `data/performance.csv` diganti begitu saja dengan angka realistis, ini
yang rusak:

```
4 failed, 35 passed
```

Bukan hanya empat tes. Yang ikut rusak:

| Yang rusak | Kenapa |
| --- | --- |
| 4 tes di `tests/test_data.py` | Ada tes yang mengunci angka paper |
| `tests/fixtures/expected_rankings.csv` | 25 skor paper tidak lagi berlaku |
| Aturan validasi | Batas `1–5` dan `0–100` dikunci mati di `prototype/data.py` |
| Delapan berkas lain | Angka 0.8665 dan 0.6138 tersebar di `README.md`, `AGENTS.md`, `docs/work-plan.md`, `tests/test_app.py`, `tests/test_dashboard.py`, dan lainnya |
| `data/ahp_pairwise.csv` | Matriks bobot masih karangan |

### Perkiraan waktu yang jujur

| Fase | Waktu |
| --- | --- |
| Menyusun rubrik | 1 minggu |
| Pengumpulan lapangan | 2–3 minggu |
| Data institusional (biaya, wawancara) | 2 minggu |
| Ganti data dan hitung ulang tes | 3 hari |
| **Total** | **6–8 minggu** |

Bottleneck-nya bukan pengukuran lapangan. **Bottleneck-nya perizinan dan
penjadwalan wawancara instansi**, yang bisa memakan 3 minggu sendiri.

### Kalau ini tugas kuliah, bukan riset

Skala di atas adalah skala skripsi. Untuk UAS ada tiga pilihan yang lebih wajar
— lihat bagian terakhir dokumen ini.

---

## Bagian 1 — Tujuh kriteria, cara mengambil datanya

### C1 — Rata-rata tundaan (cost, detik/kendaraan)

**Yang dibutuhkan:** berapa detik kendaraan tertahan di segmen koridor.

**Cara mengukur:**

1. Tentukan minimal tiga segmen di koridor 4,2 km (misal: dekat gerbang Unpad,
   simpang Ikopin, dan satu titik tengah).
2. Dua surveyor berdiri di ujung segmen dengan stopwatch tersinkron.
3. Catat waktu tempuh kendaraan sampel dari ujung ke ujung.
4. Ulangi pada jam sibuk pagi (06.30–08.30) dan sore (16.00–18.00).
5. Ambil rata-rata.

**Alat:** stopwatch, formulir catat, HP untuk merekam, rompi agar terlihat.

**Waktu:** 2 orang × 3 hari.

**Kesalahan yang sering terjadi:** mencampur periode pengukuran. Tundaan pagi dan
sore berbeda jauh; jangan dirata-ratakan jadi satu tanpa memisahkan periode.

### C2 — Antrean maksimum (cost, meter)

**Yang dibutuhkan:** panjang antrean terpanjang yang teramati.

**Cara mengukur:**

1. Dilakukan bersamaan dengan C1, di titik yang sama.
2. Setiap 15 menit, ukur panjang antrean dari ujung belakang sampai garis henti.
3. Catat angka terpanjang dari seluruh periode.
4. Kalau tidak ada meteran laser: hitung jumlah kendaraan, lalu kalikan panjang
   rata-rata kendaraan (mobil 4,5 m; motor 2 m; sesuaikan komposisinya).

**Alat:** meteran laser, atau formulir hitung kendaraan.

**Waktu:** menyatu dengan C1, tidak menambah hari.

### C3 — Kelayakan berjalan kaki (benefit, indeks 0–100)

**Catatan penting:** paper menyebut aturan penyusunan indeks ini
**belum ditetapkan**. Jadi ini bukan pekerjaan "tinggal ukur" — rubriknya harus
dibuat dulu.

**Langkah menyusun rubrik:**

1. Tentukan komponen yang dinilai. Usulan minimal:
   - lebar efektif trotoar (meter)
   - kontinuitas (persentase panjang yang tersambung)
   - ada tidaknya hambatan (PKL, tiang, lubang)
   - ada tidaknya ramp dan ubin taktil
   - ada tidaknya peneduh
2. Beri bobot tiap komponen, total 1,00.
3. Tentukan cara mengubah tiap komponen menjadi skor 0–100.
4. Tulis rumusnya di `docs/model-reference.md` **sebelum** turun ke lapangan.

**Cara mengukur:**

1. Telusuri 4,2 km, catat tiap komponen per 100 meter.
2. Gabungkan dengan bobot dari rubrik.
3. Hasilnya satu angka 0–100 per paket.

**Alat:** meteran/troli ukur, kamera, GPS atau aplikasi peta untuk menandai titik.

**Waktu:** 2 hari untuk 4,2 km, 2 orang.

### C4 — Risiko konflik penyeberangan (cost, skor 1–5)

**Yang dibutuhkan:** skor risiko, bukan jumlah kejadian mentah.

**Cara mengukur:**

1. Pilih titik penyeberangan yang ada (paper menyebut rencana tiga titik).
2. Rekam video 1 jam pada tiga periode berbeda.
3. Hitung *conflict rate*: jumlah konflik kendaraan–pejalan kaki per 100
   penyeberang. Konflik = kendaraan harus mengerem atau menambah jalur.
4. Petakan angka itu ke skala 1–5 memakai rubrik yang Anda tentukan.

**Alat:** kamera/tripod, formulir hitung.

**Waktu:** 2 hari.

**Kesalahan yang sering terjadi:** menghitung "nyaris celaka" sebagai konflik
biasa. Buat definisi tertulis dulu, supaya dua pengamat menghasilkan angka yang
sama.

### C5 — Akses dan keterandalan feeder (benefit, indeks 0–100)

**Catatan penting:** sama seperti C3, rubriknya belum ada dan harus dibuat dulu.

**Komponen usulan:**

| Komponen | Cara mengukur |
| --- | --- |
| Jangkauan | Jarak berjalan kaki rata-rata dari gerbang kampus ke halte terdekat (meter) |
| Frekuensi | Jumlah kendaraan per jam pada jam sibuk |
| Keterandalan | Simpangan baku *headway*; makin kecil makin andal |

**Sumber data gratis:**

1. Cek apakah ada data GTFS dari aplikasi transportasi publik.
2. Kalau tidak ada, observasi halte selama 2 jam dan catat waktu kedatangan tiap
   kendaraan.
3. Hitung selisih antar-kedatangan, lalu hitung simpangan bakunya.

**Waktu:** 3 hari.

### C6 — Beban biaya CAPEX–OPEX (cost, skor 1–5)

**Yang dibutuhkan:** skor biaya, **bukan angka rupiah**.

**Cara mengumpulkan:**

1. Minta RAB (rencana anggaran biaya) tiap paket ke DPU atau Dishub.
2. Kalau tidak tersedia, minta harga satuan pekerjaan yang berlaku, lalu susun
   estimasi sendiri dengan asumsi yang ditulis terbuka.
3. Tentukan horizon biaya (misal 5 tahun) — CAPEX dan OPEX harus dijumlahkan
   dalam horizon yang sama.
4. Konversi ke skala 1–5 secara relatif antar paket: paket termurah = 1,
   termahal = 5.

**Sumber:** dokumen perencanaan daerah, wawancara instansi, harga satuan
kontraktor.

**Waktu:** 2 minggu, karena butuh izin dan jadwal.

**Kesalahan yang sering terjadi:** mencampur CAPEX saja dengan CAPEX+OPEX dalam
satu tabel. Tentukan sejak awal, dan tulis di dokumen.

### C7 — Keselarasan antar-lembaga (benefit, skor 1–5)

**Yang dibutuhkan:** skor kemudahan koordinasi, bukan jumlah rapat.

**Cara mengukur:**

1. Wawancara empat kelompok aktor:
   - pengelola jalan
   - pengelola lalu lintas / penegak hukum
   - pengelola kampus
   - komunitas pengguna dan operator angkutan
2. Untuk tiap paket, tanyakan tiga hal:
   - siapa yang berwenang menyetujui
   - siapa yang kemungkinan menolak, dan kenapa
   - apa yang dibutuhkan supaya disetujui
3. Beri skor 1–5 memakai rubrik yang Anda tentukan.

**Waktu:** 2 minggu untuk penjadwalan empat wawancara.

---

## Bagian 2 — Yang sering terlupakan

### A0 (kondisi sekarang) harus ditambahkan

Paper menyebut eksplisit:

> A0 (*do-nothing*) dipertahankan sebagai pembanding konseptual, tetapi **tidak
> dimasukkan** dalam matriks numerik karena nilai kinerjanya belum tersedia.

Artinya model saat ini **hanya bisa membandingkan paket satu dengan paket lain**.
Ia belum bisa menjawab "paket ini memperbaiki seberapa dibanding kondisi
sekarang".

Kalau data lapangan sudah ada, isi juga baris A0. Dengan begitu dashboard bisa
mengklaim hal yang jauh lebih berguna: "A5 menurunkan tundaan 22% dibanding
kondisi eksisting".

Teknisnya: tambah satu baris A0 di `data/performance.csv`, lalu sesuaikan
`ALTERNATIVE_IDS` di `prototype/data.py` dan tes yang mengunci jumlah baris.

### Matriks AHP juga harus diganti

`data/ahp_pairwise.csv` berisi matriks 7×7 yang masih karangan. Untuk data nyata,
bobot kriteria harus datang dari penilaian pakar.

**Cara:**

1. Untuk tiap kelompok aktor, minta 21 perbandingan berpasangan (7 kriteria,
   pasangan = 7×6/2 = 21).
2. Skala Saaty 1–9: "kalau memilih antara kriteria X dan Y, mana lebih penting,
   dan seberapa?"
3. Gabungkan empat matriks dengan rata-rata geometrik berbobot 0,25 per aktor,
   sesuai saran paper.
4. Hitung CR. Kalau di atas 0,10, minta aktor mengulang.

**Penting:** pertahankan desimal `0.333` apa adanya kalau muncul, jangan diganti
`1/3`. Ini aturan proyek yang sudah tertulis di `AGENTS.md`.

---

## Bagian 3 — Urutan pengerjaan

Kerjakan berurutan. Jangan paralel di awal, karena beberapa langkah saling
bergantung.

### Fase 1 — Menyusun rubrik (1 minggu)

1. Tentukan rubrik C3, C4, C5, C6, dan C7: bagaimana angka mentah menjadi skala.
2. Sepakati horizon biaya untuk C6.
3. Tulis semuanya di `docs/model-reference.md`.

**Tanpa rubrik, surveyor tidak tahu apa yang harus dicatat**, dan hasilnya tidak
bisa dibandingkan antar paket.

### Fase 2 — Pengumpulan lapangan (2–3 minggu)

1. C1 ditambah C2, dikerjakan bersamaan (3 hari).
2. C3, audit trotoar sepanjang 4,2 km (2 hari).
3. C4, observasi konflik penyeberangan (2 hari).
4. C5, observasi halte atau GTFS (3 hari).

### Fase 3 — Data institusional (2 minggu, paralel dengan Fase 2)

1. C6: ajukan permintaan RAB ke DPU atau Dishub.
2. C7: wawancara empat kelompok aktor.
3. AHP: minta 21 perbandingan dari tiap aktor.

### Fase 4 — Mengganti data dan menyesuaikan tes (3 hari)

1. Isi `data/performance.csv` dengan hasil pengukuran.
2. Isi `data/ahp_pairwise.csv` dengan hasil agregasi.
3. Hitung ulang `tests/fixtures/expected_rankings.csv` dari data baru.
4. Perbarui `_CRITERION_RULES` di `prototype/data.py` kalau skala berubah.
5. Perbarui angka di dokumentasi.
6. Jalankan tes, perbaiki yang gagal.

**Perhatikan:** `python tools/audit_paper_vs_repo.py` akan **merah** setelah data
diganti. Itu wajar — alat itu membandingkan dengan paper, sedangkan data Anda
sekarang bukan dari paper.

Yang perlu dibuat sebagai gantinya bukan menghapus alat itu, tetapi menambah
pemeriksa **konsistensi internal**: apakah jumlah baris benar, apakah urutan ID
benar, apakah ada nilai di luar rentang, apakah CR masih di bawah 0,10.

---

## Bagian 4 — Biaya realistis

| Fase | Waktu | Orang |
| --- | --- | --- |
| Menyusun rubrik | 1 minggu | 2 |
| Pengumpulan lapangan | 3 minggu | 4 surveyor |
| Data institusional | 2 minggu | 2 |
| Ganti data dan tes | 3 hari | 1 |
| **Total** | **6–8 minggu** | **4–5 orang** |

---

## Bagian 5 — Kalau ini tugas kuliah, bukan riset

Skala di atas adalah skala skripsi. Untuk UAS ada tiga pilihan yang lebih wajar.

### Pilihan 1 — Tetap sintetis, tapi beri label jelas

Tidak ada pekerjaan baru. Yang harus dilakukan: pastikan dashboard dan naskah
demo menyebut **"data ilustrasi, bukan hasil lapangan"**. Paper sudah memakai
kalimat ini, jadi tinggal disalin.

**Waktu tambahan:** 0. **Risiko:** penguji bisa bertanya "jadi ini tidak pernah
dites di lapangan?" — jawabannya jujur: memang belum, dan itu tertulis.

### Pilihan 2 — Sintetis, tetapi satu-dua kriteria diukur sungguhan

Ukur C1 dan C2 (tundaan dan antrean) secara nyata selama 3 hari. Sisanya tetap
ilustrasi, dengan label jelas per kolom.

Keuntungannya: Anda bisa mengatakan **"model ini sudah divalidasi dengan
pengukuran tundaan aktual di koridor"** tanpa mengarang delapan minggu
pekerjaan. Ini menunjukkan metodologi bisa jalan dengan data nyata.

**Waktu tambahan:** 3 hari lapangan ditambah 1 hari menyesuaikan tes.

**Cara menandai di dokumen:** beri kolom status per kriteria di
`docs/model-reference.md` — "terukur" untuk C1 dan C2, "ilustrasi" untuk sisanya.

### Pilihan 3 — Pakai data sekunder

Cari angka tundaan atau antrean dari studi yang sudah ada: laporan Dishub, BPS,
jurnal tentang koridor Jatinangor, atau skripsi sebelumnya. Kutip sumbernya.

**Waktu tambahan:** 2–3 hari mencari dan memverifikasi sumber.

**Risiko:** tahun pengukuran mungkin berbeda dari tahun Anda, dan lokasi
segmennya mungkin tidak persis sama. Tulis keterbatasan itu terbuka.

### Rekomendasi

**Pilihan 2.** Cukup tiga hari lapangan, hasilnya bisa dipertanggungjawabkan, dan
Anda punya cerita yang jelas saat demo: "kami mengukur tundaan dan antrean
sendiri; kriteria lain masih ilustrasi karena butuh akses data instansi."

Kalau waktu sangat sempit, **Pilihan 1** tetap sah — asalkan labelnya jujur.

---

## Berkas terkait

| Berkas | Isi |
| --- | --- |
| `docs/model-reference.md` | Rumus, format data, aturan validasi |
| `docs/ringkasan-proyek-dan-role1.md` | Gambaran proyek dan pekerjaan Role 1 |
| `docs/serah-terima-dataset-role1.md` | Rekaman serah terima dataset |
| `data/criteria.csv` | Definisi tujuh kriteria |
| `prototype/data.py` | `_CRITERION_RULES` berisi batas validasi yang perlu disesuaikan |
