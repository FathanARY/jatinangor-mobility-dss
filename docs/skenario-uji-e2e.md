# Skenario Uji E2E Ekstensi — Role 5 (draf)

Draf skenario untuk kartu Notion **Hari 13 · [Ekstensi] Tes E2E AppTest, pembaruan dokumentasi & uji browser/laptop kedua**. Skenario ini nanti diterjemahkan menjadi fungsi `alur_*` baru di `tests/test_app.py`, mengikuti pola yang sudah ada (`_buka_dasbor`, `_ubah_sel`, `_jalankan_terisolasi`).

> **Status: draf, belum bisa dijalankan.** Fitur ekstensi Role 1–4 belum ada di `main` (acuan: `main` @ `a7cd69c`). Nama fungsi dan key widget di bawah diambil dari branch yang sudah di-push dan bisa berubah sebelum merge. Setiap baris diberi kolom **Sumber** supaya mudah dicek ulang.

## Dependensi

| Fitur | Pemilik | Branch acuan | Status |
| --- | --- | --- | --- |
| Kondisi 12 titik + profil JSON (`prototype/profiles.py`, `data/corridor_node_conditions.csv`) | Role 1 | `feat/role1-kondisi-titik-profil-json` | Ada di branch, belum merge |
| `ahp.perbarui_sel_perbandingan(matriks, baris, kolom, nilai)` | Role 2 | — | Belum ada |
| Rekomendasi per titik `buat_rekomendasi_per_simpul(...)` | Role 3 | — | Belum ada |
| Panel profil, editor pairwise, editor 12 titik, mode peta | Role 4 | `feat/role4-dashboard-ekstensi` | Kerangka UI, widget masih `disabled=True` |

Urutan merge sesuai tracker: Role 1 → 2 → 3 → 4 → 5. Tes E2E di bawah baru bisa lulus setelah PR Role 4 masuk.

## Key widget & state yang dipakai

| Elemen | Key / akses AppTest | Sumber |
| --- | --- | --- |
| Editor matriks kinerja | `performance_editor_{editor_version}` lewat `_ubah_sel` | `main` |
| Selector skenario | `dasbor.selectbox[0]` | `main` |
| Form kriteria tambahan C8 | `new_criterion_name`, `new_criterion_unit`, `new_criterion_direction`, `new_criterion_rule_kind`, `new_criterion_val_C8_{i}`, `new_criterion_pair_C8_{Ck}` | `main` (`alur_kriteria_tambahan_dan_peta`) |
| Tombol reset | `reset_button` | `main` |
| Pasangan pairwise C1–C7 | selectbox `base_pairwise_pair` | branch Role 4 |
| Rasio pairwise | number_input `base_pairwise_value_{editor_version}_{baris}_{kolom}` | branch Role 4 |
| Matriks pairwise hasil edit | `session_state["base_pairwise"]` | branch Role 4 |
| Kondisi titik | `session_state["node_conditions"]`; editor di expander *Kondisi 12 Titik (N1–N12)* (belum ber-key) | branch Role 4 |
| Mode peta | radio `map_view_mode` (`Koridor` / `Per Titik`) | branch Role 4 |
| Profil | tombol *Simpan Profil Lokal*, download *Unduh .json*, uploader *Unggah .json* (belum ber-key) | branch Role 4 |

`st.file_uploader` bisa diuji di AppTest Streamlit 1.67 lewat `FileUploader.upload(...)`, jadi import JSON tidak perlu jalan pintas.

## Skenario utama — `alur_ekstensi_lengkap`

Mulai dari aplikasi bersih. Setiap langkah: `assert not dasbor.exception`.

