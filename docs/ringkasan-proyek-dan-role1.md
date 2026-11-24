# Ringkasan Proyek Pasca-UTS & Pekerjaan Role 1

Dokumen ini menjelaskan dua hal: gambaran besar proyek ini, lalu rincian apa yang
sudah dikerjakan Role 1 (Data & Validasi). Ditulis dengan bahasa awam — tidak
mengasumsikan pembaca paham istilah MCDM, AHP, TOPSIS, atau SAW.

Terakhir diperbarui: setelah PR #11 dibuka (commit `da293ba`).

---

## Bagian 1 — Proyek ini bikin apa

### Satu kalimat

Dashboard untuk memilih satu dari lima cara memperbaiki lalu lintas di Jatinangor.

### Masalah yang mau dijawab

Jalan Raya Jatinangor menghubungkan beberapa kampus besar (Unpad, ITB, IPDN,
Ikopin). Masalahnya berulang: angkutan berhenti sembarangan, trotoar terputus,
sinyal tidak terkoordinasi, dan tidak ada angkutan pengumpan (feeder) yang
menghubungkan gerbang kampus.

Pemerintah punya anggaran terbatas. Pertanyaannya: **paket perbaikan mana yang
dikerjakan lebih dulu?**

### Lima paket yang dibandingkan

| Kode | Nama paket | Isi singkat |
| --- | --- | --- |
| A1 | Titik henti dan drop-off | Rapikan tempat naik-turun dan parkir |
| A2 | Trotoar dan penyeberangan inklusif | Trotoar nyambung, ramp, penyeberangan bersinyal |
| A3 | Rekayasa arus dan sinyal | Koordinasi lampu lalu lintas |
| A4 | Feeder dan parkir komunal | Angkutan pengumpan + parkir bersama |
| A5 | Paket terpadu | Gabungan A1–A4 secara bertahap |

### Tujuh kriteria penilaian

Setiap paket dinilai dari tujuh sudut. Ada dua jenis arah:

- **cost** — makin kecil angkanya, makin bagus
- **benefit** — makin besar angkanya, makin bagus

| Kode | Kriteria | Arah | Penjelasan awam |
| --- | --- | --- | --- |
| C1 | Rata-rata tundaan | cost | Berapa detik kendaraan tertahan |
| C2 | Antrean maksimum | cost | Seberapa panjang antrean kendaraan |
| C3 | Kelayakan berjalan kaki | benefit | Seberapa nyaman trotoarnya |
| C4 | Risiko konflik penyeberangan | cost | Seberapa berbahaya menyeberang |
| C5 | Akses dan keterandalan feeder | benefit | Seberapa mudah angkutan pengumpan diakses |
| C6 | Beban biaya CAPEX–OPEX | cost | Seberapa mahal membangun dan merawat |
| C7 | Keselarasan antar-lembaga | benefit | Seberapa mudah disepakati antar instansi |

### Tiga metode hitung, dan tugasnya masing-masing

| Metode | Pertanyaan yang dijawab | Keluaran |
| --- | --- | --- |
| **AHP** | "Kriteria mana yang lebih penting?" | 7 bobot yang totalnya 1,00 |
| **TOPSIS** | "Paket mana paling dekat ke kondisi ideal?" | Skor dan peringkat (metode utama) |
| **SAW** | "Kalau dihitung dengan cara lebih sederhana, hasilnya sama?" | Skor dan peringkat (pembanding) |

Kenapa dipakai dua metode pemeringkatan? Bukan untuk cari yang "benar", tetapi
untuk menunjukkan bahwa urutan bisa berbeda tergantung cara menghitung. Kalau
dua metode sepakat, kesimpulannya lebih kuat. Kalau berbeda, itu jadi bahan
diskusi — bukan error.

### Skenario: inti dari demo

Bobot kriteria bisa diubah. Ini yang membuat dashboard berguna: pengguna bisa
bertanya "kalau biaya lebih penting, pemenangnya berubah tidak?"

| Skenario | Yang diubah | Pemenang | Skor |
| --- | --- | --- | --- |
| S0 · Dasar | bobot AHP apa adanya | A5 | 0.8665 |
| S1 · Biaya | bobot biaya (C6) dinaikkan | A2 | 0.6138 |
| S2 · Kelancaran arus | bobot tundaan (C1) dinaikkan | A5 | 0.8939 |
| S3 · Pejalan kaki | bobot walkability (C3) dinaikkan | A5 | 0.8976 |

