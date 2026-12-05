# Catatan Temuan Teknis & Status Penyelesaian

Rekap temuan teknis yang ditemukan saat audit dan konsolidasi PR pasca-UTS.

---

## 1. Sudah Diselesaikan

1. **Integrasi live `dashboard.py` ↔ `ranking.py` (PR #10):** Kontrak `rank_scores()` (`{"A1": {"score": ..., "rank": ...}}`) sudah terhubung penuh tanpa error tipe data.
2. **Typo perintah di `docs/serah-terima-dataset-role1.md` (PR #11):** Baris `cd ../audit` sebelum `python tools/audit_paper_vs_repo.py` sudah dihapus.
3. **Regresi fixture Role 5 (PR #7 → PR #14):** `tests/test_fixture_regression.py` dan `docs/demo-script.md` sudah masuk `main` dengan perbaikan pemetaan `rank_scores()`, seluruh 37 tes lulus tanpa skip.
4. **Label bahasa sehari-hari di dashboard (PR #12 → PR #15):** Pilihan perbaikan `A0`–`A5` memakai bahasa sehari-hari di UI tanpa mengubah `data/alternatives.csv`.
5. **`OverflowError` di `prototype/data.py` (`validate_performance`):** Integer Python raksasa (`>= 10**309`) kini tertangkap aman dan mengembalikan pesan validasi alih-alih melempar exception.
6. **UTF-8 BOM di `prototype/ahp.py` (`load_pairwise_matrix`):** Membuka CSV memakai `encoding="utf-8-sig"` agar tahan file ekspor Excel ber-BOM.
7. **Dependensi `pandas` pada `tests/test_ranking_integration.py`:** Diganti memakai `prototype.data.load_performance()` dan `load_benefit_mask()` secara langsung.
8. **Dokumentasi dataset & peta kode:** Ditambahkan `data/README.md` (termasuk data spasial `corridor_nodes.csv` & `corridor_transfers.csv`), `docs/peta-kode-tim.md`, serta pembaruan status di `README.md` dan `AGENTS.md`.

---

## 2. Catatan Minor yang Tersisa (Opsional)

1. **Pemisah desimal pada teks CR:** `prototype/scenarios.py::format_cr()` memakai koma (`"CR 0,0059 (aproksimasi)"`), sementara `prototype/app.py` menampilkan titik (`"0.0059 (aproksimasi)"`). Boleh diseragamkan bila diinginkan tim UI.
2. **Checklist & uji laptop kedua (Role 5):** Lengkapi tabel verifikasi laptop kedua di `docs/demo-script.md` dan checklist persetujuan di `docs/serah-terima-dataset-role1.md` sebelum presentasi akhir.
3. **Panel *Edit Pairwise AHP C1–C7* tertutup sendiri (Role 4, ditemukan uji manual Role 5, 2026-12-05):** Saat rasio pairwise membuat peringatan CR ≥ 0.10 muncul (mis. C1/C4 = `9`) atau hilang lagi (kembali ke `2`), expander tertutup setelah rerun, sehingga pengguna harus membukanya lagi. Perubahan yang tidak memengaruhi peringatan (`2` → `3`) membiarkan panel tetap terbuka. Dugaan penyebab: `st.warning` konsistensi di `_tampilkan_skenario()` disisipkan di atas expander sehingga Streamlit memasang ulang elemen tersebut. Hasil hitung tetap benar; ini murni kenyamanan UI. Langkah reproduksi: buka panel → pilih *C1 terhadap C4* → isi `9` → panel tertutup.
4. **Salinan arsip lama di luar repo (`pasca-uts/`):** Direktori `pasca-uts/audit/` dan berkas `pasca-uts/serah-terima-dataset-role1.md` di luar folder repo merupakan salinan pra-PR #11 dan boleh diarsipkan secara lokal kapan saja bila tidak lagi dipakai.
