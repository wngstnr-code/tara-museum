"""Pakai: uv run python -m tara.periksa_soal data/soal/keris.json ..."""
import json
import sys
from collections import Counter
from pathlib import Path

AKAR = Path(__file__).resolve().parents[2]
GAYA = {"rapi", "santai", "salah_ketik", "kata_beda"}
KUNCI = {"id", "benda", "pembagian", "gaya", "fakta", "pertanyaan", "bukti", "potongan"}


def periksa(soal: list[dict], potongan: dict[str, str]) -> list[str]:
    salah = []
    letak: dict[tuple, str] = {}
    for s in soal:
        n = s.get("id", "?")
        if set(s) != KUNCI:
            salah.append(f"{n}: kunci harus {sorted(KUNCI)}")
            continue
        if s["gaya"] not in GAYA or s["pembagian"] not in {"latihan", "ujian"}:
            salah.append(f"{n}: gaya/pembagian salah")
        if s["benda"] == "tanpa_jawaban":
            if s["bukti"] or s["potongan"]:
                salah.append(f"{n}: soal tanpa jawaban tidak boleh punya bukti")
        elif not s["potongan"] or not s["bukti"]:
            salah.append(f"{n}: bukti/potongan kosong")
        for pid in s["potongan"]:
            if pid not in potongan:
                salah.append(f"{n}: potongan {pid} tidak ada")
            elif not any(b in potongan[pid] for b in s["bukti"]):
                salah.append(f"{n}: tidak ada bukti persis di {pid}")
        k = (s["benda"], s["fakta"])
        if letak.setdefault(k, s["pembagian"]) != s["pembagian"]:
            salah.append(f"{n}: fakta {s['fakta']} bocor antar pembagian")
    for bidang in ("id", "pertanyaan"):
        for v, c in Counter(s.get(bidang) for s in soal).items():
            if c > 1:
                salah.append(f"{bidang} ganda: {v}")
    for v, c in Counter((s.get("benda"), s.get("fakta")) for s in soal).items():
        if c > 1:
            salah.append(f"fakta ganda: {v}")
    return salah


if __name__ == "__main__":
    potongan = {p["id"]: p["teks"] for p in json.loads((AKAR / "data" / "potongan.json").read_text())}
    soal = [s for f in sys.argv[1:] for s in json.loads(Path(f).read_text())]
    salah = periksa(soal, potongan)
    print("\n".join(salah) or "SEMUA BENAR")
    print(len(soal), Counter((s["benda"], s["pembagian"]) for s in soal), Counter(s["gaya"] for s in soal))
    sys.exit(bool(salah))
