from __future__ import annotations

import ast
import sys
import warnings
from pathlib import Path

import numpy as np
import pytest

from prototype.data import (
    ALTERNATIVE_IDS,
    CRITERIA_IDS,
    DEFAULT_PERFORMANCE_CSV,
    benefit_mask_from_criteria,
    load_alternatives,
    load_benefit_mask,
    load_criteria,
    load_performance,
    reset_performance,
    validate_performance,
)

PAPER_PERFORMANCE = np.array(
    [
        [68.5, 185.0, 52.0, 3.2, 65.0, 2.0, 4.0],
        [78.0, 210.0, 88.0, 1.8, 45.0, 3.0, 4.0],
        [52.4, 120.0, 48.0, 3.5, 50.0, 3.0, 3.0],
        [62.0, 160.0, 60.0, 2.4, 85.0, 4.0, 2.0],
        [44.8, 95.0, 92.0, 1.2, 90.0, 5.0, 5.0],
    ]
)


def test_constants_keep_paper_order() -> None:
    assert ALTERNATIVE_IDS == ("A1", "A2", "A3", "A4", "A5")
    assert CRITERIA_IDS == ("C1", "C2", "C3", "C4", "C5", "C6", "C7")


def test_load_performance_returns_paper_matrix() -> None:
    matrix = load_performance()

    assert isinstance(matrix, np.ndarray)
    assert matrix.shape == (5, 7)
    assert matrix.dtype == float
    assert np.array_equal(matrix, PAPER_PERFORMANCE)


