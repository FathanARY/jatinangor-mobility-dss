# Skenario Uji E2E Ekstensi — Role 5

Skenario untuk kartu Notion **Hari 13 · [Ekstensi] Tes E2E AppTest, pembaruan dokumentasi & uji browser/laptop kedua**. Semua skenario di bawah sudah menjadi fungsi `alur_*` di [tests/test_app.py](../tests/test_app.py) dan berjalan lewat `test_alur_dasbor` (satu subproses AppTest per alur, pola yang sama dengan alur lama).

Acuan kode: `main` @ `3222b94` (setelah PR #20 dan #21, `perbarui_sel_perbandingan` Role 2, dan `buat_rekomendasi_per_simpul` Role 3).

```sh
.\.venv\Scripts\python.exe -m pytest tests/test_app.py -v -rs
```

## Key widget & state yang dipakai

| Elemen | Key / akses AppTest |
| --- | --- |
| Editor matriks kinerja | `performance_editor_{editor_version}` lewat `_ubah_sel` |
| Selector skenario | selectbox `scenario_id` |
| Form kriteria tambahan C8 | `new_criterion_name`, `new_criterion_unit`, `new_criterion_direction`, `new_criterion_rule_kind`, `new_criterion_val_C8_{i}`, `new_criterion_pair_C8_{Ck}` |
| Pasangan pairwise C1–C7 | selectbox `base_pairwise_pair` (nilai tuple indeks, mis. `(0, 3)` = C1 terhadap C4) |
| Rasio pairwise | number_input `base_pairwise_value_{pairwise_editor_version}_{baris}_{kolom}` |
| Pulihkan pairwise | tombol `reset_pairwise_button` |
| Mode peta | radio `map_view_mode` (`Koridor` / `Per Titik`) |
| Kondisi titik | `session_state["node_conditions"]` (lihat *Batasan*) |
| Profil | tombol `save_local_profile_button`, `load_local_profile_button`, `download_profile_button`, uploader `profile_uploader_{profile_upload_version}` |
| Reset | tombol `reset_button` |

## Alur yang diuji

### `alur_ekstensi_lengkap`

| # | Aksi | Yang dicek |
| --- | --- | --- |
| 1 | Buka app | Kondisi paper: S0, CR `0.0059`, A5 `0.8665`, 35 nilai = `muat_kinerja()`, kondisi titik = `reset_kondisi_simpul()`. |
| 2 | Pairwise C1 terhadap C4 = `0` | Muncul error "positif"; `base_pairwise` tetap `None`. |
| 3 | Pairwise C1 terhadap C4 = `2` | Sel `[0,3] = 2`, resiprokal `[3,0] = 0.5`. Metrik CR sama dengan `ahp.hitung_ahp` atas matriks baru dan berbeda dari `0.0059`. Total bobot `1.0000`. |
| 4 | Tambah C8 (benefit, 1–5) | Editor `(5, 10)`, metrik `CR AHP (8 kriteria)`, edit pairwise langkah 3 tetap berlaku. |
| 5 | Pilih S1 | Skenario `S1 · Biaya`, total bobot `1.0000`. |
| 6 | Mode **Per Titik** | Tabel prioritas berisi N1–N12. Catat baris N5. |
| 7 | Kelima skor kondisi N5 = `1` | Nomor prioritas N5 naik (urgensi turun) dan skor urgensi N5 lebih kecil. Dicek relatif, tanpa angka tetap. |
| 8 | **Simpan Profil Lokal** (ke folder sementara) | JSON lolos `validasi_data_profil`, `scenario_id = S1`, matriks 5×8, satu kriteria tambahan, `base_pairwise[0][3] = 2`, N5 semuanya `1`. |
| 9 | **Reset** | Kembali ke kondisi paper (langkah 1), termasuk `base_pairwise = None` dan kondisi titik bawaan CSV. |
| 10 | **Unggah .json** dari langkah 8 | Pesan "berhasil diimpor"; S1, C8, pairwise, dan N5 pulih. Tabel prioritas per titik dan pesan peringkat TOPSIS/SAW sama persis dengan sebelum reset. |
| 11 | **Reset** lagi | Kondisi paper. Hash SHA-256 semua `data/*.csv` sama dengan sebelum tes. |

### Alur tambahan

| Alur | Yang dicek |
| --- | --- |
| `alur_impor_profil_rusak` | Unggah JSON rusak, JSON tanpa `matrix`, dan JSON dengan `scenario_id = "S9"`. Setiap kasus memunculkan "Profil .json tidak valid" dan state aplikasi tetap kondisi paper. |
| `alur_simpan_dan_muat_profil_lokal` | Tombol *Muat Profil Lokal* nonaktif sebelum ada berkas. Acceptance S1 + A5/C6 = `1` (TOPSIS `1.0000`) → simpan → reset → muat. Hasil `1.0000` kembali dan pesan sukses menyebut jalur berkas sementara. |
| `alur_pulihkan_pairwise_dan_peringatan_cr` | Pairwise C1 terhadap C4 = `9` membuat CR ≥ 0.10 (dihitung lewat `ahp.hitung_ahp`). Peringatan "CR aproksimasi" muncul, hasil tetap tampil. *Pulihkan pairwise* mengembalikan CR `0.0059` dan A5 `0.8665`. |

Profil lokal di semua alur ditulis ke `TemporaryDirectory` dengan mengganti `prototype.dashboard.JALUR_PROFIL_LOKAL_BAWAAN` di dalam subproses tes, jadi `local_profiles/` di repo tidak tersentuh.

## Batasan

1. **Editor kondisi 12 titik tidak bisa dibuka di AppTest.** Expander *Kondisi 12 Titik* memakai `on_change="rerun"` dan baru tampil terbuka saat ada error. Karena itu, tes mengubah `session_state["node_conditions"]`, yaitu nilai yang sama yang ditulis editor. Pemetaan baris editor ke dict diuji di `tests/test_dashboard.py`.
2. **Input kondisi titik tidak valid tidak diuji end-to-end.** Saat nilai tidak valid disuntik ke state, expander terbuka dan editor menimpanya dengan nilai dasar (`node_conditions_base`). Aturan validasinya (`validasi_kondisi_simpul`) sudah diuji di `tests/test_data.py`. Pesan error di UI (N5 di luar 1–5 → tabel dan peta per titik tersembunyi) perlu dicek manual di browser.
3. **Isi tombol *Unduh .json* tidak bisa dibaca di AppTest** (yang tersedia hanya URL media). Tes ekspor memakai *Simpan Profil Lokal*, yang membangun JSON lewat fungsi yang sama (`siapkan_ekspor_profil`).
4. Angka CR dan urgensi pada kombinasi edit di atas **tidak punya acuan paper**. Tes hanya memastikan UI cocok dengan mesin hitung dan arah perubahannya benar. Ini bukan bukti validitas model.

## Sisa untuk kartu Hari 13

- [x] Tes E2E AppTest di `tests/test_app.py`.
- [x] `pytest -v -rs` → 205 passed, 0 skipped, 0 failed (lokal, Windows, 2026-12-05).
- [ ] `tools/audit_paper_vs_repo.py` → 154/154 (butuh `--paper <path naskah paper>`).
- [x] Perbarui `data/README.md`, `docs/peta-kode-tim.md`, `docs/demo-script.md`, `docs/model-reference.md`, dan `README.md`.
- [ ] Uji manual di browser dan laptop kedua memakai [demo-script.md](demo-script.md) §3 (termasuk batasan 1–2 di atas), lalu isi tabel *Laporan uji*.
