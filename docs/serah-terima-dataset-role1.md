# Serah Terima Dataset — Role 1 (Data & Validasi)

**Repo:** `FathanARY/jatinangor-mobility-dss`
**Commit acuan:** `7e4b3b3` (merge PR #8) di `main`
**Tanggal serah terima:** sesi ini
**Penyerah:** Role 1 (Data & Validasi)
**Penerima:** Role 5 (QA & Demo)

---

## 1. Daftar berkas yang diserahkan

| Berkas | Isi | Baris | SHA-256 |
|---|---|---|---|
| `data/alternatives.csv` | 5 paket A1–A5 | 6 | `d2b726118d9a78026fbc07c92bc1df0dfd79ea195ff17a73a0aebc0e71a87692` |
| `data/criteria.csv` | 7 kriteria C1–C7 | 8 | `bd71ccfc8f5607dbe8f8357bd56fdfb14c962f80b80a8e5d2f6bccc293e9736a` |
| `data/performance.csv` | Matriks kinerja 5×7 | 6 | `90bd471bfb60e0656338c751bc1087ab88ae7bbbe9ff093ded508f4bf645dc6b` |
| `data/ahp_pairwise.csv` | Matriks AHP 7×7 | 8 | `fd6b17c254ec5f30c568722d11bd7f98fb70a745acf2b957906790813f31c235` |
| `tests/fixtures/expected_rankings.csv` | 20 TOPSIS + 5 SAW + rank | 26 | `96fbfe72ba538e17bca7848410cf51ad25c3a1f6a81b2afc26a1d81c81822e85` |

Periksa ulang dengan:

```sh
sha256sum data/*.csv tests/fixtures/*.csv
```

---

## 2. Hasil audit terhadap paper

**Sumber:** `paper-ieee/paper-dss-jatinangor-ieee.md` (Paper UTS, Section IV)

**Harness:** `tools/audit_paper_vs_repo.py` — 154 pemeriksaan, hasil akhir:

```
checks dijalankan: 154
SEMUA COCOK dengan paper.
```

| Yang diaudit | Hasil |
|---|---|
| 49 sel matriks AHP vs persamaan §IV.C | cocok |
| 7 bobot AHP vs Tabel III | cocok |
| λmax / CI / CR | cocok 8 desimal: `7.04644765` / `0.00774128` / `0.00586460` |
| 35 sel matriks kinerja vs Tabel IV | cocok |
| 20 skor TOPSIS (S0–S3) + urutan vs Tabel VI | cocok |
| 5 skor SAW + peringkat vs Tabel V | cocok |
| 25 baris fixture termasuk kolom `rank` | cocok |
| 7 arah kriteria cost/benefit | cocok |
| 5 nama alternatif vs Tabel II | cocok |
| 7 nama + satuan kriteria vs Tabel III | cocok |

### Dua cacat yang ditemukan dan sudah diperbaiki

| # | Cacat | Perbaikan | Commit |
|---|---|---|---|
| 1 | `docs/model-reference.md` mengatributkan matriks AHP ke Table IV; di paper itu persamaan tanpa nomor di §IV.C | Dipisah | `df88a80` (PR #8, merged) |
| 2 | `criteria.csv` menulis C5 "Akses **dan** keterandalan feeder"; paper, `.tex`, dan PDF menulis "Akses**/**keterandalan feeder" | Diseragamkan + regression test | `df88a80` (PR #8, merged) |

### Satu kolom yang BUKAN transkripsi verbatim

Kolom `description` di `alternatives.csv` adalah **ringkasan untuk UI**, bukan salinan kalimat paper. Tiga dari lima berbeda kata dari Tabel II:

| Alternatif | CSV | Paper |
|---|---|---|
| A1 | "Penataan titik naik-turun…" | "Kanalisasi titik naik-turun…" |
| A3 | "…**dan** pengaturan gerakan…" | "…**serta** pengaturan gerakan…" |
| A4 | "…parkir **atau** perpindahan moda…" | "…parkir**/**perpindahan moda…" |

A2 dan A5 sudah identik. Ini **bukan** cacat yang diperbaiki di PR #8 karena deskripsi adalah teks tampilan, bukan nilai yang dihitung; tetapi penerima perlu tahu bahwa kolom ini tidak bisa dipakai sebagai kutipan paper. Harness memeriksa kolom ini hanya sebatas: terisi, dan tidak tertukar antar-baris.

---

## 3. Kontrak yang berlaku untuk pemakai dataset

- **Urutan wajib.** A1–A5 dan C1–C7 harus tetap urut; loader menolak CSV yang menyimpang dan menyebut baris pertama yang berbeda.
- **Arah dibaca dari data.** `direction` di `criteria.csv` menentukan cost/benefit. Arah tak dikenal → `ValueError`, bukan diam-diam dianggap cost.
- **Rentang validasi:** C1, C2 > 0; C3, C5 pada 0–100 dengan minimal satu nilai positif per kolom; C4, C6, C7 pada 1–5 (boleh pecahan).
- **`validate_performance()` selalu mengembalikan `list[str]`**, kecuali satu kasus di bagian 5.
- **Encoding:** UTF-8; berkas ber-BOM juga diterima (`utf-8-sig`).
- **Jangan ubah nilai CSV tanpa persetujuan** (AGENTS.md §9) — berkas ini transkripsi paper.

---

## 4. Batas audit — yang TIDAK diverifikasi

Ini bagian yang harus dibaca penerima, bukan dilewati.

1. **Tidak ada uji di browser/Streamlit.** `streamlit` tidak terpasang di environment audit, jadi `tests/test_app.py` gagal: pytest melaporkan `AssertionError`, dan di dalam stderr subprosesnya terbaca `ModuleNotFoundError: No module named 'streamlit'`. Uji ini gagal juga sebelum perubahan Role 1, jadi bukan regresi — tetapi artinya **validasi-di-editor belum pernah terbukti hijau**.
2. **`pandas` juga absen**, sehingga `tests/test_ranking_integration.py` (dari Role 3) tidak bisa dikoleksi. `python -m pytest -q` di `main` berhenti di error koleksi ini.
3. **Audit membandingkan angka dan teks, bukan kebenaran ilmiah.** "Cocok" berarti cocok dengan paper, bukan bahwa modelnya valid.
4. **Tabel I paper (charting 15 studi) tidak diaudit ulang** ke `paper/md/`; itu punya pemeriksaan sendiri di `test_reproducibility.py` blok 2–5 (PASS), dijalankan terpisah.
5. **Uji di laptop kedua belum dilakukan.**
6. **NumPy 2.4.6 sistem**, bukan pin `2.5.4` di `requirements.txt` — tidak ada `.venv`.

---

## 5. Temuan keamanan (audit boundary, bukan perbaikan)

Audit ini menguji boundary `berkas CSV → loader` dan `edit pengguna → validasi`.
**Tidak ada temuan berkategori tinggi.** Satu isu sedang sudah diketahui dan sengaja belum diperbaiki:

| Tingkat | Temuan | Lokasi |
|---|---|---|
| sedang | `validate_performance()` melempar `OverflowError` untuk `int` Python raksasa, melanggar kontrak "tidak pernah raise" | `prototype/data.py:332` |

```
$ python -c "...validate_performance([[10**400]*7 for _ in range(5)])"
OverflowError: int too large to convert to float
```

**Keterjangkauan rendah dari UI:** editor Streamlit menghasilkan `float`, dan `float('1e400')` bernilai `inf` (bukan `OverflowError`). Jadi ini celah kontrak, bukan crash yang bisa dipicu pengguna lewat dashboard. Perbaikan satu token: tambahkan `OverflowError` ke `except` di `prototype/data.py`.

Hasil uji boundary lain, semuanya aman:

| Uji | Hasil |
|---|---|
| Sel CSV berisi formula (`=HYPERLINK(...)`) | diteruskan mentah ke nama — **bukan** celah di loader; konsumen UI yang wajib aman |
| Path traversal `../../etc/passwd` | `FileNotFoundError` (tidak lolos) |
| `/etc/passwd` | `ValueError` |
| Baris CSV pendek | `ValueError` dengan nama kolom dan baris |
| `inf` / `nan` / `-inf` | dilaporkan sebagai pesan, tidak raise |
| String 10 MB | dijawab satu pesan, tidak raise |
| `data.py` impor `streamlit`? | tidak; hanya `csv`, `pathlib`, `typing`, `numpy` |

---

## 6. Cara memverifikasi ulang

```sh
cd pasca-uts/jatinangor-mobility-dss
git checkout main && git pull --ff-only

python -m pytest tests/test_data.py -q      # 39 passed
python -m pytest tests/test_ahp.py -q       # 7 passed

cd ../audit
python tools/audit_paper_vs_repo.py          # 154 checks, exit 0
```

---

## 7. Checklist persetujuan

Penerima mengisi dan menandai:

- [ ] Checksum kelima berkas cocok dengan tabel bagian 1
- [ ] `python -m pytest tests/test_data.py -q` → 39 passed
- [ ] `python tools/audit_paper_vs_repo.py` → exit 0, semua cocok
- [ ] Membaca bagian 4 (batas audit) dan menerima bahwa uji browser/Streamlit belum terbukti
- [ ] Mengetahui isu `OverflowError` di `data.py` dan menerima penundaan perbaikannya
- [ ] Setuju dataset dipakai sebagai input default dashboard tanpa perubahan nilai

**Disetujui oleh:** ____________________  **Tanggal:** ____________

**Catatan penerima:**