def test_load_performance_rejects_out_of_order_rows(tmp_path: Path) -> None:
    shuffled = tmp_path / "performance.csv"
    shuffled.write_text(
        "alternative,C1,C2,C3,C4,C5,C6,C7\n"
        "A5,44.8,95.0,92.0,1.2,90.0,5.0,5.0\n"
        "A2,78.0,210.0,88.0,1.8,45.0,3.0,4.0\n"
        "A1,68.5,185.0,52.0,3.2,65.0,2.0,4.0\n"
        "A3,52.4,120.0,48.0,3.5,50.0,3.0,3.0\n"
        "A4,62.0,160.0,60.0,2.4,85.0,4.0,2.0\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="Urutan ID salah pada baris 2"):
        load_performance(shuffled)


def test_load_criteria_exposes_names_units_and_directions() -> None:
    criteria = load_criteria()

    assert [item["criterion"] for item in criteria] == list(CRITERIA_IDS)
    assert criteria[0]["name"] == "Rata-rata tundaan"
    assert criteria[0]["unit"] == "detik/kendaraan"
    assert criteria[2]["unit"] == "indeks 0–100"
    assert criteria[3]["direction"] == "cost"
    assert criteria[6]["direction"] == "benefit"


def test_criteria_names_are_transcribed_verbatim_from_the_paper() -> None:
    # AGENTS.md menyebut data/*.csv sebagai transkripsi Paper UTS, jadi teks
    # kriteria harus sama persis dengan Tabel III, bukan parafrase. C5 sempat
    # tertulis "Akses dan keterandalan feeder" sementara paper memakai garis
    # miring; selisih itu tidak mengubah hitungan tetapi membuat dokumen dan
    # data tidak lagi bisa dicocokkan baris demi baris.
    paper_names = {
        "C1": "Rata-rata tundaan",
        "C2": "Antrean maksimum",
        "C3": "Kelayakan berjalan kaki",
        "C4": "Risiko konflik penyeberangan",
        "C5": "Akses/keterandalan feeder",
        "C6": "Beban biaya CAPEX–OPEX",
        "C7": "Keselarasan antar-lembaga",
    }

    criteria = load_criteria()

    assert {item["criterion"]: item["name"] for item in criteria} == paper_names


def test_benefit_mask_is_derived_from_criteria_csv() -> None:
    mask = load_benefit_mask()

    assert mask.dtype == bool
    assert mask.shape == (7,)
    # C1, C2, C4, C6 = cost; C3, C5, C7 = benefit
    assert mask.tolist() == [False, False, True, False, True, False, True]


def test_benefit_mask_follows_changed_direction(tmp_path: Path) -> None:
    changed = tmp_path / "criteria.csv"
    rows = [
        "criterion,name,unit,direction",
        "C1,Rata-rata tundaan,detik/kendaraan,benefit",
        "C2,Antrean maksimum,meter,cost",
        "C3,Kelayakan berjalan kaki,indeks 0–100,cost",
        "C4,Risiko konflik penyeberangan,skor 1–5,cost",
        "C5,Akses/keterandalan feeder,indeks 0–100,benefit",
        "C6,Beban biaya CAPEX–OPEX,skor 1–5,cost",
        "C7,Keselarasan antar-lembaga,skor 1–5,benefit",
    ]
    changed.write_text("\n".join(rows) + "\n", encoding="utf-8")

    mask = load_benefit_mask(changed)

    assert mask.tolist() == [True, False, False, False, True, False, True]


def test_load_alternatives_describes_five_packages() -> None:
    alternatives = load_alternatives()

    assert [item["alternative"] for item in alternatives] == list(ALTERNATIVE_IDS)
    assert alternatives[1]["name"] == "Trotoar dan penyeberangan inklusif"
    assert alternatives[4]["name"] == "Paket terpadu"
    assert all(item["description"] for item in alternatives)


def test_loaders_reject_malformed_csv(tmp_path: Path) -> None:
    missing_column = tmp_path / "criteria.csv"
    missing_column.write_text(
        "criterion,name,unit\nC1,Rata-rata tundaan,detik/kendaraan\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="direction"):
        load_criteria(missing_column)

    unknown_direction = tmp_path / "bad_direction.csv"
    unknown_direction.write_text(
        "criterion,name,unit,direction\n"
        "C1,Rata-rata tundaan,detik/kendaraan,tinggi\n"
        "C2,Antrean maksimum,meter,cost\n"
        "C3,Kelayakan berjalan kaki,indeks 0-100,benefit\n"
        "C4,Risiko konflik penyeberangan,skor 1-5,cost\n"
        "C5,Akses/keterandalan feeder,indeks 0-100,benefit\n"
        "C6,Beban biaya CAPEX-OPEX,skor 1-5,cost\n"
        "C7,Keselarasan antar-lembaga,skor 1-5,benefit\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="benefit"):
        load_criteria(unknown_direction)

    empty = tmp_path / "empty.csv"
    empty.write_text("criterion,name,unit,direction\n", encoding="utf-8")
    with pytest.raises(ValueError, match="tidak berisi"):
        load_criteria(empty)

    with pytest.raises(FileNotFoundError):
        load_criteria(tmp_path / "does-not-exist.csv")

    partial_performance = tmp_path / "performance.csv"
    partial_performance.write_text(
        "alternative,C1,C2,C3,C4,C5,C6,C7\nA1,68.5,185.0,52.0,3.2,65.0,2.0,4.0\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="harus 5"):
        load_performance(partial_performance)


def test_module_does_not_import_streamlit() -> None:
    assert "streamlit" not in sys.modules

    data_source = Path(__file__).resolve().parents[1] / "prototype" / "data.py"
    tree = ast.parse(data_source.read_text(encoding="utf-8"))
    imported_modules: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported_modules.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported_modules.add(node.module.split(".")[0])

    assert "streamlit" not in imported_modules


def test_benefit_mask_helper_rejects_wrong_length() -> None:
    with pytest.raises(ValueError, match="7"):
        benefit_mask_from_criteria([{"criterion": "C1", "direction": "cost"}])


def test_paper_matrix_is_valid() -> None:
    assert validate_performance(load_performance()) == []


def test_validation_names_the_offending_cell() -> None:
    matrix = load_performance()
    matrix[1, 3] = 7.0  # A2, C4 di luar rentang 1-5

    errors = validate_performance(matrix)

    assert errors == ["A2, C4 harus di antara 1 dan 5 (diterima 7)."]


def test_validation_accepts_fractional_scores_in_range() -> None:
    matrix = load_performance()
    matrix[0, 3] = 2.5  # C4 menerima pecahan
    matrix[0, 5] = 1.25  # C6 menerima pecahan

    assert validate_performance(matrix) == []


def test_validation_rejects_non_positive_queue_and_delay() -> None:
    matrix = load_performance()
    matrix[1, 0] = 0.0  # C1 harus > 0
    matrix[2, 1] = -5.0  # C2 harus > 0

    errors = validate_performance(matrix)

    assert "A2, C1 harus lebih besar dari 0 (diterima 0)." in errors
    assert "A3, C2 harus lebih besar dari 0 (diterima -5)." in errors


def test_validation_enforces_index_range_for_c3_and_c5() -> None:
    matrix = load_performance()
    matrix[0, 2] = 150.0  # C3 di atas 100
    matrix[4, 4] = -1.0  # C5 di bawah 0

    errors = validate_performance(matrix)

    assert "A1, C3 harus di antara 0 dan 100 (diterima 150)." in errors
    assert "A5, C5 harus di antara 0 dan 100 (diterima -1)." in errors


def test_validation_requires_one_positive_value_per_saw_denominator() -> None:
    matrix = load_performance()
    matrix[:, 2] = 0.0  # seluruh kolom C3 nol

    errors = validate_performance(matrix)

    assert errors == ["C3 harus memiliki minimal satu nilai positif."]


def test_validation_requires_one_positive_value_on_c5_column() -> None:
    # C5 punya aturan yang sama dengan C3. Tanpa tes ini, menghapus "C5" dari
    # daftar kriteria yang wajib positif tidak menggagalkan suite.
    matrix = load_performance()
    matrix[:, 4] = 0.0

    errors = validate_performance(matrix)

    assert errors == ["C5 harus memiliki minimal satu nilai positif."]


def test_validation_accepts_exact_range_boundaries() -> None:
    # Batas bawah dan atas bersifat inklusif: 0.0 untuk C3/C5, serta 1.0 dan
    # 5.0 untuk C4/C6/C7.
    matrix = load_performance()
    matrix[0, 2] = 0.0  # C3 batas bawah; kolom masih punya nilai positif lain
    matrix[0, 4] = 0.0  # C5 batas bawah
    matrix[1, 3] = 1.0  # C4 batas bawah
    matrix[2, 3] = 5.0  # C4 batas atas
    matrix[3, 5] = 1.0  # C6 batas bawah
    matrix[4, 5] = 5.0  # C6 batas atas
    matrix[0, 6] = 1.0  # C7 batas bawah
    matrix[1, 6] = 5.0  # C7 batas atas

    assert validate_performance(matrix) == []


def test_validation_returns_messages_for_ndarray_subclasses() -> None:
    # np.matrix adalah subclass ndarray 2D. Sebelum diperbaiki, fungsi ini
    # melempar TypeError alih-alih mengembalikan daftar pesan.
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", PendingDeprecationWarning)
        matrix = np.matrix(load_performance())

    assert validate_performance(matrix) == []


def test_validation_never_raises_for_non_matrix_input() -> None:
    # Kontraknya: selalu mengembalikan daftar pesan, tidak pernah melempar.
    # Ini jalur yang bisa dicapai dari editor tabel di dashboard. Semua input
    # di bawah tidak bisa dibaca sebagai matriks 5x7, jadi harus menghasilkan
    # pesan, bukan daftar kosong dan bukan exception.
    unusable: list[object] = [
        None,
        {"a": [1] * 7},
        np.float64(5.0),
        [[1, 2, 3], [4, 5], [6, 7, 8]],  # list bergerigi
        (value for value in range(35)),  # generator, bukan urutan 5x7
        ["a"] * 35,
    ]

    for value in unusable:
        result = validate_performance(value)
        assert isinstance(result, list)
        assert result != [], f"input {type(value).__name__} seharusnya dilaporkan tidak valid"
        assert all(isinstance(message, str) for message in result)


def test_validation_accepts_equivalent_representations_of_the_paper_matrix() -> None:
    # Bentuk lain dari matriks yang sama tetap valid: masked array dengan mask
    # kosong, object-dtype berisi string numerik, dan integer dtype.
    paper = load_performance()
    equivalents: list[object] = [
        np.ma.masked_array(paper.copy()),
        np.array(paper, dtype=object).astype(str),
        paper.astype(int),
    ]

    for value in equivalents:
        assert validate_performance(value) == []


def test_validation_reports_none_cell_like_an_empty_editor_cell() -> None:
    matrix = np.array(load_performance(), dtype=object)
    matrix[0, 2] = None

    errors = validate_performance(matrix)

    assert errors == ["A1, C3 harus berupa angka hingga."]


def test_validation_reports_range_errors_and_the_zero_denominator_rule() -> None:
    # Kolom yang seluruhnya negatif melanggar dua aturan sekaligus: rentang per
    # sel dan syarat minimal satu nilai positif. Keduanya dilaporkan.
    matrix = load_performance()
    matrix[:, 2] = -5.0

    errors = validate_performance(matrix)

    assert len(errors) == 6
    assert "A1, C3 harus di antara 0 dan 100 (diterima -5)." in errors
    assert "C3 harus memiliki minimal satu nilai positif." in errors


def test_validation_rejects_complex_values() -> None:
    matrix = load_performance().astype(complex)
    matrix[0, 0] = 1 + 2j

    errors = validate_performance(matrix)

    assert errors == [
        "Matriks kinerja harus berisi angka nyata, bukan bilangan kompleks."
    ]


def test_validation_reports_every_out_of_range_cell() -> None:
    matrix = load_performance()
    matrix[0, 3] = 9.0  # A1, C4
    matrix[2, 5] = 0.5  # A3, C6

    errors = validate_performance(matrix)

    assert len(errors) == 2
    assert "A1, C4 harus di antara 1 dan 5 (diterima 9)." in errors
    assert "A3, C6 harus di antara 1 dan 5 (diterima 0.5)." in errors


def test_validation_rejects_zero_on_benefit_criterion_with_narrow_range() -> None:
    # C7 adalah benefit, tetapi rentangnya 1-5. Batas mengikuti ID kriteria,
    # bukan arah benefit/cost, sehingga nol harus tetap ditolak.
    matrix = load_performance()
    matrix[0, 6] = 0.0

    errors = validate_performance(matrix)

    assert errors == ["A1, C7 harus di antara 1 dan 5 (diterima 0)."]


def test_validation_rejects_non_finite_cells() -> None:
    matrix = load_performance()
    matrix[2, 4] = np.nan
    matrix[3, 1] = np.inf

    errors = validate_performance(matrix)

    assert "A3, C5 harus berupa angka hingga." in errors
    assert "A4, C2 harus berupa angka hingga." in errors


def test_validation_rejects_wrong_shape_and_non_numeric_input() -> None:
    assert validate_performance(np.ones((4, 7))) == [
        "Matriks kinerja harus berukuran 5x7, diterima 4x7."
    ]
    assert validate_performance(np.ones(5)) == [
        "Matriks kinerja harus berukuran 5x7."
    ]

    with_strings = [["a"] * 7 for _ in range(5)]
    assert validate_performance(with_strings) == [
        "Matriks kinerja harus berukuran 5x7 dengan angka nyata pada setiap sel."
    ]


def test_validation_accepts_plain_list_input() -> None:
    assert validate_performance(load_performance().tolist()) == []


def test_reset_performance_restores_paper_matrix() -> None:
    matrix = reset_performance()

    assert np.array_equal(matrix, PAPER_PERFORMANCE)


def test_reset_performance_returns_independent_copy() -> None:
    first = reset_performance()
    first[0, 0] = 999.0

    second = reset_performance()

    assert second[0, 0] == 68.5
    assert np.array_equal(second, PAPER_PERFORMANCE)


def test_loader_accepts_utf8_with_bom(tmp_path: Path) -> None:
    # Berkas hasil ekspor "CSV UTF-8" Excel membawa BOM. Tanpa penanganan,
    # nama kolom pertama ikut membawa BOM dan kolom kunci tidak ditemukan.
    bom_file = tmp_path / "performance.csv"
    payload = DEFAULT_PERFORMANCE_CSV.read_bytes()
    bom_file.write_bytes(b"\xef\xbb\xbf" + payload)

    assert np.array_equal(load_performance(bom_file), PAPER_PERFORMANCE)


def test_loader_reports_first_divergent_row(tmp_path: Path) -> None:
    swapped = tmp_path / "performance.csv"
    swapped.write_text(
        "alternative,C1,C2,C3,C4,C5,C6,C7\n"
        "A1,68.5,185.0,52.0,3.2,65.0,2.0,4.0\n"
        "A3,52.4,120.0,48.0,3.5,50.0,3.0,3.0\n"
        "A2,78.0,210.0,88.0,1.8,45.0,3.0,4.0\n"
        "A4,62.0,160.0,60.0,2.4,85.0,4.0,2.0\n"
        "A5,44.8,95.0,92.0,1.2,90.0,5.0,5.0\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="baris 3"):
        load_performance(swapped)


def test_loader_rejects_duplicate_alternative_id(tmp_path: Path) -> None:
    duplicated = tmp_path / "performance.csv"
    duplicated.write_text(
        "alternative,C1,C2,C3,C4,C5,C6,C7\n"
        "A1,68.5,185.0,52.0,3.2,65.0,2.0,4.0\n"
        "A1,78.0,210.0,88.0,1.8,45.0,3.0,4.0\n"
        "A3,52.4,120.0,48.0,3.5,50.0,3.0,3.0\n"
        "A4,62.0,160.0,60.0,2.4,85.0,4.0,2.0\n"
        "A5,44.8,95.0,92.0,1.2,90.0,5.0,5.0\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="duplikat"):
        load_performance(duplicated)


def test_loader_rejects_wrong_final_alternative_id(tmp_path: Path) -> None:
    # Baris terakhir juga harus diperiksa. Tanpa tes ini, menerima ID salah di
    # posisi terakhir tidak menggagalkan suite.
    wrong_last = tmp_path / "performance.csv"
    wrong_last.write_text(
        "alternative,C1,C2,C3,C4,C5,C6,C7\n"
        "A1,68.5,185.0,52.0,3.2,65.0,2.0,4.0\n"
        "A2,78.0,210.0,88.0,1.8,45.0,3.0,4.0\n"
        "A3,52.4,120.0,48.0,3.5,50.0,3.0,3.0\n"
        "A4,62.0,160.0,60.0,2.4,85.0,4.0,2.0\n"
        "A6,44.8,95.0,92.0,1.2,90.0,5.0,5.0\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="baris 6"):
        load_performance(wrong_last)


def test_loader_rejects_missing_performance_column(tmp_path: Path) -> None:
    truncated = tmp_path / "performance.csv"
    truncated.write_text(
        "alternative,C1,C2,C3,C4,C5,C7\n"
        "A1,68.5,185.0,52.0,3.2,65.0,4.0\n"
        "A2,78.0,210.0,88.0,1.8,45.0,4.0\n"
        "A3,52.4,120.0,48.0,3.5,50.0,3.0\n"
        "A4,62.0,160.0,60.0,2.4,85.0,2.0\n"
        "A5,44.8,95.0,92.0,1.2,90.0,5.0\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="C6"):
        load_performance(truncated)


def test_benefit_mask_rejects_unknown_direction() -> None:
    # Salah ketik arah tidak boleh diam-diam dianggap cost; itu akan membalik
    # arah kriteria dan menghasilkan peringkat salah tanpa pesan.
    criteria = [
        {"criterion": f"C{index}", "direction": "mx"} for index in range(1, 8)
    ]

    with pytest.raises(ValueError, match="benefit"):
        benefit_mask_from_criteria(criteria)


def test_benefit_mask_rejects_missing_direction_key() -> None:
    criteria = [{"criterion": f"C{index}"} for index in range(1, 8)]

    with pytest.raises(ValueError, match="direction"):
        benefit_mask_from_criteria(criteria)


def test_validation_returns_message_for_overflow_integer() -> None:
    huge = [[10**400] * 7 for _ in range(5)]

    errors = validate_performance(huge)

    assert len(errors) == 1
    assert "5x7" in errors[0]
