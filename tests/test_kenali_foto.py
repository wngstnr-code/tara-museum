import io

import pytest
from PIL import Image

from tara.foto import BERKAS_MODEL, bagi, daftar
from tara.kenali_foto import UKURAN_MAKS, FotoTidakSah, buka


def png(w=50, h=40) -> bytes:
    b = io.BytesIO()
    Image.new("RGB", (w, h), "red").save(b, "PNG")
    return b.getvalue()


def test_foto_sah_dibuka_sebagai_rgb():
    im = buka(png())
    assert im.mode == "RGB" and im.size == (50, 40)


@pytest.mark.parametrize("data", [b"", b"bukan gambar", b"x" * (UKURAN_MAKS + 1)])
def test_berkas_bukan_foto_ditolak(data):
    with pytest.raises(FotoTidakSah):
        buka(data)


def test_format_lain_ditolak():
    b = io.BytesIO()
    Image.new("RGB", (10, 10)).save(b, "BMP")
    with pytest.raises(FotoTidakSah):
        buka(b.getvalue())


@pytest.mark.skipif(not BERKAS_MODEL.exists(), reason="model foto belum dilatih")
def test_aplikasi_sama_dengan_pelatihan():
    """Jalur aplikasi (bytes -> buka -> vektor) harus memberi tebakan yang sama dengan vektor saat pelatihan."""
    import numpy as np
    from tara.cari import AKAR
    from tara.foto import fitur
    from tara.kenali_foto import PengenalFoto
    p = PengenalFoto()
    latih = bagi(daftar())["latih"]
    contoh = [f for b in sorted({f["benda"] for f in latih}) for f in [x for x in latih if x["benda"] == b][:1]]
    from tara.foto import KELAS, prob_koleksi
    harap = prob_koleksi(p.model, fitur("dinov2-small", contoh))
    for f, h0 in zip(contoh, harap):
        h = p.kenali((AKAR / f["berkas"]).read_bytes())
        assert h["kandidat"][0]["benda"] == KELAS[np.argmax(h0)]
        assert abs(h["kandidat"][0]["yakin"] - round(float(h0.max()), 2)) <= 0.01
        assert h["kenal"] == (h["yakin"] >= p.batas)
        harap_tingkat = "yakin" if h["yakin"] >= p.batas else "ragu" if h["yakin"] >= p.batas_ragu else "tidak_kenal"
        assert h["tingkat"] == harap_tingkat and p.batas_ragu <= p.batas
