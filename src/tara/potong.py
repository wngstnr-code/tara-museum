"""Potong data/bersih + data/museum.json menjadi data/potongan.json."""
import json
import re
from pathlib import Path

AKAR = Path(__file__).resolve().parents[2]
MAKS = 700


def potong(teks: str, maks: int = MAKS) -> list[str]:
    """Gabungkan kalimat utuh sampai sekitar maks huruf; kalimat tidak dipotong."""
    hasil, kini = [], ""
    for kalimat in re.split(r"(?<=[.!?])\s+|\n+", teks):
        kalimat = kalimat.strip()
        if not kalimat:
            continue
        if kini and len(kini) + len(kalimat) + 1 > maks:
            hasil.append(kini)
            kini = kalimat
        else:
            kini = f"{kini} {kalimat}".strip()
    if kini:
        hasil.append(kini)
    return hasil


def buat() -> list[dict]:
    berkas = sorted((AKAR / "data" / "bersih").glob("*.json")) + [AKAR / "data" / "museum.json"]
    hasil = []
    for b in berkas:
        dok = json.loads(b.read_text())
        for i, bagian in enumerate(dok["bagian"]):
            for j, teks in enumerate(potong(bagian["teks"])):
                hasil.append({"id": f"{dok['id']}-{i}-{j}", "dokumen": dok["id"], "benda": dok["benda"],
                              "judul": dok["judul"], "bagian": bagian["judul"], "teks": teks,
                              "sumber": dok["sumber"], "lisensi": dok["lisensi"]})
    return hasil


if __name__ == "__main__":
    p = buat()
    (AKAR / "data" / "potongan.json").write_text(json.dumps(p, ensure_ascii=False, indent=1))
    print(len(p), "potongan")
