# Rencana Kerja — 5 Peran, Sampai Milestone Hari ke-6

Dokumen ini menjelaskan **siapa mengerjakan apa, dan di titik mana pekerjaan satu orang benar-benar harus menunggu orang lain.** Tujuannya supaya tiap orang bisa mengambil lane-nya dan **mengerjakannya langsung sampai selesai** tanpa bolak-balik nanya "sudah jadi belum?".

Baca dulu: [model-reference.md](model-reference.md) untuk rumus dan aturan validasi, [AGENTS.md](../AGENTS.md) untuk aturan main repo.

Contoh kode dan status di bawah merekam rencana awal. Nama fungsi terkini tersedia di bagian *Team handoffs* pada [acuan model](model-reference.md#team-handoffs).

---

## 1. Jawaban singkat: memang sedikit yang saling menunggu

Dari 38 pekerjaan di bawah, **hanya 6 titik yang beneran harus menunggu**. Sisanya bisa jalan bersamaan dari menit pertama, karena yang dibutuhkan orang lain cuma **nama fungsi dan bentuk datanya** — bukan kode jadinya.

Buktinya, lihat apa yang **sudah ada di `main` sekarang**:

| Modul | Untuk mulai butuh | Status |
| --- | --- | --- |
| `prototype/data.py` | tidak ada | 🟢 bebas |
| `prototype/scenarios.py` | `ahp.calculate_ahp()` | 🟢 sudah ada |
| `prototype/ranking.py` | `ahp.calculate_ahp().weights` | 🟢 sudah ada |
| `prototype/app.py` | nama fungsi 3 modul (kontrak) | 🟡 perlu 30 menit rapat |
| `tests/` | `tests/fixtures/expected_rankings.csv` | 🟢 sudah ada |

Artinya: **3 dari 5 orang nol dependensi hari ini.** Yang menunggu cuma bagian integrasi, dan itu pun bisa dihilangkan dengan cara menulis `app.py` pakai data stub lebih dulu.

---

## 2. Kontrak yang wajib dibekukan dulu (30 menit, sekali saja)

Ini satu-satunya "tunggu-tungguan" yang benar-benar wajib. Tanpa ini, integrasi bakal bongkar ulang. Tulis di [model-reference.md](model-reference.md) bagian *Team handoffs*, lalu semua setuju.

### a. Bentuk data

```python
# prototype/data.py — Orang 1
ALTERNATIVES: tuple[str, ...]              # ("A1".."A5"), dibaca dari CSV, JANGAN hardcode
CRITERIA: tuple[str, ...]                  # ("C1".."C7")
BENEFIT_MASK: np.ndarray                   # bool (7,), diturunkan dari criteria.csv
load_performance(path=...) -> np.ndarray   # (5, 7) float, urutan ikut CSV
load_criteria(path=...) -> list[dict]      # nama, satuan, arah
load_alternatives(path=...) -> list[dict]  # kode, nama, deskripsi
validate_performance(matrix) -> list[str]  # [] = valid; pesan Bahasa Indonesia sebut sel
reset_performance() -> np.ndarray          # salinan bersih Tabel IV

# prototype/scenarios.py — Orang 2
SCENARIO_IDS: tuple[str, ...]                                    # ("S0","S1","S2","S3")
SCENARIO_LABELS: dict[str, str]                                  # "S1" -> "S1 · Biaya"
active_weights(scenario_id: str, baseline: np.ndarray) -> np.ndarray   # (7,), jumlah == 1.0

# prototype/ranking.py — Orang 3
topsis_scores(matrix, weights, benefit_mask) -> np.ndarray   # (5,)
saw_scores(matrix, weights, benefit_mask) -> np.ndarray      # (5,)
rank_scores(scores) -> np.ndarray                            # int, competition, toleransi 1e-12
evaluate(matrix, weights, benefit_mask) -> dict              # {"TOPSIS": {"scores","ranks"}, "SAW": {...}}
```

### b. Tiga hal yang wajib sama di semua kepala

1. **Urutan** A1–A5 dan C1–C7 ikut urutan CSV. Tidak ada yang reorder manual.
2. **Bobot** = `np.ndarray` shape `(7,)`, float presisi penuh, **tanpa pembulatan**, jumlahnya `1.0` di keempat skenario.
3. **Skor** = float presisi penuh. Pembulatan 4 desimal **hanya** boleh terjadi di `app.py`.

### c. Dua masalah yang sudah ada di repo dan harus diputuskan sekarang

| Masalah | Lokasi | Keputusan |
| --- | --- | --- |
| Fixture pakai ID `S0`, tapi app pakai label `"S0 · Dasar"` | `prototype/app.py:8-13` | Fungsi menerima ID `"S0"`. Label tampilan dipisah ke `SCENARIO_LABELS`. |
| `app.py` membaca CSV sendiri, tidak lewat loader | `prototype/app.py:20-26` | Setelah `data.py` ada, blok `csv.DictReader` **dihapus**, diganti `data.load_performance()`. |

`app.py` adalah **satu-satunya file yang berpotensi bentrok**, dan itu eksklusif milik Orang 4.

---

## 3. Todolist per orang

Legenda status:
🟢 **bebas** — bisa dikerjakan sekarang, tanpa menunggu siapa pun
🟡 **butuh kontrak** — butuh kesepakatan bagian 2 saja (30 menit), bukan kode orang lain
🔴 **butuh modul lain** — ada kolom "kalau menunggu, kerjakan ini" sebagai pekerjaan pengganti

### Orang 1 — Data & validasi

**Branch:** `feat/data-loader-validasi`
**File:** `prototype/data.py`, `tests/test_data.py`

| ID | Tugas | Status | Kalau menunggu, kerjakan ini |
| --- | --- | --- | --- |
| O1-1 | `load_performance()` → `(5,7)` float, A1 baris pertama | 🟢 | — |
| O1-2 | `BENEFIT_MASK` diturunkan dari kolom `direction` di `criteria.csv` | 🟢 | — |
| O1-3 | `load_alternatives()` untuk label & deskripsi di UI | 🟢 | — |
| O1-4 | `validate_performance()` → `list[str]`, kosong berarti valid | 🟢 | — |
| O1-5 | Pesan error menyebut sel: `"A2, C4 harus di antara 1 dan 5."` | 🟢 | — |
| O1-6 | Kasus tepi: pecahan `2.5`, batas `1`/`5`, NaN/inf/teks, kolom benefit nol semua | 🟢 | — |
| O1-7 | `reset_performance()` → salinan bersih Tabel IV | 🟢 | — |
| O1-8 | `tests/test_data.py`, minimal 1 tes negatif + 1 tes batas | 🟢 | — |

**Menunggu orang lain: tidak ada.** Bisa selesai mandiri.
**Ditunggu oleh:** O4-2 (wiring editor), O5-3 (regresi).

> **Jangan** membuat loader AHP baru. `ahp.load_pairwise_matrix()` sudah ada. Duplikasi logika dilarang (AGENTS.md §6).

### Orang 2 — AHP & skenario

**Branch:** `feat/skenario-bobot`
**File:** `prototype/scenarios.py`, `tests/test_scenarios.py`
**Lane paling ringan** — AHP-nya sudah selesai, sisanya sekitar 40 baris.

| ID | Tugas | Status | Kalau menunggu |
| --- | --- | --- | --- |
| O2-1 | `SCENARIO_IDS` + `SCENARIO_LABELS` terpisah dari ID | 🟡 | — |
| O2-2 | `active_weights()` — set bobot tetap, skala sisanya proporsional | 🟡 | — |
| O2-3 | Tes 4 preset: `sum(w)==1.0`, bobot tetap tepat, proporsi sisa benar | 🟢 | — |
| O2-4 | Idempotensi `S0→S1→S2→S3→S0` kembali persis | 🟢 | — |
| O2-5 | Cek bobot S0 = `0.1837, 0.1045, 0.1837, 0.3031, 0.1045, 0.0602, 0.0602` | 🟢 | — |
| O2-6 | Teks UI: `"CR 0,0059 (aproksimasi)"` + kriteria mana yang berubah | 🟡 | — |
| O2-7 | `tests/test_scenarios.py` | 🟢 | — |

**Menunggu orang lain: tidak ada.**
**Ditunggu oleh:** O3-6, O4-3.
**Karena cepat selesai:** setelah O2-7 hijau, ambil alih **review PR Orang 1 dan Orang 3**. Jangan diam menunggu.

### Orang 3 — TOPSIS, SAW, peringkat

**Branch:** `feat/ranking-topsis-saw`
**File:** `prototype/ranking.py`, `tests/test_ranking.py`

| ID | Tugas | Status | Kalau menunggu |
| --- | --- | --- | --- |
| O3-1 | `topsis_scores()` — normalisasi vektor, ideal +/− ikut arah kriteria | 🟢 | — |
| O3-2 | `saw_scores()` — benefit `v/max`, cost `min/v` | 🟢 | — |
| O3-3 | `rank_scores()` — urut presisi penuh, seri ≤ `1e-12` → 1, 1, 3 | 🟢 | — |
| O3-4 | Kasus `dp+dn == 0` → skor netral `0.5`; matriks identik tidak boleh error | 🟢 | — |
| O3-5 | **Verifikasi S0 + SAW terhadap fixture** (bobot dari `ahp.calculate_ahp()`) | 🟢 | — |
| O3-6 | Verifikasi S1–S3 (20 skor TOPSIS) | 🔴 **tunggu O2-2** | Uji dulu pakai bobot manual yang jumlahnya 1. |
| O3-7 | `evaluate()` gabungan untuk TOPSIS + SAW | 🟢 | — |
| O3-8 | Tes arah cost/benefit pakai matriks kecil buatan sendiri | 🟢 | — |

**Menunggu:** O2-2, dan **hanya** untuk O3-6. Delapan dari sembilan tugas bebas.
**Ditunggu oleh:** O4-4, O5-3.

> **Jangan menulis ulang rumus preset S1–S3 di dalam tes ranking.** Kalau O2-2 belum jadi, pakai bobot manual asal jumlahnya 1. Menyalin rumus preset ke tes = duplikasi logika (AGENTS.md §6).

> **Bukan bug:** A1 dan A3 bertukar posisi antara TOPSIS dan SAW (TOPSIS S0: A3 peringkat 4, A1 peringkat 5; SAW S0: A1 peringkat 4, A3 peringkat 5). Siapkan penjelasannya untuk demo.

### Orang 4 — Dashboard & integrasi ⚠️ jalur kritis

**Branch:** `feat/dashboard-integrasi`
**File:** `prototype/app.py`, `prototype/requirements.txt`

| ID | Tugas | Status | Kalau menunggu |
| --- | --- | --- | --- |
| O4-0 | `.venv` + install `requirements.txt` + tulis caranya di `README.md` | 🟢 **prioritas 0** | — |
| O4-1 | UI skeleton: editor 35 sel, tabel bobot, tabel peringkat, grafik — **pakai stub** | 🟡 | — |
| O4-2 | Sambung `data.py`, hapus pembacaan CSV manual di `app.py:20-26` | 🔴 **tunggu O1** | Stub: matriks Tabel IV hardcoded |
| O4-3 | Sambung `scenarios.py`, pindahkan `SCENARIOS` dari `app.py:8-13` | 🔴 **tunggu O2** | Stub: bobot S0 dari `ahp.py` yang sudah ada |
| O4-4 | Sambung `ranking.py`, hapus semua stub | 🔴 **tunggu O3** | Stub: angka fixture sebagai dummy |
| O4-5 | Tombol reset → matriks paper + skenario S0 | 🟢 | — |
| O4-6 | Sembunyikan hasil saat input tidak valid | 🟢 | — |
| O4-7 | Grafik S0 vs skenario aktif memakai **matriks yang sedang tampil** | 🟢 | — |

**Menunggu:** O1, O2, O3 — **tapi hanya untuk menyambungkan, bukan untuk menulis UI.**
**Ditunggu oleh:** O5-6.

> Ini orang yang paling berisiko bikin tim menunggu. Karena itu **O4-0 dan O4-1 wajib jalan di menit pertama** dengan data stub. Kalau Orang 4 baru mulai setelah modul lain jadi, di situlah tim benar-benar menganggur.

> Kalau `app.py` butuh `pandas`, pin versinya di `requirements.txt`. Kalau tidak perlu, jangan tambah dependensi.

### Orang 5 — QA & demo

**Branch:** `feat/qa-fixture-tests`
**File:** `tests/test_fixture_regression.py`, `README.md`

| ID | Tugas | Status | Kalau menunggu |
| --- | --- | --- | --- |
| O5-1 | Harness regresi parametrik: baca fixture, loop `method × scenario × alternative` | 🟢 **tulis sekarang, biarkan merah** | — |
| O5-2 | Daftar kasus uji: C6 A5 `5→1` (valid), sel kosong, C4 `7`, C3 `-5` (tidak valid) | 🟢 | — |
| O5-3 | Jalankan regresi setelah modul masuk | 🔴 **tunggu O1+O2+O3** | — |
| O5-4 | Cocokkan angka dashboard terhadap paper secara manual | 🟢 | — |
| O5-5 | `README.md`: `.venv`, `pytest -v`, cara demo | 🟢 | — |
| O5-6 | Uji alur di browser: S0 → S1 → edit → reset | 🔴 **tunggu O4** | O5-2 disiapkan sebagai skrip langkah |
| O5-7 | Naskah demo + urutan 4 menit | 🟢 | — |

**Menunggu:** semuanya, tapi semua ada pekerjaan penggantinya.

> **Aturan keras:** jangan pernah melonggarkan toleransi untuk menutupi selisih. Kalau meleset, itu bug mesin, bukan bug tes.

---

## 4. Peta ketergantungan lengkap

```
O1 (data)      ───────────────┐
O2 (skenario)  ────┬──────────┼──→ O4 (app) ──→ O5-6 (uji browser)
O3 (ranking)   ────┘          │        │
   ↑                          │        └──→ O5-3 (regresi hijau)
   └── O3-6 menunggu O2-2 ────┘
```

| Yang menunggu | Menunggu | Dibutuhkan untuk |
| --- | --- | --- |
| O3-6 | O2-2 | verifikasi skor S1–S3 |
| O4-2 | O1-1, O1-4 | menyambung editor |
| O4-3 | O2-2 | menyambung pemilih skenario |
| O4-4 | O3-7 | menyambung tabel hasil |
| O5-3 | O1, O2, O3 | regresi benar-benar hijau |
| O5-6 | O4 | uji lewat browser |

**6 titik tunggu. Semuanya punya pekerjaan pengganti. Artinya: tidak ada yang perlu menganggur**, asalkan pekerjaan penggantinya dikerjakan, bukan didiamkan.

---

## 5. Urutan eksekusi yang disarankan

| Waktu | Siapa | Kerjaan |
| --- | --- | --- |
| Menit 0–30 | **Semua** | Bekukan kontrak bagian 2. Putuskan ID vs label skenario. Sepakati bentuk `(5,7)` dan `(7,)`. |
| Menit 30 ke atas | Orang 1 | O1-1 → O1-8 |
| | Orang 2 | O2-1 → O2-7 (selesai paling cepat) |
| | Orang 3 | O3-1 → O3-5, O3-7, O3-8 |
| | Orang 4 | O4-0 → O4-1 pakai stub |
| | Orang 5 | O5-1 (biarkan merah) → O5-2 → O5-5 → O5-7 |
| Setelah PR masuk | Orang 4 | O4-2 → O4-3 → O4-4, hapus stub |
| | Orang 3 | O3-6 begitu O2-2 tersedia |
| | Orang 2 | **Review PR Orang 1 dan Orang 3** |
| Terakhir | Orang 5 | O5-3 → O5-6 → O5-4 |

**Branch:** satu branch per peran, satu PR per peran. Sebutkan file kontrak yang disentuh di deskripsi PR.

```
feat/data-loader-validasi    → Orang 1
feat/skenario-bobot          → Orang 2
feat/ranking-topsis-saw      → Orang 3
feat/dashboard-integrasi     → Orang 4
feat/qa-fixture-tests        → Orang 5
```

---

## 6. Definisi "milestone hari ke-6 tercapai"

Jangan menyatakan selesai sebelum **semua** poin ini terbukti:

- [ ] `python -m pytest -v` hijau seluruhnya
- [ ] 25 baris `tests/fixtures/expected_rankings.csv` cocok pada 4 desimal, peringkat identik
- [ ] Baseline S0: **A5 peringkat 1, skor `0.8665`**
- [ ] S1: **A2 peringkat 1, skor `0.6138`**
- [ ] S1 dengan A5/C6 diubah `5 → 1`: **A5 peringkat 1, skor `1.0000`**
- [ ] Bobot S0 = `0.1837, 0.1045, 0.1837, 0.3031, 0.1045, 0.0602, 0.0602`, CR `0.00586460`
- [ ] Jumlah bobot `1.0` di S0, S1, S2, S3
- [ ] Berganti skenario bolak-balik mengembalikan bobot dan peringkat yang sama persis
- [ ] Dashboard menyembunyikan hasil saat input tidak valid
- [ ] Semua sel yang ditampilkan dibulatkan 4 desimal, perhitungan tetap presisi penuh

---

## 7. Yang belum termasuk kalau berhenti di hari ke-6

Biar tidak dikira sudah beres:

| Bagian | Jadwal asli | Catatan |
| --- | --- | --- |
| Tombol reset | hari 8 | Sebenarnya hanya sekitar 10 baris — tarik maju kalau sempat |
| Validasi lewat editor (pesan error di UI) | hari 7 | Fungsinya sudah ada di hari 3, tinggal disambung (3 baris `st.error`) |
| Uji di laptop kedua | hari 9 | Belum dilakukan |
| Naskah demo final | hari 10 | O5-7 baru draf |

Kalau S3 selesai lebih cepat, tarik dua baris pertama maju, lalu catat di deskripsi PR bahwa cakupan hari 7–8 ikut terbawa.
