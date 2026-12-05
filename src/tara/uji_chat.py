"""Uji chat dengan Gemini: uv run python -m tara.uji_chat data/soal_chat_baru.json"""
import json
import sys
import time
from pathlib import Path

from tara.cari import AKAR, Pencari
from tara.pantau import Pekerjaan
from tara.penjawab import Gemini, jawab

if __name__ == "__main__":
    berkas = Path(sys.argv[1])
    kasus = json.loads(berkas.read_text())
    kerja = Pekerjaan(f"Menguji chat: {berkas.stem}", len(kasus))
    try:
        p, g, hasil = Pencari(), Gemini(), []
        for s in kasus:
            q = s["pertanyaan"]
            kerja.sedang(f"Bertanya: {q}")
            t = time.time()
            h = jawab(q, s.get("riwayat", []), p, g)
            d = time.time() - t
            hasil.append({**s, "detik": round(d, 1), **h})
            kerja.catat(q, h["jawaban"], h["mode"], d)
            print(f"{s['jenis']:<9} {h['mode']:<10} {d:4.1f}s | {q} | {h['jawaban']} | {s['bukti']} {h.get('alasan', '')}", flush=True)
            time.sleep(4)
    except BaseException as e:
        kerja.selesai("gagal", type(e).__name__)
        raise
    (AKAR / "data" / f"hasil_{berkas.stem}.json").write_text(json.dumps(hasil, ensure_ascii=False, indent=1))
    w = sorted(x["detik"] for x in hasil)
    ringkas = f"Waktu tengah {w[len(w) // 2]} detik, terlama {w[-1]} detik. Kebenaran masih perlu diperiksa."
    kerja.selesai(ringkas=ringkas)
    print(len(hasil), ringkas)
