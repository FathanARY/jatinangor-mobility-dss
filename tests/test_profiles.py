from __future__ import annotations

import ast
from pathlib import Path

import numpy as np

from prototype.ahp import muat_matriks_perbandingan
from prototype.dashboard import buat_kriteria_tambahan
from prototype.data import ID_KRITERIA, muat_kinerja, muat_kondisi_simpul
from prototype.profiles import (
    BATAS_UKURAN_JSON_BITA,
    VERSI_SKEMA_PROFIL,
    buat_data_profil,
    muat_profil_lokal,
    serialisasi_profil_json,
    simpan_profil_lokal,
    urai_profil_json,
    validasi_data_profil,
)


def test_modul_profil_tidak_mengimpor_streamlit() -> None:
    jalur = Path(__file__).resolve().parents[1] / "prototype" / "profiles.py"
    pohon = ast.parse(jalur.read_text(encoding="utf-8"))
    impor = {
        alias.name.split(".")[0]
        for simpul in ast.walk(pohon)
        if isinstance(simpul, ast.Import)
        for alias in simpul.names
    } | {
        simpul.module.split(".")[0]
        for simpul in ast.walk(pohon)
        if isinstance(simpul, ast.ImportFrom) and simpul.module
    }
    assert "streamlit" not in impor


def test_round_trip_profil_lengkap_menjaga_presisi() -> None:
    matriks_dasar = muat_kinerja()
    matriks_edit = np.hstack(
        [
            matriks_dasar,
            np.array([[2.5], [3.0], [3.5], [4.0], [4.5]]),
        ]
    )
    matriks_edit[4, 5] = 1.123456789012345
    kriteria_c8, kesalahan_c8 = buat_kriteria_tambahan(
        id_kriteria="C8",
        nama="Kenyamanan halte",
        satuan="skor 1–5",
        arah="benefit",
        jenis_aturan="range_1_5",
        nilai_awal=[2.5, 3.0, 3.5, 4.0, 4.5],
        rasio_terhadap_kriteria_sebelumnya={kode: 1.0 for kode in ID_KRITERIA},
        id_kriteria_sebelumnya=ID_KRITERIA,
    )
    assert kesalahan_c8 == []
    assert kriteria_c8 is not None

    perbandingan_dasar = muat_matriks_perbandingan()
    kondisi_simpul = muat_kondisi_simpul()
    kondisi_simpul["N5"]["congestion_score"] = 4.75

    data_profil = buat_data_profil(
        id_skenario="S1",
        matriks=matriks_edit,
        nama="Simulasi Jatinangor S1",
        kriteria_tambahan=[kriteria_c8],
        perbandingan_dasar=perbandingan_dasar,
        kondisi_simpul=kondisi_simpul,
        waktu_simpan="2026-12-02T12:00:00+00:00",
    )

    assert data_profil["schema_version"] == VERSI_SKEMA_PROFIL
    assert validasi_data_profil(data_profil) == []

    teks_json = serialisasi_profil_json(data_profil)
    profil_hasil, kesalahan = urai_profil_json(teks_json)

    assert kesalahan == []
    assert profil_hasil is not None
    assert profil_hasil["scenario_id"] == "S1"
    assert profil_hasil["name"] == "Simulasi Jatinangor S1"
    assert np.array_equal(profil_hasil["matrix"], matriks_edit)
    assert np.array_equal(profil_hasil["base_pairwise"], perbandingan_dasar)
    assert profil_hasil["node_conditions"]["N5"]["congestion_score"] == 4.75
    assert len(profil_hasil["custom_criteria"]) == 1
    assert profil_hasil["custom_criteria"][0]["criterion"] == "C8"
    assert serialisasi_profil_json(profil_hasil) == teks_json


def test_simpan_dan_muat_profil_lokal(tmp_path: Path) -> None:
    data_profil = buat_data_profil(
        id_skenario="S0",
        matriks=muat_kinerja(),
        nama="Dasar Paper",
    )
    tujuan = tmp_path / "sub" / "profil-dasar.json"

    jalur_tersimpan = simpan_profil_lokal(data_profil, tujuan)
    assert jalur_tersimpan == tujuan
    assert tujuan.is_file()

    hasil, kesalahan = muat_profil_lokal(tujuan)
    assert kesalahan == []
    assert hasil is not None
    assert hasil["scenario_id"] == "S0"
    assert np.array_equal(hasil["matrix"], muat_kinerja())

    hilang, kesalahan_hilang = muat_profil_lokal(tmp_path / "tidak-ada.json")
    assert hilang is None
    assert len(kesalahan_hilang) == 1


def test_urai_profil_json_menolak_masukan_tidak_valid() -> None:
    hasil_rusak, err_rusak = urai_profil_json("{tidak valid")
    assert hasil_rusak is None
    assert err_rusak

    hasil_bita, err_bita = urai_profil_json(b"\xff\xfe")
    assert hasil_bita is None
    assert "UTF-8" in err_bita[0]

    hasil_besar, err_besar = urai_profil_json("x" * (BATAS_UKURAN_JSON_BITA + 1))
    assert hasil_besar is None
    assert "1 MB" in err_besar[0]


def test_validasi_data_profil_menolak_skema_dan_isi_tidak_sah() -> None:
    dasar = buat_data_profil(id_skenario="S0", matriks=muat_kinerja())

    versi_salah = {**dasar, "schema_version": True}
    assert any("Versi skema" in pesan for pesan in validasi_data_profil(versi_salah))

    skenario_salah = {**dasar, "scenario_id": "S9"}
    assert any("scenario_id" in pesan for pesan in validasi_data_profil(skenario_salah))

    matriks_salah = {**dasar, "matrix": [[0.0] * 7 for _ in range(5)]}
    assert any("C1" in pesan for pesan in validasi_data_profil(matriks_salah))

    kustom_cost_0_100 = {
        **dasar,
        "custom_criteria": [
            {
                "criterion": "C8",
                "name": "Biaya tambahan",
                "unit": "indeks",
                "direction": "cost",
                "rule_kind": "range_0_100",
                "initial_values": [10, 20, 30, 40, 50],
                "comparisons": {kode: 1.0 for kode in ID_KRITERIA},
            }
        ],
    }
    assert any("0–100" in pesan for pesan in validasi_data_profil(kustom_cost_0_100))

    pairwise_buruk = muat_matriks_perbandingan()
    pairwise_buruk[0, 0] = 2.0
    pairwise_buruk[0, 1] = 5.0
    pairwise_buruk[1, 0] = 5.0
    profil_pairwise_buruk = {**dasar, "base_pairwise": pairwise_buruk.tolist()}
    kesalahan_pw = validasi_data_profil(profil_pairwise_buruk)
    assert any("Diagonal" in pesan for pesan in kesalahan_pw)
    assert any("resiprokal" in pesan for pesan in kesalahan_pw)

    kondisi_buruk = muat_kondisi_simpul()
    kondisi_buruk["N1"]["congestion_score"] = 9.0
    profil_kondisi_buruk = {**dasar, "node_conditions": kondisi_buruk}
    assert any("N1, congestion_score" in pesan for pesan in validasi_data_profil(profil_kondisi_buruk))
