"""Aturan memilih foto. Teori: docs/materi/02-menyaring-data.md"""
from collections import Counter

FORMAT = {"image/jpeg", "image/png"}
SISI_MINIMAL = 300


def layak(foto: dict) -> bool:
    """True jika format, ukuran, dan lisensi foto memenuhi syarat."""
    lisensi = foto["lisensi"].strip().lower()
    bagian = lisensi.replace("-", " ").split()
    boleh = lisensi in {"cc0", "public domain"} or bagian[:2] == ["cc", "by"]
    return (
        foto["mime"] in FORMAT
        and min(foto["lebar"], foto["tinggi"]) >= SISI_MINIMAL
        and boleh
        and not {"nc", "nd"} & set(bagian)
    )


def buang_kembar(daftar: list[dict]) -> list[dict]:
    """Sisakan foto pertama untuk setiap sha1 (hanya file yang persis sama)."""
    terlihat = set()
    hasil = []
    for foto in daftar:
        if foto["sha1"] not in terlihat:
            terlihat.add(foto["sha1"])
            hasil.append(foto)
    return hasil


def ringkas(daftar: list[dict]) -> dict:
    """Hitung jumlah foto, pengunggah, dan porsi pengunggah terbanyak."""
    hitung = Counter(f["pengunggah"] for f in daftar)
    return {
        "foto": len(daftar),
        "pengunggah": len(hitung),
        "porsi_terbesar": max(hitung.values()) / len(daftar) if daftar else 0.0,
    }
