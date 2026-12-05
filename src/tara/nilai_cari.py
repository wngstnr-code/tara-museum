"""Nilai pencarian. Bawaan hanya soal latihan; ujian dipakai sekali di akhir."""
import json
import sys
from collections import defaultdict

import numpy as np

from tara.cari import AKAR, CariKata, CariMakna, Gabungan, Pencari, isi, muat

BAGIAN = "ujian" if "--ujian" in sys.argv else "latihan"

if __name__ == "__main__":
    pot = muat()
    ids = [p["id"] for p in pot]
    soal = [s for f in sorted((AKAR / "data" / "soal").glob("*.json")) for s in json.loads(f.read_text())
            if s["pembagian"] == BAGIAN and s["potongan"]]
    teks = [isi(p) for p in pot]
    k, m = CariKata(teks), CariMakna(teks)
    for nama, c in {"kata": k, "makna": m, "gabungan": Gabungan(k, m), "pilihan": Pencari(pot)}.items():
        rank, gagal, gaya = [], [], defaultdict(list)
        if BAGIAN == "ujian" and nama != "pilihan":
            continue
        for s in soal:
            urut = [ids[i] for i in np.argsort(-c.skor(s["pertanyaan"]), kind="stable")]
            r = min(urut.index(p) for p in s["potongan"]) + 1
            rank.append(r)
            gaya[s["gaya"]].append(r <= 3)
            gaya["benda:" + s["benda"]].append(r <= 3)
            gaya["asal:" + ("manusia" if s["id"].startswith("manusia") else "AI")].append(r <= 3)
            if r > 3:
                gagal.append(f"{s['id']}({r})")
        r = np.array(rank)
        print(f"{nama:<9} n={len(r)} top1={(r <= 1).sum()} top3={(r <= 3).sum()} top5={(r <= 5).sum()} MRR={np.mean(1 / r):.3f}",
              {g: f"{sum(v)}/{len(v)}" for g, v in sorted(gaya.items())})
        print("  gagal:", " ".join(gagal))
