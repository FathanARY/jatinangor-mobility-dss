# Audit: `docs/model-reference.md` vs Paper UTS

**Tanggal:** sesi ini
**Paper sumber:** `/home/rafif/Kuliah/SMT5/DSS/paper-ieee/paper-dss-jatinangor-ieee.md` (386 baris)
**Repo:** `/home/rafif/Kuliah/SMT5/DSS/pasca-uts/jatinangor-mobility-dss`
**Harness:** `tools/audit_paper_vs_repo.py` — 154 checks

## Kesimpulan

Dari 154 pemeriksaan, **154 cocok** setelah dua perbaikan di PR #8. Sebelum perbaikan ada 2 mismatch (atribusi tabel dan nama C5). Seluruh angka tidak pernah bermasalah: matriks, bobot, CR, 20 skor TOPSIS, dan 5 skor SAW adalah transkripsi yang benar.

| Lapisan | Hasil |
|---|---|
| Matriks AHP pairwise (`data/ahp_pairwise.csv` vs persamaan §IV.C) | cocok, 49 sel |
| Bobot AHP C1–C7 vs Tabel III | cocok, 4 desimal |
| λmax / CI / CR vs §IV.C | cocok 8 desimal (7.04644765 / 0.00774128 / 0.00586460) |
| Matriks kinerja (`performance.csv` vs Tabel IV) | cocok, 35 sel |
| Skenario S0–S3, jumlah bobot = 1 | cocok |
| TOPSIS 4 skenario × 5 alternatif + urutan | cocok, 20 skor |
| SAW S0 + peringkat | cocok, 5 skor |
| `tests/fixtures/expected_rankings.csv` (25 baris + rank) | cocok |
| Arah kriteria (cost/benefit) | cocok, 7 baris |
| Nama alternatif vs Tabel II | cocok, 5 baris |
| Nama & unit kriteria vs Tabel III | cocok, 7 baris |
| Atribusi nomor tabel | cocok setelah perbaikan |
| Klaim edit A5/C6 → 1.0000 | benar (dihitung ulang, cocok) |

## Mismatch 1 — atribusi tabel di `docs/model-reference.md` (DIPERBAIKI)

Dokumen menyatakan matriks AHP dan matriks kinerja sama-sama berasal dari Table IV:

> "...the AHP pairwise matrix and synthetic performance matrix (Table IV)..."

Faktanya di paper, keduanya di dua tempat berbeda:

| Objek | Lokasi sebenarnya di paper |
|---|---|
| Matriks AHP pairwise | persamaan `$$ A = \begin{pmatrix}...` di **§IV.C**, tanpa nomor tabel |
| Matriks kinerja sintetis | **Tabel IV** (baris 238: "Matriks kinerja sintetis $X_{5\times7}$") |

Bukti: hanya ada enam caption tabel (I–VI) di paper, dan tidak satu pun bernama matriks AHP.

Sudah diperbaiki menjadi:

> "...the AHP pairwise matrix as an unnumbered equation in Section IV.C, the synthetic performance matrix (Table IV)..."

Harness turun dari 3 mismatch → 1 setelah perbaikan ini.

## Mismatch 2 — nama C5 (DIPERBAIKI)

| Sumber | Nilai |
|---|---|
| Paper Tabel III (baris 190) | `Akses/keterandalan feeder` |
| `.tex` dan PDF terkompilasi | `Akses/keterandalan feeder` |
| `data/criteria.csv` baris 6 (sebelum) | `Akses dan keterandalan feeder` |

Selisih: garis miring `/` menjadi kata "dan". Maknanya sama, tapi ini bukan transkripsi persis — dan AGENTS.md §9 menyebut CSV ini transkripsi paper.

Diperbaiki di tiga tempat pada commit `df88a80`: `data/criteria.csv` baris 6, `tests/test_data.py:114`, dan `tests/test_data.py:150`.

Ditambah satu regression test baru, `test_criteria_names_are_transcribed_verbatim_from_the_paper`, yang mengunci ketujuh nama kriteria. Sudah dibuktikan **merah** saat nama lama dikembalikan, dan **hijau** setelah diperbaiki.

Label ini terlihat pengguna: `prototype/dashboard.py:448` menampilkan `criterion["name"]` di tabel bobot.

## Yang BUKAN mismatch (sudah diverifikasi)

**Klaim `A5/C6 5→1 → TOPSIS 1.0000`.** Tidak ada di paper, jadi sempat saya curigai karangan. Saya hitung ulang dari CSV: hasilnya A5 = `1.0` persis dan peringkat 1. Klaim **benar**; ini target penerimaan tambahan yang diturunkan tim, bukan kutipan paper.

**Aturan teknis yang tidak ada di paper** — wajar sebagai keputusan implementasi, bukan salah kutip:

- toleransi `1e-12` dan competition ranking: tidak disebut paper.
- skor netral `0.5` saat kedua jarak TOPSIS nol: paper hanya memerintahkan "jangan membagi dengan penyebut nol" (§IV.D), tidak menyebut 0.5.
- pembulatan 4 desimal: **ada** di paper.

**Angka di README dan `docs/work-plan.md`** (0.8665, 0.6138, bobot S0, CR): cocok semua.

**`ahp.py`**: diimpor lalu `calculate_ahp()` dipanggil (modul ini tidak punya CLI), keluarannya `weights=[0.1837...0.0602]`, `cr=0.00586460`, `lambda_max=7.04644765`, `ci=0.00774128` — cocok persis paper.

**Konsistensi internal paper**: `.md` dan `.tex` memuat 30 angka empat-desimal yang identik, 73 desimal identik. Tidak ada versi yang saling bertentangan.

## Cara menjalankan ulang

```sh
cd <root repo>
python tools/audit_paper_vs_repo.py    # exit 0 jika bersih
```

Harness sudah dibuktikan **bisa merah** lewat tiga mutasi pada salinan scratch:

| Mutasi | Tertangkap |
|---|---|
| `performance.csv` A5/C1 `44.8` → `44.9` | ya, 19 kegagalan |
| `expected_rankings.csv` rank A3 `4` → `3` | ya, 1 kegagalan |
| `criteria.csv` arah C4 `cost` → `benefit` | ya, 1 kegagalan |

Catatan: percobaan pertama gagal mendeteksi karena harness versi awal punya dua dict angka paper yang tidak pernah dipakai dan tidak memeriksa kolom `rank`. Itu bug harness saya sendiri, sudah diperbaiki sebelum audit dijalankan.

## Batas audit ini

- Audit membandingkan **angka dan teks**, bukan kebenaran ilmiah model. PASS hanya berarti cocok dengan paper.
- Tabel I (data charting 15 paper) tidak diaudit ke PDF sumber di `paper/md/`; itu sudah punya audit sendiri (`audit-temuan-tabel-I-domino.md`, `test_reproducibility.py` blok 2–5, PASS).
- `tests/test_app.py` masih gagal 2 tes karena `streamlit` tidak terpasang di environment ini, bukan karena mismatch data.