Pesan yang ingin disampaikan ke penguji: **tidak ada pemenang mutlak**. Peringkat
berubah kalau prioritas berubah. Itu justru gunanya alat bantu keputusan.

### Pembagian lima peran

```
CSV  →  [Role 1: validasi]  →  [Role 2: bobot AHP]
     →  [Role 3: TOPSIS/SAW]  →  [Role 4: dashboard]
     →  [Role 5: tes & demo]
```

| Peran | Tugas | Status |
| --- | --- | --- |
| 1 · Data & validasi | Baca CSV, periksa isian salah | **Selesai, masuk `main`** |
| 2 · AHP & skenario | Bobot kriteria, CR, preset skenario | Selesai, masuk `main` |
| 3 · TOPSIS & SAW | Skor dan peringkat | Selesai, masuk `main` |
| 4 · Dashboard | Tampilan Streamlit | PR #10 terbuka |
| 5 · QA & demo | Tes regresi, naskah demo | PR #7 terbuka (29 tes gagal) |

### Batas penting: datanya bukan hasil survei

Seluruh angka di `data/*.csv` adalah **transkripsi dari Paper UTS**, dan paper itu
menyebut datanya sintetis. Artinya hasil dashboard ini adalah **ilustrasi
sensitivitas model**, bukan rekomendasi kebijakan dan bukan bukti lapangan.

Kalimat ini wajib muncul di demo. Kalau ditutupi, kesimpulannya bisa
ditafsirkan sebagai klaim empiris yang tidak pernah diukur.

Untuk mengganti dengan data nyata, lihat `docs/panduan-data-nyata.md`.

---

## Bagian 2 — Role 1 mengerjakan apa

### Tugasnya cuma dua

1. **Membaca data dari file CSV**
2. **Memeriksa kalau ada yang salah isi**

Tidak menghitung bobot. Tidak menghitung peringkat. Tidak membuat tampilan.
Itu peran lain.

### Isi pekerjaannya

| Berkas | Ukuran | Isi |
| --- | --- | --- |
| `prototype/data.py` | 414 baris | 7 fungsi publik |
| `tests/test_data.py` | 511 baris | 39 tes otomatis |
| `tools/audit_paper_vs_repo.py` | 500 baris | 154 pemeriksaan terhadap paper |

### Tujuh fungsi, dijelaskan dengan bahasa awam

#### 1. `load_alternatives()` — daftar lima paket

Membaca `data/alternatives.csv`, mengembalikan daftar lima paket lengkap dengan
nama dan deskripsinya.

```
A1 - Titik henti dan drop-off
A2 - Trotoar dan penyeberangan inklusif
A3 - Rekayasa arus dan sinyal
A4 - Feeder dan parkir komunal
A5 - Paket terpadu
```

Dipakai dashboard untuk memberi label pada tabel dan grafik.

#### 2. `load_criteria()` — daftar tujuh kriteria

Membaca `data/criteria.csv`, mengembalikan kode, nama, satuan, dan arah tiap
kriteria.

```
C1 | Rata-rata tundaan            | detik/kendaraan | cost
C4 | Risiko konflik penyeberangan | skor 1–5        | cost
C6 | Beban biaya CAPEX–OPEX       | skor 1–5        | cost
```

#### 3. `load_performance()` — tabel angka 5×7

Membaca `data/performance.csv`. Hasilnya tabel 5 baris (paket) × 7 kolom
(kriteria) = 35 angka. Ini data yang nanti diedit pengguna di dashboard.

#### 4. `load_benefit_mask()` — mana kriteria "makin besar makin bagus"

Mengembalikan tujuh nilai True/False:

```
[False False True False True False True]
          ↑C3        ↑C5         ↑C7
```

`True` berarti benefit. TOPSIS dan SAW memakai ini untuk tahu ke arah mana harus
menilai. Nilainya dibaca dari kolom `direction` di CSV, bukan ditulis di kode.

#### 5. `validate_performance()` — pemeriksa isian

**Ini fungsi terpenting di modul ini.** Pengguna bisa mengedit 35 angka lewat
dashboard, jadi harus ada yang memeriksa apakah isiannya masuk akal.

Aturan yang diterapkan:

