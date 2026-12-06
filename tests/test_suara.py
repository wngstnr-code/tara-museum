import pytest

from tara.suara import SuaraTidakSah, rapikan, terbilang, untuk_suara, wer


@pytest.mark.parametrize("n,kata", [(0, "nol"), (11, "sebelas"), (19, "sembilan belas"), (100, "seratus"),
                                    (1000, "seribu"), (1950, "seribu sembilan ratus lima puluh"),
                                    (25000, "dua puluh lima ribu"), (2026, "dua ribu dua puluh enam")])
def test_terbilang(n, kata):
    assert terbilang(n) == kata


def test_teks_untuk_suara_tanpa_angka_dan_tanda_baca():
    potong = untuk_suara("Buka 09.00–16.30 WIB, tiket Rp25.000. Keris abad ke-19!")
    teks = " ".join(p for p, _ in potong)
    assert "sembilan sampai enam belas tiga puluh waktu indonesia barat" in teks
    assert "dua puluh lima ribu rupiah" in teks and "kesembilan belas" in teks
    assert not any(c.isdigit() or c in ".,!" for c in teks)
    assert [j for _, j in potong] == [0.15, 0.35, 0.35]


def test_wer_angka_dan_tanda_baca_disamakan():
    assert wer(rapikan("36 dari 116, pesaing."), rapikan("tiga puluh enam dari seratus enam belas pesaing")) == (0, 8)
    assert wer(["a", "b", "c"], ["a", "c", "d"]) == (2, 3)


def test_rekaman_rusak_ditolak():
    from tara.suara import Pendengar
    p = Pendengar.__new__(Pendengar)
    with pytest.raises(SuaraTidakSah):
        p.dengar(b"")


def test_soal_rekam_dan_nama_koleksi():
    from tara.suara import nama_tertangkap, soal_rekam
    s, s1 = soal_rekam(), soal_rekam(1)
    assert len(s) == 22 and len({x["id"] for x in s}) == 22
    assert not {x["id"] for x in s} & {x["id"] for x in s1}  # putaran ujian tidak memakai soal putaran pilih
    assert nama_tertangkap("Apa itu ondel-ondel dan keris?", "apa itu ondel ondel dan kris") == (1, 2)


def test_rekam_hanya_dari_laptop_sendiri():
    from fastapi.testclient import TestClient
    from tara.server import app
    k = TestClient(app)  # tanpa "with": model tidak dimuat; host klien "testclient", bukan localhost
    assert k.get("/api/rekam").status_code == 403
    assert k.post("/api/rekam/keris-01", content=b"x").status_code == 403
