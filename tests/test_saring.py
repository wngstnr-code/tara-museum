import pytest

from tara.saring import buang_kembar, layak, ringkas


def foto(**ubah):
    return {"mime": "image/jpeg", "lebar": 800, "tinggi": 600,
            "lisensi": "CC BY-SA 4.0", "sha1": "a", "pengunggah": "x", **ubah}


@pytest.mark.parametrize("lisensi", ["CC0", "Public domain", "CC BY 2.0", "cc by-sa 3.0"])
def test_lisensi_diterima(lisensi):
    assert layak(foto(lisensi=lisensi)) is True


@pytest.mark.parametrize("lisensi", ["", "GFDL", "CC BY-NC 4.0", "CC BY-ND 4.0", "CC BY-NC-SA 2.0"])
def test_lisensi_ditolak(lisensi):
    assert layak(foto(lisensi=lisensi)) is False


@pytest.mark.parametrize("ubah,harapan", [
    ({"mime": "image/png"}, True), ({"mime": "image/svg+xml"}, False),
    ({"tinggi": 300}, True), ({"tinggi": 299}, False), ({"lebar": 299}, False),
])
def test_format_dan_ukuran(ubah, harapan):
    assert layak(foto(**ubah)) is harapan


def test_buang_kembar():
    a, b, c = foto(judul="1"), foto(sha1="b", judul="2"), foto(judul="3")
    assert buang_kembar([a, b, c]) == [a, b]
    assert buang_kembar([]) == []


def test_ringkas():
    hasil = ringkas([foto(), foto(), foto(), foto(pengunggah="y")])
    assert hasil == {"foto": 4, "pengunggah": 2, "porsi_terbesar": 0.75}


def test_ringkas_kosong():
    assert ringkas([]) == {"foto": 0, "pengunggah": 0, "porsi_terbesar": 0.0}