| Kriteria | Aturan |
| --- | --- |
| C1, C2 | Harus lebih besar dari 0 |
| C3, C5 | Antara 0–100, dan tiap kriteria minimal punya satu nilai positif |
| C4, C6, C7 | Antara 1–5, boleh pecahan seperti 3.2 |

Contoh keluaran nyata:

```
Pengguna isi C4 di A2 = 7   →  ["A2, C4 harus di antara 1 dan 5 (diterima 7)."]
Pengguna kosongkan C6 di A5 →  ["A5, C6 harus berupa angka hingga."]
Daftar kosong []            →  artinya semua valid
```

**Kenapa C3 dan C5 butuh "minimal satu nilai positif"?** Karena perhitungan SAW
membagi dengan nilai terbesar di kolom. Kalau seluruh kolom nol, pembagiannya
gagal. Jadi dicegah sejak di validasi, bukan dibiarkan meledak nanti.

#### 6. `reset_performance()` — kembalikan ke angka awal

Pengguna mengacak-acak tabel, lalu menekan tombol reset. Fungsi ini
mengembalikan angka paper semula.

Detail kecil yang penting: fungsi ini mengembalikan **salinan baru**, bukan objek
yang sama. Kalau tidak begitu, reset pertama bisa merusak reset berikutnya.

#### 7. `benefit_mask_from_criteria()` — fungsi bantu

Menerjemahkan kolom `direction` menjadi True/False. Dipakai oleh fungsi nomor 4.
Dipisah supaya bisa diuji sendiri tanpa menyentuh file.

### Tiga hal yang membuat pekerjaan ini lebih sulit dari kelihatannya

#### Pertama: tidak boleh crash, dalam kondisi apa pun

Dashboard wajib **menyembunyikan hasil** ketika input belum valid. Kalau fungsi
validasi melempar error, dashboard ikut mati dan pengguna melihat layar merah.

Karena itu fungsi ini diuji dengan input yang sengaja aneh:

| Input aneh | Hasil yang benar |
| --- | --- |
| `None` | Mengembalikan pesan |
| `{"a": 1}` (dict) | Mengembalikan pesan |
| Angka tunggal `5` | Mengembalikan pesan |
| List bergerigi `[[1,2],[3]]` | Mengembalikan pesan |
| Generator | Mengembalikan pesan |
| `np.matrix` | Mengembalikan pesan |
| String 10 MB | Mengembalikan pesan |
| `NaN` / `inf` / `-inf` | Mengembalikan pesan per sel |

#### Kedua: arah kriteria dibaca dari CSV, bukan ditulis mati di kode

Bayangkan arah ditulis langsung di kode sebagai `cost` untuk C4. Lalu ada yang
salah ketik di CSV menjadi `cos`. Sistem akan diam saja, menganggapnya cost,
dan ranking jadi salah tanpa satu pun peringatan.

Solusinya: selalu baca ulang dari CSV, dan **tolak** nilai yang tidak dikenal.

```
Arah kriteria hanya boleh 'benefit' atau 'cost'; nilai tidak dikenal: C1=cos
```

#### Ketiga: urutan baris harus dijaga

Kolom matriks diakses berdasarkan posisi, bukan nama. Kalau CSV diacak, kolom
bergeser dan semua perhitungan jadi salah tanpa error.

Karena itu urutan A1–A5 dan C1–C7 dipaksa, dan pelanggarannya dilaporkan:

```
Urutan ID salah pada baris 6: diterima 'XX', diharapkan 'A5'.
Urutan baku: A1, A2, A3, A4, A5.
```

### Dua masalah nyata yang ditemukan dan diperbaiki

#### Masalah 1 — tipe `np.matrix` membuat crash

**Gejala:**

```
TypeError: only 0-dimensional arrays can be converted to Python scalars
```

**Sebab:** kode memakai `matrix.astype(float)`. Untuk tipe khusus `np.matrix`,
hasil konversinya tetap `np.matrix`, lalu operasi berikutnya meledak.

**Perbaikan:** diganti ke `np.array(...)`, yang otomatis menurunkan tipe khusus
menjadi array biasa.

**Bukti sesudah perbaikan:** input `np.matrix` sekarang mengembalikan 14 pesan,
tidak lagi crash.

#### Masalah 2 — nama C5 tidak persis seperti paper

