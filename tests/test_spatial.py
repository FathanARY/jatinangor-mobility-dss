from __future__ import annotations

import ast
from pathlib import Path
import sys

import pytest

from prototype.dashboard import muat_data_acuan, susun_ringkasan_dasbor
from prototype.data import ID_ALTERNATIF
from prototype.spatial import (
    BATAS_BUJUR_JATINANGOR,
    BATAS_LINTANG_JATINANGOR,
    CSV_ALUR_KORIDOR,
    CSV_SIMPUL_KORIDOR,
    buat_detail_simpul,
    buat_rekomendasi_spasial,
    muat_alur_koridor,
    muat_simpul_koridor,
)


def test_modul_spasial_tanpa_streamlit_dan_pydeck() -> None:
    assert "streamlit" not in sys.modules
    assert "pydeck" not in sys.modules

    sumber = Path(__file__).resolve().parents[1] / "prototype" / "spatial.py"
    pohon_sintaks = ast.parse(sumber.read_text(encoding="utf-8"))
    modul_diimpor: set[str] = set()
    for simpul in ast.walk(pohon_sintaks):
        if isinstance(simpul, ast.Import):
            modul_diimpor.update(nama_impor.name.split(".")[0] for nama_impor in simpul.names)
        elif isinstance(simpul, ast.ImportFrom) and simpul.module:
            modul_diimpor.add(simpul.module.split(".")[0])

    assert "streamlit" not in modul_diimpor
    assert "pydeck" not in modul_diimpor


def test_integritas_simpul_dan_alur_koridor() -> None:
    daftar_simpul = muat_simpul_koridor(CSV_SIMPUL_KORIDOR)
    assert len(daftar_simpul) == 12
    daftar_id_simpul = [simpul["node_id"] for simpul in daftar_simpul]
    assert daftar_id_simpul == [f"N{nomor}" for nomor in range(1, 13)]
    assert all("cileunyi" not in simpul["name"].lower() for simpul in daftar_simpul)

    simpul_per_id = {simpul["node_id"]: simpul for simpul in daftar_simpul}
    assert simpul_per_id["N1"]["latitude"] == pytest.approx(-6.935724173901752, abs=1e-9)
    assert simpul_per_id["N1"]["longitude"] == pytest.approx(107.76452678126309, abs=1e-9)
    assert simpul_per_id["N7"]["latitude"] == pytest.approx(-6.9339719167831735, abs=1e-9)
    assert simpul_per_id["N8"]["latitude"] == pytest.approx(-6.932294917232023, abs=1e-9)
    assert simpul_per_id["N9"]["name"] == "Arnes Shuttle Jatinangor"
    assert simpul_per_id["N10"]["name"] == "Lintas Shuttle Jatinangor"
    assert simpul_per_id["N10"]["latitude"] == pytest.approx(-6.932818373280189, abs=1e-9)
    assert simpul_per_id["N11"]["name"] == "Bhisa Shuttle Jatinangor"
    assert simpul_per_id["N11"]["latitude"] == pytest.approx(-6.932584302094137, abs=1e-9)

    lintang_min, lintang_maks = BATAS_LINTANG_JATINANGOR
    bujur_min, bujur_maks = BATAS_BUJUR_JATINANGOR
    for simpul in daftar_simpul:
        assert lintang_min <= simpul["latitude"] <= lintang_maks
        assert bujur_min <= simpul["longitude"] <= bujur_maks
        assert simpul["modes"]

    daftar_alur = muat_alur_koridor(
        CSV_ALUR_KORIDOR,
        id_simpul_valid=daftar_id_simpul,
    )
    alternatif_tercakup = {alur["alternative"] for alur in daftar_alur}
    assert alternatif_tercakup == set(ID_ALTERNATIF)
    for alur in daftar_alur:
        assert alur["from_node"] in daftar_id_simpul
        assert alur["to_node"] in daftar_id_simpul
        assert alur["from_node"] != alur["to_node"]


