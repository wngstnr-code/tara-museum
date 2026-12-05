"""Pakai: uv run python -m tara.inventaris ambil | ringkas"""
import argparse
import json
from pathlib import Path

from tara.commons import ambil_kategori
from tara.saring import buang_kembar, layak, ringkas

AKAR = Path(__file__).resolve().parents[2]
MENTAH = AKAR / "data" / "mentah"


def daftar_benda() -> dict:
    return json.loads((AKAR / "data" / "benda.json").read_text())


def ambil() -> None:
    MENTAH.mkdir(parents=True, exist_ok=True)
    for nama, kategori in daftar_benda().items():
        tujuan = MENTAH / f"{nama}.json"
        if tujuan.exists():
            print(f"{nama}: sudah ada, dilewati")
            continue
        foto = [f for k in kategori for f in ambil_kategori(k)]
        tujuan.write_text(json.dumps(foto, ensure_ascii=False, indent=2))
        print(f"{nama}: {len(foto)} catatan")


def tampilkan() -> None:
    print(f"{'benda':<14}{'mentah':>8}{'layak':>8}{'pengunggah':>12}{'terbesar':>10}")
    for nama in daftar_benda():
        berkas = MENTAH / f"{nama}.json"
        if not berkas.exists():
            print(f"{nama:<14} belum diambil")
            continue
        foto = json.loads(berkas.read_text())
        r = ringkas(buang_kembar([f for f in foto if layak(f)]))
        print(f"{nama:<14}{len(foto):>8}{r['foto']:>8}{r['pengunggah']:>12}{r['porsi_terbesar']:>10.0%}")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("perintah", choices=["ambil", "ringkas"])
    {"ambil": ambil, "ringkas": tampilkan}[p.parse_args().perintah]()
