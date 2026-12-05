"""Uji chat: uv run python -m tara.uji_chat data/soal_chat_baru.json [gemini|glm|glm+gemini (berurutan)|glm,gemini (bersamaan)]"""
import json
import sys
import time
from pathlib import Path

from tara.cari import AKAR, Pencari
from tara.maksud import Pengenal
from tara.pantau import Pekerjaan
from tara.penjawab import GLM, Berantai, Berlomba, Gemini, jawab

LAYANAN = {"gemini": Gemini, "glm": GLM}

if __name__ == "__main__":
    berkas = Path(sys.argv[1])
    kasus = json.loads(berkas.read_text())
    pilihan = sys.argv[2] if len(sys.argv) > 2 else "gemini"
    g = (Berlomba(*(LAYANAN[n]() for n in pilihan.split(","))) if "," in pilihan
         else Berantai(*(LAYANAN[n]() for n in pilihan.split("+"))))
    kerja = Pekerjaan(f"Menguji chat ({pilihan}): {berkas.stem}", len(kasus))
    try:
        p, hasil = Pencari(), []
        pg = Pengenal(p.makna.model)
        for s in kasus:
            q = s["pertanyaan"]
            kerja.sedang(f"Bertanya: {q}")
            t = time.time()
            g.pemenang = None
            h = jawab(q, s.get("riwayat", []), p, g, pg)
            d = time.time() - t
            hasil.append({**s, "detik": round(d, 1), "layanan": getattr(g, "pemenang", None), **h})
            kerja.catat(q, h["jawaban"], h["mode"], d)
            print(f"{s['jenis']:<9} {h['mode']:<10} {d:4.1f}s | {q} | {h['jawaban']} | {s['bukti']} {h.get('alasan', '')} [{getattr(g, 'pemenang', '')}]", flush=True)
            time.sleep(2)
    except BaseException as e:
        kerja.selesai("gagal", type(e).__name__)
        raise
    (AKAR / "data" / f"hasil_{berkas.stem}_{pilihan.replace('+', '_').replace(',', '_lomba_')}.json").write_text(json.dumps(hasil, ensure_ascii=False, indent=1))
    w = sorted(x["detik"] for x in hasil)
    ringkas = f"Waktu tengah {w[len(w) // 2]} detik, terlama {w[-1]} detik. Kebenaran masih perlu diperiksa."
    kerja.selesai(ringkas=ringkas)
    print(len(hasil), ringkas)
