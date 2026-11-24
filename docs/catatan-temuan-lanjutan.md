# Catatan Temuan Lanjutan (Backlog Perbaikan)

Dokumen ini menyimpan seluruh temuan teknis dan kebersihan repo yang sengaja **ditunda** saat menyederhanakan `dashboard.py` & `app.py`, agar bisa dibereskan bertahap pada iterasi berikutnya tanpa mengganggu modul Role 1–3.

---

## 1. Perbaikan Teknis Kode & Tes

1. **`OverflowError` di `prototype/data.py:332` (`validate_performance`)**
   - **Gejala:** Input integer Python raksasa (`>= 10**309`, misalnya `10**400`) memicu `OverflowError` saat `np.array(matrix, dtype=float, copy=True)`, melanggar kontrak fungsi "selalu mengembalikan `list[str]`".
   - **Rencana perbaikan:** Tambahkan `OverflowError` pada blok `except (TypeError, ValueError):` menjadi `except (TypeError, ValueError, OverflowError):` dan tambah 1 unit test di `tests/test_data.py`.

2. **BOM UTF-8 pada loader AHP (`prototype/ahp.py:120`)**
   - **Gejala:** `load_pairwise_matrix()` membuka CSV dengan `encoding="utf-8"`, sedangkan `data.py` sudah memakai `encoding="utf-8-sig"` agar tahan file ekspor Excel ber-BOM.
   - **Rencana perbaikan:** Ubah ke `encoding="utf-8-sig"` setelah koordinasi dengan pemilik Role 2.

3. **Konsistensi format pemisah desimal CR (`scenarios.py` vs `app.py`)**
   - **Gejala:** `prototype/scenarios.py:56` menyediakan `format_cr()` dengan koma desimal (`"CR 0,0059 (aproksimasi)"`), sedangkan `prototype/app.py` menampilkan titik desimal (`"0.0059 (aproksimasi)"`).
   - **Rencana perbaikan:** Sepakati satu gaya tampilan di UI (titik atau koma) lalu rapikan pemanggilannya.

4. **Dependensi `pandas` pada tes integrasi (`tests/test_ranking_integration.py`)**
   - **Gejala:** `test_ranking_integration.py` mengimpor `pandas`, padahal `prototype/requirements.txt` hanya mem-pin `numpy` dan `streamlit` (`pandas` hanya tersedia sebagai dependensi transitif `streamlit`).
   - **Rencana perbaikan:** Pertimbangkan memakai modul standar `csv` di `test_ranking_integration.py` (seperti di `test_data.py`), atau catat eksplisit di panduan setup dev.

---

## 2. Kebersihan Dokumentasi & Repository

5. **Status implementasi di `AGENTS.md` §3 dan `README.md` belum mutakhir**
   - Masih menyebut `scenarios.py` dan `ranking.py` belum terimplementasi/terhubung, padahal sudah masuk `main`.

6. **Typo perintah & duplikasi file audit di luar repo**
   - Di `docs/serah-terima-dataset-role1.md:137` (pada branch `docs/role1-audit-handover` / PR #11), masih tertinggal `cd ../audit` sebelum `python tools/audit_paper_vs_repo.py`.
   - Folder `pasca-uts/audit/` dan file `pasca-uts/serah-terima-dataset-role1.md` di luar repo adalah salinan lama sebelum dipindah ke `tools/` dan `docs/`.

7. **Konsolidasi PR terbuka & QA Role 5**
   - Sinkronkan PR terbuka di GitHub (`#7` `feat/qa-fixture-tests`, `#11` `docs/role1-audit-handover`, `#12` `feat/dashboard-bahasa-paket`) setelah PR refactor ini masuk.
   - Lakukan uji coba di laptop kedua dan lengkapi checklist serah terima Role 5.
