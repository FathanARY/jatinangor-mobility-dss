# Peta Kode untuk Tim — Jatinangor Mobility DSS

Panduan singkat 1 halaman agar seluruh anggota tim memahami alur kode di `prototype/` tanpa tenggelam di detail teknis.

---

## 1. Alur Data End-to-End

```mermaid
flowchart LR
    CSV["data/*.csv (7 file)"] --> Data["data.py<br/>Muat & validasi matriks + 12 titik"]
    CSV --> AHP["ahp.py<br/>Hitung bobot S0 & CR (7x7 / nxn)"]
    CSV --> Spatial["spatial.py<br/>Titik simpul & alur koridor"]
    Data --> Prof["profiles.py<br/>Simpan & muat profil JSON"]
    AHP --> Scen["scenarios.py<br/>Bobot aktif S0–S3"]
    Data --> Rank["ranking.py<br/>Skor TOPSIS & SAW + peringkat"]
    Scen --> Rank
    Data --> Dash["dashboard.py<br/>Orkestrasi snapshot & format UI"]
    AHP --> Dash
    Scen --> Dash
    Rank --> Dash
    Spatial --> Dash
    Dash --> App["app.py<br/>UI Streamlit + peta PyDeck"]
```

Aturan arsitektur: **hanya `app.py` yang mengimpor `streamlit` dan `pydeck`**. Tujuh modul lain di `prototype/` (`data`, `profiles`, `ahp`, `scenarios`, `ranking`, `spatial`, `dashboard`) adalah Python + NumPy murni sehingga bisa dites tanpa membuka browser.

---

## 2. Peran & Fungsi Kunci Tiap File (`prototype/`)

| File | Peran | Fungsi Utama | Input → Output Singkat |
|---|---|---|---|
| `data.py` | Role 1 | `muat_alternatif()`, `muat_kriteria()`, `muat_penanda_manfaat()`, `muat_kinerja()`, `validasi_kinerja()`, `reset_kinerja()`, `muat_kondisi_simpul()`, `validasi_kondisi_simpul()` | CSV `data/` → list dict, mask boolean, matriks kinerja, kondisi 12 titik `N1`–`N12`, dan daftar error validasi (mendukung kriteria kustom `C8+`). |
| `profiles.py` | Role 1 | `buat_data_profil()`, `validasi_data_profil()`, `serialisasi_profil_json()`, `urai_profil_json()`, `simpan_profil_lokal()`, `muat_profil_lokal()` | State simulasi (`scenario_id`, `matrix`, `custom_criteria`, `base_pairwise`, `node_conditions`) ↔ JSON skema v1 tervalidasi. |
| `ahp.py` | Role 2 | `muat_matriks_perbandingan()`, `hitung_ahp()`, `hitung_ahp_dinamis()`, `ambil_indeks_acak()` | `ahp_pairwise.csv` (atau matriks $n \times n$ dinamis) → `HasilAHP` berisi `(bobot, cr)` + `.lambda_max`, `.ci`. |
| `scenarios.py` | Role 2 | `bobot_aktif(id_skenario, bobot_dasar, id_kriteria=...)`, `catatan_skenario()` | ID skenario (`S0`–`S3`) + bobot dasar → vektor bobot aktif berjumlah `1.0` (ikut menskalakan kriteria kustom jika ada). |
| `ranking.py` | Role 3 | `skor_topsis()`, `skor_saw()`, `urutkan_skor()` | `(matriks, bobot, penanda_manfaat)` → skor `(5,)` dan dict peringkat `{"A1": {"score": ..., "rank": ...}, ...}`. |
| `spatial.py` | Role 3 & Role 4 | Role 3: `buat_rekomendasi_per_simpul()`; Role 4: `muat_simpul_koridor()`, `muat_alur_koridor()`, `buat_rekomendasi_spasial()`, `buat_detail_simpul()` | Kondisi N1–N12 + bobot AHP + skor TOPSIS → urgensi, peringkat, paket, alasan, dan warna per titik; fungsi Role 4 menyiapkan koordinat dan alur untuk peta koridor. |
| `dashboard.py` | Role 4 | `susun_baris_editor()`, `ambil_matriks_dari_baris()`, `susun_ringkasan_dasbor()`, `susun_kriteria_aktif()`, `format_*()` | Matriks editor, skenario, & kriteria kustom → `RingkasanDasbor` lengkap + baris tabel/grafik 4 desimal + label paket sehari-hari. |
| `app.py` | Role 4 | `tampilkan_dasbor()` | Interaksi browser → editor 5×$n$, panel kriteria kustom `C8–C15`, edit pairwise C1–C7, editor kondisi 12 titik, panel profil simulasi (simpan/muat lokal, unduh/unggah `.json`), pilih S0–S3, tabel TOPSIS/SAW, grafik, peta PyDeck (Mode Koridor / Mode Per Titik), dan tombol reset. |