def test_pembaca_menolak_koordinat_dan_simpul_tidak_valid(
    tmp_path: Path,
) -> None:
    csv_simpul_tidak_valid = tmp_path / "bad_nodes.csv"
    csv_simpul_tidak_valid.write_text(
        "node_id,short_label,name,modes,zone,latitude,longitude,corridor_role,description\n"
        "N1,N1,Luar Jatinangor,Bus,Zona,-6.2000,106.8000,Role,Desc\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="di luar rentang"):
        muat_simpul_koridor(csv_simpul_tidak_valid)

    csv_alur_tidak_valid = tmp_path / "bad_transfers.csv"
    csv_alur_tidak_valid.write_text(
        "alternative,transfer_id,from_node,to_node,transfer_type,phase,action_summary\n"
        "A1,T1,N1,N99,Drop-off,Fase 1,Test\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="N99"):
        muat_alur_koridor(csv_alur_tidak_valid, id_simpul_valid=("N1", "N2"))


def test_rekomendasi_berubah_menurut_skenario_dan_edit() -> None:
    alternatif, _, penanda_manfaat, matriks_paper = muat_data_acuan()
    daftar_simpul = muat_simpul_koridor()
    daftar_alur = muat_alur_koridor(id_simpul_valid=[simpul["node_id"] for simpul in daftar_simpul])

    hasil_s0 = susun_ringkasan_dasbor(
        matriks_paper,
        "S0",
        penanda_manfaat,
        matriks_paper=matriks_paper,
        alternatif=alternatif,
        simpul_koridor=daftar_simpul,
        alur_koridor=daftar_alur,
    )
    assert hasil_s0.peta is not None
    assert hasil_s0.peta.alternatif_rekomendasi == ("A5",)
    assert hasil_s0.peta.alternatif_tampil == ("A5",)
    assert hasil_s0.peta.sedang_pratinjau is False
    assert hasil_s0.peta.peringkat_pertama_seri is False
    assert hasil_s0.peta.id_simpul_aktif == tuple(f"N{nomor}" for nomor in range(1, 13))
    assert hasil_s0.peta.jumlah_simpul_tampil == 12
    assert len(hasil_s0.peta.data_alur) == 11

    hasil_s1 = susun_ringkasan_dasbor(
        matriks_paper,
        "S1",
        penanda_manfaat,
        matriks_paper=matriks_paper,
        alternatif=alternatif,
        simpul_koridor=daftar_simpul,
        alur_koridor=daftar_alur,
    )
    assert hasil_s1.peta is not None
    assert hasil_s1.peta.alternatif_rekomendasi == ("A2",)
    assert hasil_s1.peta.id_simpul_aktif == (
        "N2",
        "N3",
        "N4",
        "N5",
        "N6",
        "N7",
        "N8",
        "N12",
    )
    assert len(hasil_s1.peta.data_alur) == 7
    id_simpul_nonaktif = [
        simpul["node_id"] for simpul in hasil_s1.peta.data_simpul if not simpul["is_active"]
    ]
    assert id_simpul_nonaktif == ["N1", "N9", "N10", "N11"]

    matriks_edit = matriks_paper.copy()
    matriks_edit[4, 5] = 1.0
    hasil_s1_edit = susun_ringkasan_dasbor(
        matriks_edit,
        "S1",
        penanda_manfaat,
        matriks_paper=matriks_paper,
        alternatif=alternatif,
        simpul_koridor=daftar_simpul,
        alur_koridor=daftar_alur,
    )
    assert hasil_s1_edit.peta is not None
    assert hasil_s1_edit.peta.alternatif_rekomendasi == ("A5",)
    assert len(hasil_s1_edit.peta.id_simpul_aktif) == 12


def test_filter_memisahkan_bus_angkot_dan_shuttle() -> None:
    alternatif, _, penanda_manfaat, matriks_paper = muat_data_acuan()
    daftar_simpul = muat_simpul_koridor()
    daftar_alur = muat_alur_koridor(id_simpul_valid=[simpul["node_id"] for simpul in daftar_simpul])

    simpul_per_moda = {
        "Bus": ["N2", "N3", "N5", "N7", "N8"],
        "Shuttle Bus": ["N9", "N10", "N11"],
        "Angkot": ["N1", "N2", "N4", "N5", "N6", "N7", "N8", "N12"],
    }
    for moda, id_simpul_harapan in simpul_per_moda.items():
        hasil = susun_ringkasan_dasbor(
            matriks_paper,
            "S0",
            penanda_manfaat,
            matriks_paper=matriks_paper,
            alternatif=alternatif,
            simpul_koridor=daftar_simpul,
            alur_koridor=daftar_alur,
            filter_moda=moda,
        )
        assert hasil.peta is not None
        assert [simpul["node_id"] for simpul in hasil.peta.data_simpul] == id_simpul_harapan
        assert hasil.peta.jumlah_simpul_tampil == len(id_simpul_harapan)


def test_rekomendasi_mendukung_pratinjau_dan_peringkat_seri() -> None:
    alternatif, _, _, _ = muat_data_acuan()
    daftar_simpul = muat_simpul_koridor()
    daftar_alur = muat_alur_koridor(id_simpul_valid=[simpul["node_id"] for simpul in daftar_simpul])
    skor = {"A1": 0.85, "A2": 0.60, "A3": 0.50, "A4": 0.70, "A5": 0.85}
    peringkat = {"A1": 1, "A2": 4, "A3": 5, "A4": 3, "A5": 1}

    hasil_seri = buat_rekomendasi_spasial(
        ("A1", "A5"),
        skor,
        peringkat,
        alternatif,
        daftar_simpul,
        daftar_alur,
    )
    assert hasil_seri.peringkat_pertama_seri is True
    assert hasil_seri.sedang_pratinjau is False
    assert "seri" in hasil_seri.judul.lower()
    assert hasil_seri.alternatif_tampil == ("A1", "A5")
    assert len(hasil_seri.data_alur) == 17

    hasil_pratinjau = buat_rekomendasi_spasial(
        ("A5",),
        {"A1": 0.23, "A2": 0.59, "A3": 0.25, "A4": 0.45, "A5": 0.8665},
        {"A1": 5, "A2": 2, "A3": 4, "A4": 3, "A5": 1},
        alternatif,
        daftar_simpul,
        daftar_alur,
        id_alternatif_pratinjau="A4",
    )
    assert hasil_pratinjau.sedang_pratinjau is True
    assert hasil_pratinjau.alternatif_rekomendasi == ("A5",)
    assert hasil_pratinjau.alternatif_tampil == ("A4",)
    assert hasil_pratinjau.id_simpul_aktif == (
        "N2",
        "N3",
        "N5",
        "N7",
        "N8",
        "N9",
        "N10",
        "N11",
        "N12",
    )


def test_detail_simpul_mengurutkan_paket_menurut_peringkat() -> None:
    alternatif, _, _, _ = muat_data_acuan()
    daftar_simpul = muat_simpul_koridor()
    daftar_alur = muat_alur_koridor(id_simpul_valid=[simpul["node_id"] for simpul in daftar_simpul])
    skor = {"A1": 0.2314, "A2": 0.5911, "A3": 0.2532, "A4": 0.4585, "A5": 0.8665}
    peringkat = {"A1": 5, "A2": 2, "A3": 4, "A4": 3, "A5": 1}

    detail_simpul = buat_detail_simpul(
        "N8", daftar_simpul, daftar_alur, alternatif, skor, peringkat, ("A5",)
    )
    assert detail_simpul["node_id"] == "N8"
    assert detail_simpul["modes"] == "Bus & Angkot"
    assert detail_simpul["is_active"] is True
    assert [baris["Alternatif"] for baris in detail_simpul["package_rows"]] == [
        "A5",
        "A2",
        "A4",
        "A3",
        "A1",
    ]


def test_rekomendasi_spasial_disembunyikan_saat_input_tidak_valid() -> None:
    _, _, penanda_manfaat, matriks_paper = muat_data_acuan()
    matriks_tidak_valid = matriks_paper.copy()
    matriks_tidak_valid[1, 3] = 9.0
    hasil = susun_ringkasan_dasbor(
        matriks_tidak_valid,
        "S0",
        penanda_manfaat,
        matriks_paper=matriks_paper,
    )
    assert hasil.kesalahan_validasi
    assert hasil.peta is None
