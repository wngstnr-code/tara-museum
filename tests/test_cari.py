import numpy as np

from tara.cari import CariKata, Gabungan


def test_kata_menemukan_dokumen():
    c = CariKata(["angklung dari bambu", "keris dari besi", "museum tutup senin"])
    assert np.argmax(c.skor("tutup hari apa")) == 2


def test_kata_tak_dikenal_bernilai_nol():
    assert not CariKata(["satu dua"]).skor("tiga").any()


def test_gabungan_mengangkat_yang_disepakati():
    class Tetap:
        def __init__(self, s): self.s = np.array(s)
        def skor(self, _): return self.s
    g = Gabungan(Tetap([3, 2, 1]), Tetap([3, 1, 2]))
    assert np.argmax(g.skor("")) == 0
