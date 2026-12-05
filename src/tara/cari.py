"""Pencarian kata (BM25), makna (embedding), dan gabungan (RRF)."""
import json
import math
import re
from collections import Counter
from pathlib import Path

import numpy as np

AKAR = Path(__file__).resolve().parents[2]
MODEL = "intfloat/multilingual-e5-small"


def kata(teks: str) -> list[str]:
    return re.findall(r"\w+", teks.lower())


def isi(p: dict) -> str:
    return f"{p['judul']}. {p['bagian']}. {p['teks']}"


class CariKata:
    def __init__(self, teks: list[str], k1: float = 1.5, b: float = 0.75):
        self.dok = [Counter(kata(t)) for t in teks]
        self.panjang = np.array([sum(d.values()) for d in self.dok])
        self.rata, self.k1, self.b = self.panjang.mean(), k1, b
        df = Counter(w for d in self.dok for w in d)
        n = len(teks)
        self.idf = {w: math.log(1 + (n - c + 0.5) / (c + 0.5)) for w, c in df.items()}

    def skor(self, tanya: str) -> np.ndarray:
        hasil = np.zeros(len(self.dok))
        for w in kata(tanya):
            if w not in self.idf:
                continue
            tf = np.array([d[w] for d in self.dok])
            hasil += self.idf[w] * tf * (self.k1 + 1) / (
                tf + self.k1 * (1 - self.b + self.b * self.panjang / self.rata))
        return hasil


class CariMakna:
    def __init__(self, teks: list[str]):
        from sentence_transformers import SentenceTransformer
        self.model = SentenceTransformer(MODEL)
        self.vektor = self.model.encode([f"passage: {t}" for t in teks], normalize_embeddings=True)

    def skor(self, tanya: str) -> np.ndarray:
        return self.vektor @ self.model.encode(f"query: {tanya}", normalize_embeddings=True)


class Gabungan:
    """Reciprocal Rank Fusion: menggabungkan urutan, bukan skor mentah."""

    def __init__(self, *cari, k: int = 60):
        self.cari, self.k = cari, k

    def skor(self, tanya: str) -> np.ndarray:
        total = 0
        for c in self.cari:
            urut = np.argsort(-c.skor(tanya), kind="stable")
            peringkat = np.empty(len(urut))
            peringkat[urut] = np.arange(1, len(urut) + 1)
            total = total + 1 / (self.k + peringkat)
        return total


def muat() -> list[dict]:
    return json.loads((AKAR / "data" / "potongan.json").read_text())


PEMERIKSA = "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1"


class Pencari:
    """Pilihan akhir: 20 hasil makna teratas, lalu diurutkan ulang."""

    def __init__(self, potongan: list[dict] | None = None, calon: int = 20):
        from sentence_transformers import CrossEncoder
        self.potongan = potongan if potongan is not None else muat()
        self.teks = [isi(p) for p in self.potongan]
        self.makna = CariMakna(self.teks)
        self.pemeriksa = CrossEncoder(PEMERIKSA, max_length=512)
        self.calon = calon

    def skor(self, tanya: str, awalan: str | None = None) -> np.ndarray:
        """Skor pemeriksa untuk calon teratas; selain itu minus tak hingga.
        Jika `awalan` diisi, hanya potongan yang id-nya berawalan itu yang dicari.

        Hasil pertama pencarian makna dijamin masuk 3 teratas, karena pemeriksa
        sering keliru pada pertanyaan sangat pendek.
        """
        makna = self.makna.skor(tanya)
        if awalan:
            makna = np.where([p["id"].startswith(awalan) for p in self.potongan], makna, -np.inf)
        atas = [i for i in np.argsort(-makna, kind="stable")[:self.calon] if np.isfinite(makna[i])]
        atas = np.array(atas, dtype=int)
        hasil = np.full(len(self.teks), -np.inf)
        hasil[atas] = self.pemeriksa.predict([(tanya, self.teks[i]) for i in atas], show_progress_bar=False)
        if len(atas) > 3:
            ketiga = np.sort(hasil[atas])[-3]
            if hasil[atas[0]] < ketiga:
                hasil[atas[0]] = np.nextafter(np.float64(ketiga), np.inf)
        return hasil

    def cari(self, tanya: str, n: int = 3, awalan: str | None = None) -> list[dict]:
        skor = self.skor(tanya, awalan)
        urut = np.argsort(-skor, kind="stable")[:min(n, self.calon)]
        return [{**self.potongan[i], "skor": float(skor[i])} for i in urut if np.isfinite(skor[i])]
