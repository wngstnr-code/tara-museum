import json

from tara.penjawab import TIDAK_TAHU, Berantai, Berlomba, LayananGagal, jawab, kueri


class Pencari:
    def cari(self, q, n):
        return [{"judul": "Angklung", "bagian": "Ringkasan", "sumber": "https://x", "lisensi": "CC", "teks": "Dari bambu."}]


def llm(**d):
    return lambda p, i: json.dumps(d)


def test_jawaban_dengan_sumber():
    h = jawab("bahan?", [], Pencari(), llm(ada_jawaban=True, jawaban="Bambu.", sumber=[1]))
    assert h["mode"] == "ai" and h["sumber"][0]["no"] == 1


def test_menolak_bila_tak_ada_atau_tanpa_sumber():
    for d in ({"ada_jawaban": False, "jawaban": "", "sumber": []}, {"ada_jawaban": True, "jawaban": "X", "sumber": [9]}):
        assert jawab("x", [], Pencari(), llm(**d))["jawaban"] == TIDAK_TAHU


def test_kutipan_bila_layanan_gagal_atau_json_rusak():
    def mati(p, i): raise LayananGagal("status 429")
    for f in (mati, lambda p, i: "bukan json", lambda p, i: "[]"):
        assert jawab("x", [], Pencari(), f)["mode"] == "kutipan"


def test_pertanyaan_lanjutan():
    assert kueri("itu dibuat dari apa?", ["angklung apa?"]) == "angklung apa? itu dibuat dari apa?"
    assert kueri("gong dari apa?", ["angklung apa?"]) == "gong dari apa?"


def test_salam_dihapus():
    from tara.penjawab import tanpa_salam
    assert tanpa_salam("Halo! Gong itu besar.") == "Gong itu besar."
    assert tanpa_salam("Halo, pengunjung museum! Ya.") == "Ya."
    assert tanpa_salam("Gong itu besar.") == "Gong itu besar."
    assert tanpa_salam("Halo, saya Tara. Ondel-ondel dari bambu.", "ondel dibuat dari apa") == "Ondel-ondel dari bambu."
    assert tanpa_salam("Saya Tara, pemandu museum virtual. Ondel-ondel boneka.", "hai apa itu ondel") == "Ondel-ondel boneka."
    assert tanpa_salam("Aku Tara, pemandu virtual museum ini.", "kamu siapa") == "Aku Tara, pemandu virtual museum ini."


def test_hanya_bagian_terpilih():
    from tara.bersihkan import bersihkan
    h, _ = bersihkan("suku_sunda", "Awal " * 20 + "\n== Lain ==\n" + "x " * 40 + "\n== Seni teater ==\n" + "y " * 40)
    assert [b["judul"] for b in h] == ["Seni teater"]


def test_menolak_walau_kolom_lain_kosong():
    for d in ({"ada_jawaban": False}, {"ada_jawaban": False, "jawaban": None, "sumber": None}):
        assert jawab("x", [], Pencari(), llm(**d))["mode"] == "tidak_tahu"


def test_berantai_pindah_ke_cadangan():
    class Mati:
        nama = "a"
        def __call__(self, p, i): raise LayananGagal("status 429")
    class Hidup:
        nama = "b"
        def __call__(self, p, i): return "oke"
    assert Berantai(Mati(), Hidup())("p", "i") == "oke"
    try:
        Berantai(Mati(), Mati())("p", "i")
        assert False
    except LayananGagal as e:
        assert "a: status 429" in str(e)


def test_berlomba_pakai_yang_tercepat_dan_lewati_yang_gagal():
    import time as t
    class Lambat:
        nama = "lambat"
        def __call__(self, p, i): t.sleep(0.5); return "lambat"
    class Cepat:
        nama = "cepat"
        def __call__(self, p, i): return "cepat"
    class Mati:
        nama = "mati"
        def __call__(self, p, i): raise LayananGagal("status 429")
    b = Berlomba(Lambat(), Cepat())
    assert b("p", "i") == "cepat" and b.pemenang == "cepat"
    assert Berlomba(Mati(), Lambat())("p", "i") == "lambat"
    try:
        Berlomba(Mati(), Mati())("p", "i")
        assert False
    except LayananGagal as e:
        assert "mati: status 429" in str(e)
