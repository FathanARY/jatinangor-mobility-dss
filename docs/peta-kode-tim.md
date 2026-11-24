# Peta Kode untuk Tim — Jatinangor Mobility DSS

Panduan singkat 1 halaman agar seluruh anggota tim mudah membaca alur kode di `prototype/` tanpa tenggelam di detail boilerplate.

---

## 1. Alur Data End-to-End

```mermaid
flowchart LR
    CSV["data/*.csv"] --> Data["data.py<br/>Muat & validasi matriks"]
    CSV --> AHP["ahp.py<br/>Hitung bobot dasar S0 & CR"]
    AHP --> Scen["scenarios.py<br/>Hitung bobot aktif S0–S3"]
    Data --> Rank["ranking.py<br/>Hitung skor TOPSIS & SAW + peringkat"]
    Scen --> Rank
    Data --> Dash["dashboard.py<br/>Gabungkan data, bobot, & tabel UI"]
    AHP --> Dash
    Scen --> Dash
    Rank --> Dash
    Dash --> App["app.py<br/>Tampilan Streamlit"]
```

Aturan utama: **hanya `app.py` yang boleh mengimpor `streamlit`**. Lima file lain di `prototype/` adalah Python + NumPy murni supaya gampang dites.

---

## 2. Fungsi Kunci Tiap File (`prototype/`)

| File | Peran | Fungsi Utama | Input → Output Singkat |
|---|---|---|---|
| `data.py` | Role 1 | `load_alternatives()`, `load_criteria()`, `load_benefit_mask()`, `load_performance()`, `validate_performance()`, `reset_performance()` | File CSV di `data/` → list dict, mask boolean `(7,)`, matriks `(5, 7)`, dan daftar error validasi (kosong = valid). |
| `ahp.py` | Role 2 | `load_pairwise_matrix()`, `calculate_ahp()` | `data/ahp_pairwise.csv` (7×7) → `AHPResult` berisi `(weights, cr)` (plus `.lambda_max`, `.ci`). |
| `scenarios.py` | Role 2 | `active_weights(scenario_id, baseline)`, `scenario_note(scenario_id)` | ID skenario (`"S0"`–`"S3"`) + bobot S0 → array bobot `(7,)` baru yang jumlahnya tetap `1.0`. |
| `ranking.py` | Role 3 | `topsis_scores()`, `saw_scores()`, `rank_scores()` | `(matrix, weights, benefit_mask)` → array skor `(5,)`, lalu dict peringkat `{"A1": {"score": ..., "rank": ...}, ...}`. |
| `dashboard.py` | Role 4 | `build_editor_rows()`, `extract_matrix_from_rows()`, `build_dashboard_snapshot()`, `format_*()`, `build_comparison_chart_rows()` | Matriks editor + ID skenario → `DashboardSnapshot` lengkap siap tampil dan baris tabel/grafik 4 desimal. |
| `app.py` | Role 4 | `render_dashboard()` | Interaksi user di browser → halaman Streamlit (editor 5×7, reset, pilih skenario, tabel hasil, grafik). |

---

## 3. Bagian yang Kelihatan Rumit (Padahal Intinya Sederhana)

1. **`class AHPResult(tuple)` di `ahp.py`:**
   Kelihatannya panjang (~80 baris) karena pakai `__new__` dan banyak `@property`. Intinya cuma **tuple `(weights, cr)` yang juga bisa diakses pakai nama** seperti `result.weights`, `result.cr`, atau `result.lambda_max`.
2. **Validasi berlapis di `data.py` (`validate_performance`) dan `ranking.py`:**
   Banyak `try/except` dan cek `dtype.kind == "c"` bukan rumus DSS-nya, melainkan pagar agar kalau ada sel kosong, huruf, `NaN`, atau bilangan aneh dari editor, aplikasi **mengembalikan pesan error ramah per sel**, bukan crash.
3. **Pembulatan 4 desimal:**
   Semua hitungan di `ahp.py`, `scenarios.py`, `ranking.py`, dan `DashboardSnapshot` memakai float penuh. Pembulatan 4 desimal **hanya** dilakukan di `dashboard.py` saat memformat teks tabel/grafik.

---

## 4. Perintah Cepat Menjalankan Lokal

Jalankan dari root repo (`jatinangor-mobility-dss/`):

```sh
# 1. Buat & isi environment (sekali saja)
python3 -m venv .venv
.venv/bin/python -m pip install -r prototype/requirements.txt pytest

# 2. Jalankan seluruh tes otomatis
.venv/bin/python -m pytest -v

# 3. Jalankan dashboard Streamlit di http://localhost:8501
.venv/bin/python -m streamlit run prototype/app.py
```