| Sumber | Tulisan |
| --- | --- |
| Paper Tabel III | `Akses/keterandalan feeder` |
| Sumber `.tex` dan PDF | `Akses/keterandalan feeder` |
| `data/criteria.csv` (sebelum) | `Akses dan keterandalan feeder` |

Bedanya hanya garis miring menjadi kata "dan". Maknanya sama, tetapi berkas CSV
ini seharusnya **transkripsi persis** dari paper. Sudah diperbaiki, dan ditambah
tes baru yang mengunci ketujuh nama kriteria supaya tidak terulang.

### Alat audit: 154 pemeriksaan

Karena data harus sama dengan paper, dibuat alat pemeriksa
`tools/audit_paper_vs_repo.py`. Alat ini menghitung ulang semuanya dari CSV lalu
membandingkan dengan angka di paper.

| Yang diaudit | Hasil |
| --- | --- |
| 49 sel matriks AHP | cocok |
| 7 bobot AHP | cocok |
| λmax / CI / CR sampai 8 desimal | cocok |
| 35 sel matriks kinerja | cocok |
| 20 skor TOPSIS pada S0–S3 | cocok |
| 5 skor SAW dan peringkatnya | cocok |
| 25 baris fixture, termasuk kolom `rank` | cocok |
| Nama, satuan, dan arah tujuh kriteria | cocok |
| Jumlah baris, urutan ID, duplikat | cocok |

Hasil akhir: **154 pemeriksaan, semuanya cocok.**

Alat ini juga diuji balik dengan sengaja merusak data delapan cara berbeda
(ubah satu angka, tukar baris, hapus baris, ubah huruf besar-kecil, ubah tanda
hubung, ubah arah, ubah nama). **Semuanya tertangkap** — jadi alat ini bukan
pemeriksa yang selalu bilang "aman".

### Cara menjalankan sendiri

```sh
cd pasca-uts/jatinangor-mobility-dss

# 39 tes Role 1
python -m pytest tests/test_data.py -q

# 154 pemeriksaan terhadap paper
python tools/audit_paper_vs_repo.py
```

### Satu celah yang belum diperbaiki

```python
validate_performance([[10**400]*7 for _ in range(5)])
→ OverflowError: int too large to convert to float
```

Melanggar aturan "tidak boleh crash". Tetapi **tidak bisa dipicu dari dashboard**,
karena isian pengguna selalu menjadi `float`, dan `float('1e400')` menghasilkan
`inf` — yang ditangani dengan benar sebagai pesan, bukan error.

Butuh `10**309` ke atas untuk memicunya. Angka `10**300` masih aman.
Perbaikannya satu kata: tambahkan `OverflowError` pada `except` di
`prototype/data.py:332`.

---

## Bagian 3 — Status dan sisa pekerjaan

### Sudah selesai dan masuk `main`

| Hal | Bukti |
| --- | --- |
| `prototype/data.py` | 414 baris, 7 fungsi |
| `tests/test_data.py` | 511 baris, 39 tes lulus |
| Crash `np.matrix` | hilang |
| Koreksi nama C5 | commit `df88a80` |
| Audit 154 pemeriksaan | semua cocok |

### Masih menunggu

| Hal | Siapa yang mengerjakan |
| --- | --- |
| Merge PR #11 (alat audit + serah terima) | pemilik repo |
| PR #7 Role 5 — 29 tes gagal | Role 5 |
| Pasang `streamlit` dan `pandas` | butuh izin pemilik |
| Perbaiki `OverflowError` | 5 menit, belum dikerjakan |

### Yang belum pernah terbukti

Dua tes di `tests/test_app.py` **belum pernah terlihat lulus**, karena `streamlit`
tidak terpasang di environment pengembangan. Begitu juga
`tests/test_ranking_integration.py` yang butuh `pandas`.

Artinya: validasi yang berjalan **di dalam editor dashboard** belum pernah
dibuktikan bekerja. Yang sudah terbukti adalah fungsi validasinya sendiri.

---

## Berkas terkait

| Berkas | Isi |
| --- | --- |
| `docs/model-reference.md` | Rumus, format data, aturan validasi (sumber kebenaran) |
| `docs/panduan-data-nyata.md` | Cara mengganti data sintetis dengan data lapangan |
| `docs/serah-terima-dataset-role1.md` | Rekaman serah terima, checksum, checklist |
| `docs/laporan-audit-role1.md` | Laporan audit yang lebih panjang |
| `docs/work-plan.md` | Rencana kerja lima peran |
