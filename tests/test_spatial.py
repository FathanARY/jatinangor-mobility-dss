from __future__ import annotations

import ast
from pathlib import Path
import sys

import pytest

from prototype.ahp import hitung_ahp
from prototype.dashboard import muat_data_acuan, susun_ringkasan_dasbor
from prototype.data import (
    ID_ALTERNATIF,
    ID_SIMPUL,
    muat_alternatif,
    muat_kondisi_simpul,
    muat_kinerja,
    muat_kriteria,
    muat_penanda_manfaat,
)
from prototype.ranking import skor_topsis
from prototype.spatial import (
    BATAS_BUJUR_JATINANGOR,
    BATAS_LINTANG_JATINANGOR,
    CSV_ALUR_KORIDOR,
    CSV_SIMPUL_KORIDOR,
    buat_detail_simpul,
    buat_rekomendasi_per_simpul,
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



def _masukan_rekomendasi_simpul():
    hasil_ahp = hitung_ahp()
    kriteria = muat_kriteria()
    matriks = muat_kinerja()
    skor = skor_topsis(matriks, hasil_ahp.bobot, muat_penanda_manfaat())
    return (
        muat_simpul_koridor(),
        muat_kondisi_simpul(),
        hasil_ahp.bobot,
        [entri["criterion"] for entri in kriteria],
        skor,
        muat_alternatif(),
    )


def _kondisi_seragam(
    kemacetan: float = 2.0,
    konflik: float = 2.0,
    dropoff: float = 2.0,
    feeder: float = 2.0,
    kompleksitas: float = 4.0,
):
    return {
        id_simpul: {
            "congestion_score": kemacetan,
            "pedestrian_conflict_score": konflik,
            "dropoff_disorder_score": dropoff,
            "feeder_gap_score": feeder,
            "implementation_complexity": kompleksitas,
        }
        for id_simpul in ID_SIMPUL
    }


def _hitung_rekomendasi(kondisi, skor_topsis=None, bobot=None, id_kriteria=None):
    masukan = _masukan_rekomendasi_simpul()
    return buat_rekomendasi_per_simpul(
        masukan[0],
        kondisi,
        masukan[2] if bobot is None else bobot,
        masukan[3] if id_kriteria is None else id_kriteria,
        masukan[4] if skor_topsis is None else skor_topsis,
        masukan[5],
    )


def test_rekomendasi_per_simpul_menggunakan_dataset_n1_sampai_n12():
    masukan = _masukan_rekomendasi_simpul()
    hasil = buat_rekomendasi_per_simpul(*masukan)
    assert len(hasil) == 12
    assert [entri["skor_urgensi"] for entri in hasil] == sorted(
        (entri["skor_urgensi"] for entri in hasil), reverse=True
    )
    assert {entri["node_id"] for entri in hasil} == set(ID_SIMPUL)
    assert all(
        set(entri)
        == {
            "node_id",
            "skor_urgensi",
            "peringkat_urgensi",
            "kode_paket",
            "alasan",
            "warna_rgba",
        }
        for entri in hasil
    )
    assert all(0.0 <= entri["skor_urgensi"] <= 100.0 for entri in hasil)
    assert all(1 <= entri["peringkat_urgensi"] <= 12 for entri in hasil)
    assert all(entri["kode_paket"] in ID_ALTERNATIF for entri in hasil)
    assert all(len(entri["warna_rgba"]) == 4 for entri in hasil)


def test_muat_kondisi_simpul_mendukung_nilai_pecahan():
    kondisi = muat_kondisi_simpul()
    assert kondisi["N5"]["congestion_score"] == pytest.approx(4.6)
    assert kondisi["N5"]["pedestrian_conflict_score"] == pytest.approx(4.5)


def test_pemetaan_masalah_tertinggi_ke_paket_a1_sampai_a4():
    kasus = [
        ("A1", {"congestion_score": 2.0, "pedestrian_conflict_score": 2.0, "dropoff_disorder_score": 5.0, "feeder_gap_score": 2.0}),
        ("A2", {"congestion_score": 2.0, "pedestrian_conflict_score": 5.0, "dropoff_disorder_score": 2.0, "feeder_gap_score": 2.0}),
        ("A3", {"congestion_score": 5.0, "pedestrian_conflict_score": 2.0, "dropoff_disorder_score": 2.0, "feeder_gap_score": 2.0}),
        ("A4", {"congestion_score": 2.0, "pedestrian_conflict_score": 2.0, "dropoff_disorder_score": 2.0, "feeder_gap_score": 5.0}),
    ]
    for paket, nilai in kasus:
        kondisi = _kondisi_seragam()
        for id_simpul in ID_SIMPUL:
            kondisi[id_simpul].update(nilai)
        hasil = _hitung_rekomendasi(kondisi)
        assert {entri["kode_paket"] for entri in hasil} == {paket}


def test_paket_a5_hanya_dipilih_bila_kompleksitas_di_bawah_4():
    kondisi = _kondisi_seragam(kemacetan=5.0, konflik=4.0, dropoff=3.0, feeder=2.0, kompleksitas=3.9)
    hasil = _hitung_rekomendasi(kondisi)
    assert {entri["kode_paket"] for entri in hasil} == {"A5"}

    kondisi = _kondisi_seragam(kemacetan=5.0, konflik=4.0, dropoff=3.0, feeder=2.0, kompleksitas=4.0)
    hasil = _hitung_rekomendasi(kondisi)
    assert {entri["kode_paket"] for entri in hasil} == {"A3"}


def test_seri_masalah_menggunakan_topsis_lalu_kode_paket_terkecil():
    kondisi = _kondisi_seragam(kemacetan=5.0, konflik=5.0, dropoff=2.0, feeder=2.0)
    skor = [0.1, 0.7, 0.7 + 5e-13, 0.2, 0.9]
    hasil = _hitung_rekomendasi(kondisi, skor_topsis=skor)
    assert {entri["kode_paket"] for entri in hasil} == {"A2"}
    assert all("TOPSIS seri" in entri["alasan"] for entri in hasil)

    hasil_topsis_tertinggi = _hitung_rekomendasi(
        kondisi, skor_topsis=[0.1, 0.4, 0.8, 0.2, 0.9]
    )
    assert {entri["kode_paket"] for entri in hasil_topsis_tertinggi} == {"A3"}
    assert all("TOPSIS memilih A3" in entri["alasan"] for entri in hasil_topsis_tertinggi)


def test_seri_urgensi_memakai_peringkat_kompetisi_dan_urutan_id_numerik():
    kondisi = _kondisi_seragam()
    for id_simpul in ("N2", "N10"):
        kondisi[id_simpul] = {
            "congestion_score": 4.0,
            "pedestrian_conflict_score": 4.0,
            "dropoff_disorder_score": 4.0,
            "feeder_gap_score": 4.0,
            "implementation_complexity": 4.0,
        }
    hasil = _hitung_rekomendasi(kondisi)
    assert [entri["node_id"] for entri in hasil[:2]] == ["N2", "N10"]
    assert [entri["peringkat_urgensi"] for entri in hasil[:3]] == [1, 1, 3]


def test_urgensi_minimum_memilih_paket_dengan_topsis_dan_alasan_khusus():
    kondisi = _kondisi_seragam(kemacetan=1.0, konflik=1.0, dropoff=1.0, feeder=1.0)
    hasil = _hitung_rekomendasi(
        kondisi, skor_topsis=[0.2, 0.3, 0.4, 0.8, 0.95]
    )
    assert {entri["skor_urgensi"] for entri in hasil} == {0.0}
    assert {entri["kode_paket"] for entri in hasil} == {"A4"}
    assert {entri["alasan"] for entri in hasil} == {"Urgensi minimum"}
    assert {tuple(entri["warna_rgba"]) for entri in hasil} == {(148, 163, 184, 230)}


def test_warna_urgensi_tepat_pada_batas_50_dan_75():
    kondisi_50 = _kondisi_seragam(kemacetan=3.0, konflik=3.0, dropoff=3.0, feeder=3.0)
    hasil_50 = _hitung_rekomendasi(kondisi_50)
    assert {entri["skor_urgensi"] for entri in hasil_50} == {50.0}
    assert {tuple(entri["warna_rgba"]) for entri in hasil_50} == {(245, 158, 11, 235)}

    kondisi_75 = _kondisi_seragam(kemacetan=4.0, konflik=4.0, dropoff=4.0, feeder=4.0)
    hasil_75 = _hitung_rekomendasi(kondisi_75)
    assert all(entri["skor_urgensi"] == pytest.approx(75.0) for entri in hasil_75)
    assert {tuple(entri["warna_rgba"]) for entri in hasil_75} == {(239, 68, 68, 245)}


def test_bobot_dipasangkan_berdasarkan_id_kriteria_dengan_kriteria_tambahan():
    masukan = _masukan_rekomendasi_simpul()
    hasil_asli = buat_rekomendasi_per_simpul(*masukan)
    id_kriteria_baru = ("C7", "C5", "C4", "C3", "C2", "C1", "C6", "C8")
    bobot_per_id = dict(zip(masukan[3], masukan[2]))
    bobot_baru = [bobot_per_id.get(id_kriteria, 0.0) for id_kriteria in id_kriteria_baru[:-1]] + [0.1]
    hasil_baru = _hitung_rekomendasi(
        masukan[1],
        skor_topsis=masukan[4],
        bobot=bobot_baru,
        id_kriteria=id_kriteria_baru,
    )
    skor_asli = {entri["node_id"]: entri["skor_urgensi"] for entri in hasil_asli}
    skor_baru = {entri["node_id"]: entri["skor_urgensi"] for entri in hasil_baru}
    assert skor_baru == pytest.approx(skor_asli)


def test_rekomendasi_menolak_kondisi_simpul_tidak_valid():
    kondisi = _kondisi_seragam()
    kondisi["N5"]["congestion_score"] = 5.1
    with pytest.raises(ValueError, match="N5, congestion_score"):
        _hitung_rekomendasi(kondisi)



def test_contoh_n5_mengikuti_rubrik_urgensi_dan_kompleksitas():
    kondisi = _kondisi_seragam()
    kondisi["N5"] = {
        "congestion_score": 5.0,
        "pedestrian_conflict_score": 2.0,
        "dropoff_disorder_score": 3.0,
        "feeder_gap_score": 2.0,
        "implementation_complexity": 2.0,
    }
    hasil_awal = _hitung_rekomendasi(kondisi)
    n5_awal = next(entri for entri in hasil_awal if entri["node_id"] == "N5")
    assert n5_awal["skor_urgensi"] == pytest.approx(45.71, abs=0.01)
    assert n5_awal["kode_paket"] == "A3"

    kondisi["N5"]["pedestrian_conflict_score"] = 4.0
    hasil_konflik = _hitung_rekomendasi(kondisi)
    n5_konflik = next(entri for entri in hasil_konflik if entri["node_id"] == "N5")
    assert n5_konflik["skor_urgensi"] == pytest.approx(67.49, abs=0.01)
    assert n5_konflik["kode_paket"] == "A5"

    kondisi["N5"]["implementation_complexity"] = 4.0
    hasil_kompleks = _hitung_rekomendasi(kondisi)
    n5_kompleks = next(entri for entri in hasil_kompleks if entri["node_id"] == "N5")
    assert n5_kompleks["skor_urgensi"] == pytest.approx(n5_konflik["skor_urgensi"])
    assert n5_kompleks["kode_paket"] == "A3"
