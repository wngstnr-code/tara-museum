"""Mengenali foto benda koleksi dengan model yang dilatih di tara.foto. Foto diproses di server ini saja."""
import io
import pickle
from threading import Lock

import numpy as np
from PIL import Image, UnidentifiedImageError

from tara.foto import BERKAS_MODEL, KELAS, Penyandi, normal, prob_koleksi

NAMA = {"keris": "Keris", "rencong": "Rencong", "mandau": "Mandau", "angklung": "Angklung", "gong": "Gong",
        "wayang_kulit": "Wayang kulit", "wayang_golek": "Wayang golek", "barong": "Barong",
        "ondel_ondel": "Ondel-ondel", "kendang": "Kendang"}
UKURAN_MAKS = 8 * 1024 * 1024
PIKSEL_MAKS = 40_000_000


class FotoTidakSah(ValueError):
    pass


def buka(data: bytes) -> Image.Image:
    if not data or len(data) > UKURAN_MAKS:
        raise FotoTidakSah("Ukuran foto harus di bawah 8 MB.")
    try:
        im = Image.open(io.BytesIO(data))
        if im.format not in {"JPEG", "PNG", "WEBP"}:
            raise FotoTidakSah("Format foto harus JPG, PNG, atau WEBP.")
        if im.width * im.height > PIKSEL_MAKS:
            raise FotoTidakSah("Resolusi foto terlalu besar.")
        im.load()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as e:
        raise FotoTidakSah("Berkas ini bukan foto yang bisa dibaca.") from e
    im.thumbnail((1024, 1024))
    return im.convert("RGB")


class PengenalFoto:
    def __init__(self, berkas=BERKAS_MODEL):
        simpan = pickle.loads(berkas.read_bytes())
        self.model, self.batas, self.sandi = simpan["model"], simpan["batas"], Penyandi(simpan["nama"])
        self.batas_ragu = simpan.get("batas_ragu", self.batas)
        self.kunci = Lock()

    def kenali(self, data: bytes) -> dict:
        im = buka(data)
        with self.kunci:
            p = prob_koleksi(self.model, normal(self.sandi([im])))[0]
        urut = np.argsort(p)[::-1]
        kandidat = [{"benda": str(KELAS[i]), "nama": NAMA[KELAS[i]],
                     "yakin": round(float(p[i]), 2)} for i in urut[:3]]
        y = kandidat[0]["yakin"]
        tingkat = "yakin" if y >= self.batas else "ragu" if y >= self.batas_ragu else "tidak_kenal"
        kenal = tingkat == "yakin"
        return {"tingkat": tingkat, "kenal": kenal, "benda": kandidat[0]["benda"] if kenal else None,
                "nama": kandidat[0]["nama"] if kenal else None, "yakin": y,
                "batas": self.batas, "batas_ragu": self.batas_ragu, "kandidat": kandidat}