| # | Aksi | Hasil yang diharapkan |
| --- | --- | --- |
| 1 | Buka app | Kondisi awal sama dengan `alur_integrasi_lengkap`: S0, CR `0.0059 (aproksimasi)`, A5 TOPSIS `0.8665`. Simpan salinan bobot S0 untuk pembanding. |
| 2 | Pilih pasangan **C1 terhadap C4**, ubah rasio ke nilai valid lain | `session_state["base_pairwise"]` tidak `None`. Sel `[0,3]` = nilai baru dan `[3,0]` = `1 / nilai` (resiprokal). Bobot C1–C7 dan CR berubah dari nilai S0. Total bobot aktif tetap `1.0000`. |
| 3 | Isi rasio tidak valid (`0`) | Muncul `st.error` dari `ValueError`. `base_pairwise` tidak berubah dari langkah 2. |
| 4 | Tambah **C8** (benefit, skor 1–5) memakai pola form `alur_kriteria_tambahan_dan_peta` | Editor jadi `(5, 10)`, metrik `CR AHP (8 kriteria)` muncul, total bobot `1.0000`. Edit pairwise dari langkah 2 **tetap berlaku** (sel `[0,3]` tidak kembali ke nilai paper). |
| 5 | Pilih S1 | Bobot S1 dihitung dari bobot hasil langkah 2–4, total `1.0000`, tanpa exception. Tidak ada angka acuan paper untuk kombinasi ini, jadi **jangan assert skor tetap**. Cukup cek konsistensi (total bobot, peringkat 1–5 lengkap). |
| 6 | Pindah mode peta ke **Per Titik**, catat urutan urgensi `#1–#12` dan paket untuk **N5** | Tabel prioritas berisi 12 baris N1–N12, peringkat unik 1–12 (atau seri sesuai aturan competition ranking). |
| 7 | Edit kondisi **N5**: kelima skor jadi `1` | Peringkat urgensi N5 **turun** dibanding langkah 6, dan/atau paket rekomendasinya berubah. Ini definisi "peta bergeser". Assert relatif (sebelum vs sesudah), bukan angka tetap. |
| 8 | Isi skor N5 di luar 1–5 (mis. `7`) | Error menyebut **N5** dan nama kolomnya. Tabel prioritas dan peta per titik tersembunyi. Kembalikan ke `1` setelahnya. |
| 9 | Ambil isi profil dari *Unduh .json* | JSON valid menurut `validasi_data_profil`, `VERSI_SKEMA_PROFIL = 1`, dan memuat `scenario_id = "S1"`, `matrix` 5×8, `custom_criteria` (C8), `base_pairwise`, `node_conditions` (N5 = 1). |
| 10 | Klik `reset_button` | Kembali ke paper: editor `(5, 9)`, tanpa C8, `base_pairwise is None`, S0, CR `0.0059`, A5 `0.8665`, 35 nilai sama dengan `muat_kinerja()`. Kondisi titik kembali ke `data/corridor_node_conditions.csv` (lihat pertanyaan terbuka 2). |
| 11 | Unggah JSON dari langkah 9 lewat *Unggah .json* | Semua state langkah 5–7 pulih: S1, C8, sel pairwise `[0,3]`, N5 = 1, urutan prioritas sama dengan langkah 7. Skor TOPSIS sama persis dengan sebelum reset (bandingkan presisi penuh, bukan string 4 desimal). |
| 12 | Klik `reset_button` lagi | Sama dengan langkah 10. `data/*.csv` tidak berubah (bandingkan hash file sebelum dan sesudah tes). |

## Skenario tambahan

| Nama | Inti uji |
| --- | --- |
| `alur_impor_json_rusak` | Unggah file bukan JSON, JSON tanpa `matrix`, dan JSON dengan `scenario_id = "S9"`. Setiap kasus: error jelas, state aplikasi **tidak** berubah, tanpa exception. |
| `alur_simpan_profil_lokal` | *Simpan Profil Lokal* menulis ke folder yang di-ignore (`local_profiles/`), bukan ke `data/`. Jalankan di folder sementara (`tmp_path`) supaya tes tidak meninggalkan file. |
| `alur_reset_pairwise_saja` | Edit pairwise → reset → bobot kembali tepat `0.1837, 0.1045, 0.1837, 0.3031, 0.1045, 0.0602, 0.0602` dan CR `0.00586460`. |
| `alur_cr_tidak_konsisten` | Rasio pairwise ekstrem (mis. C1:C4 = 9 sementara pasangan lain dibiarkan) → muncul peringatan CR ≥ 0.10, tetapi hasil tetap tampil. Pastikan kalimatnya menyebut CR sebagai aproksimasi. |

## Gerbang akhir (Syarat selesai kartu Hari 13)

1. `.\.venv\Scripts\python.exe -m pytest -v -rs` → 0 failed, 0 skipped.
2. `.\.venv\Scripts\python.exe tools/audit_paper_vs_repo.py` → `154/154`, *SEMUA COCOK dengan paper*.
3. Uji manual di browser dan laptop kedua dicatat di tabel *Laporan uji* pada [demo-script.md](demo-script.md).
4. Tes baru mengikuti `AGENTS.md` §8: nama Indonesia, tanpa komentar dan docstring.

## Pertanyaan terbuka

1. **Nama file dan fungsi beda antara tracker dan branch Role 1.** Tracker menyebut `prototype/profile_io.py`, `data/node_conditions.csv`, `serialisasi_profil()`, dan `deserialisasi_profil()`. Branch Role 1 memakai `prototype/profiles.py`, `data/corridor_node_conditions.csv`, `serialisasi_profil_json()`, dan `urai_profil_json()`. Tes E2E akan mengikuti apa yang akhirnya masuk ke `main`.
2. **Nilai awal kondisi titik.** Di branch Role 4, `_nilai_awal_sesi` mengisi `node_conditions` dengan `{}`, bukan nilai dari CSV. Perlu dipastikan apakah *Reset* harus mengembalikan nilai CSV, atau `{}` memang berarti "pakai bawaan".
3. **Key widget profil dan editor titik.** Tombol simpan, tombol unduh, uploader, dan editor kondisi titik belum punya `key`. Minta Role 4 menambahkan key tetap (mis. `profile_save_button`, `profile_download_button`, `profile_upload`, `node_conditions_editor_{editor_version}`) supaya tes tidak bergantung pada indeks elemen.
4. **Mengambil isi unduhan di AppTest.** Belum dicek apakah byte `st.download_button` bisa dibaca langsung dari AppTest. Kalau tidak bisa, langkah 9 membangun JSON dari state sesi lewat `buat_data_profil` + `serialisasi_profil_json`, yaitu fungsi yang sama dengan yang dipakai aplikasi.