---

## 3. Bagian yang Kelihatan Rumit (Padahal Intinya Sederhana)

1. **`class HasilAHP(tuple)` di `ahp.py`:** Terlihat panjang karena memakai `__new__` dan banyak `@property`. Fungsinya hanya agar hasil AHP bisa dipakai dua gaya: `bobot, cr = hitung_ahp()` **atau** `hasil.bobot`, `hasil.cr`, `hasil.lambda_max`.
2. **Validasi berlapis di `data.py` dan `ranking.py`:** Banyak `try/except` bukan rumus DSS, melainkan pagar supaya sel kosong, huruf, `NaN`, atau angka ekstrem dari editor mengembalikan **pesan error per sel** alih-alih membuat aplikasi crash.
3. **Pembulatan 4 desimal:** Semua perhitungan internal memakai float penuh. Pembulatan 4 desimal hanya dilakukan di fungsi `format_*` dan pembuat grafik di `dashboard.py`.
4. **Label paket sehari-hari di `dashboard.py`:** `data/alternatives.csv` tetap memakai istilah asli Paper UTS, sementara `muat_data_acuan()` di `dashboard.py` memetakan nama tampilan sehari-hari (`Gabungan empat paket (A1–A4)`, `Trotoar dan tempat menyeberang`, dll.) khusus untuk UI.

---

## 4. Peta Tes (`tests/`)

| File | Menguji |
|---|---|
| `test_data.py` | Loader CSV, mask arah kriteria, validasi per sel kinerja, dan kondisi 12 titik. |
| `test_profiles.py` | Skema profil JSON v1: buat, validasi, serialisasi, urai, simpan/muat lokal. |
| `test_ahp.py`, `test_dynamic_criteria.py` | Bobot & CR dasar, AHP $n \times n$ untuk `C8+`, dan `perbarui_sel_perbandingan()` (resiprokal otomatis). |
| `test_scenarios.py` | Preset S0–S3 dan penskalaan sisa bobot. |
| `test_ranking.py`, `test_ranking_integration.py` | Rumus TOPSIS/SAW, peringkat seri, dan kecocokan dengan fixture paper. |
| `test_fixture_regression.py` | Integritas fixture, 25 skor paper, dan target penerimaan `AGENTS.md` §7. |
| `test_spatial.py` | Peta koridor dan rekomendasi per titik (urgensi, paket, alasan, warna). |
| `test_dashboard.py` | Adapter `dashboard.py`: baris editor, ringkasan, format tampilan, dan ekspor/impor profil. |
| `test_app.py` | Alur end-to-end lewat Streamlit `AppTest`, termasuk fitur ekstensi. Rincian skenario dan batasannya ada di [skenario-uji-e2e.md](skenario-uji-e2e.md). |

---

## 5. Perintah Cepat Menjalankan Lokal

Windows (PowerShell), dari root repo:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r prototype/requirements.txt pytest
.\.venv\Scripts\python.exe -m pytest -v -rs
.\.venv\Scripts\python.exe tools/audit_paper_vs_repo.py --paper <path naskah paper>
.\.venv\Scripts\python.exe -m streamlit run prototype/app.py
```

macOS / Linux:

```sh
# 1. Buat & isi environment (sekali saja)
python3 -m venv .venv
.venv/bin/python -m pip install -r prototype/requirements.txt pytest

# 2. Jalankan seluruh tes otomatis (0 skipped, 0 failed)
.venv/bin/python -m pytest -v -rs

# 3. Audit kecocokan CSV terhadap naskah Paper UTS (154 checks)
.venv/bin/python tools/audit_paper_vs_repo.py

# 4. Jalankan dashboard Streamlit di http://localhost:8501
.venv/bin/python -m streamlit run prototype/app.py
```
