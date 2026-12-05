"""Bandingkan model, ukuran potongan, dan penyusun ulang. HANYA soal latihan."""
import json
import time

import numpy as np
from sentence_transformers import CrossEncoder, SentenceTransformer

import tara.potong as pt
from tara.cari import AKAR, CariKata, Gabungan, isi

SOAL = [s for f in sorted((AKAR / "data" / "soal").glob("*.json")) for s in json.loads(f.read_text())
        if s["pembagian"] == "latihan" and s["potongan"]]


def peringkat(urut, benar):
    return next((i + 1 for i, x in enumerate(urut) if x in benar), 999)


def lapor(nama, r, ms):
    r = np.array(r)
    print(f"{nama:<40} top1={(r <= 1).sum()} top3={(r <= 3).sum()} top5={(r <= 5).sum()} "
          f"top20={(r <= 20).sum()} MRR={np.mean(1 / r):.3f} {ms:.0f}ms/soal", flush=True)


rr = CrossEncoder("cross-encoder/mmarco-mMiniLMv2-L12-H384-v1", max_length=512)
for model in ("intfloat/multilingual-e5-small", "intfloat/multilingual-e5-base"):
    m = SentenceTransformer(model)
    for maks in (350, 700, 1000):
        pt.potong.__defaults__ = (maks,)
        P = pt.buat()
        benar = []
        for s in SOAL:
            asal = {x.rsplit("-", 1)[0] for x in s["potongan"]}
            benar.append({i for i, p in enumerate(P) if p["id"].rsplit("-", 1)[0] in asal
                          and any(b in p["teks"] for b in s["bukti"])})
        teks = [isi(p) for p in P]
        V = m.encode([f"passage: {t}" for t in teks], normalize_embeddings=True, batch_size=16)
        kata = CariKata(teks)
        t0 = time.time()
        sk = [V @ m.encode(f"query: {s['pertanyaan']}", normalize_embeddings=True) for s in SOAL]
        ms = (time.time() - t0) / len(SOAL) * 1000
        lbl = f"{model[-5:]} maks={maks} n={len(P)} kosong={sum(not b for b in benar)}"
        lapor(lbl, [peringkat(np.argsort(-x), b) for x, b in zip(sk, benar)], ms)

        class C:
            def __init__(self, v): self.v = v
            def skor(self, _): return self.v
        gab = [Gabungan(C(x), kata).skor(s["pertanyaan"]) for x, s in zip(sk, SOAL)]
        lapor(lbl + " +kata", [peringkat(np.argsort(-x), b) for x, b in zip(gab, benar)], ms)
        for nm, dasar in (("makna", sk), ("gab", gab)):
            t0, r = time.time(), []
            for s, x, b in zip(SOAL, dasar, benar):
                top = np.argsort(-x)[:20]
                z = rr.predict([(s["pertanyaan"], teks[i]) for i in top], show_progress_bar=False)
                r.append(peringkat(top[np.argsort(-z)], b))
            lapor(lbl + f" rerank({nm})", r, ms + (time.time() - t0) / len(SOAL) * 1000)
