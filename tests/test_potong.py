from tara.potong import buat, potong


def test_kalimat_utuh_dan_batas():
    assert potong("Satu dua. Tiga empat. Lima enam.", 20) == ["Satu dua.", "Tiga empat.", "Lima enam."]
    assert potong("Satu. Dua.", 20) == ["Satu. Dua."]


def test_id_unik_dan_ada_sumber():
    p = buat()
    assert len({x["id"] for x in p}) == len(p)
    assert all(x["teks"] and x["sumber"] for x in p)
