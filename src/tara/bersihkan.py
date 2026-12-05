"""Bersihkan data/dokumen menjadi data/bersih. Dokumen asli tidak diubah."""
import json
import re
from pathlib import Path

AKAR = Path(__file__).resolve().parents[2]
BUANG_BAGIAN = {
    "referensi", "referensi/catatan kaki", "pranala luar", "lihat pula", "galeri", "catatan",
    "catatan kaki", "daftar pustaka", "bacaan lanjutan", "rujukan", "daftar gong",
}
# Klaim meragukan, spekulatif, atau menyudutkan suatu kelompok. Ditahan sampai ada sumber lebih kuat.
TAHAN_BAGIAN = {
    ("ondel_ondel", "Asal-usul"), ("ondel_ondel", "Ondel-ondel di daerah lain"),
    ("barong", "Barongan di Indonesia"), ("barong_bali", "Sejarah"), ("rangda", "Mitos"),
    ("asep_sunandar", "Kehidupan Pribadi"), ("daeng_soetigna", "Keluarga"),
    ("daeng_soetigna", "Masa Kanak-kanak"), ("mandau", "Bahan baku dan harga"),
}
# Dokumen luas: hanya bagian ini yang dipakai.
HANYA_BAGIAN = {"suku_sunda": {"Seni teater"}, "parang": {"Ringkasan"}}
TAHAN_PARAGRAF = {
    "mandau": ["Suku Dayak dengan senjata Mandau"], "keris": ["Mlungker-mlungker"],
    "wayang_kulit": ["Ma Hyang"], "kendang": ["reggea"], "angklung": ["nada pecah"], "tari_rencong": ["Pranala luar", "acehprov"],
}


def rapikan(teks: str) -> str:
    teks = re.sub(r"\[\d+\]", "", teks)
    teks = re.sub(r"\([^()]*(?:Aksara|translit\.|pengucapan)[^()]*\)", "", teks)
    teks = re.sub(r"[ \t]+", " ", teks)
    return re.sub(r" +([.,])", r"\1", teks).strip()


def bersihkan(nama: str, teks: str) -> tuple[list[dict], int]:
    potong = re.split(r"\n==+ *(.*?) *==+\n", "\n" + teks + "\n")
    pasangan = [("Ringkasan", potong[0]), *zip(potong[1::2], potong[2::2])]
    hasil, ditahan = [], 0
    for judul, isi in pasangan:
        if judul.lower() in BUANG_BAGIAN:
            continue
        if nama in HANYA_BAGIAN and judul not in HANYA_BAGIAN[nama]:
            continue
        if (nama, judul) in TAHAN_BAGIAN:
            ditahan += 1
            continue
        baik = []
        for p in isi.split("\n"):
            if any(f in p for f in TAHAN_PARAGRAF.get(nama, [])):
                ditahan += 1
            elif rapikan(p):
                baik.append(rapikan(p))
        if baik and len(" ".join(baik)) >= 40:
            hasil.append({"judul": judul, "teks": "\n".join(baik)})
    return hasil, ditahan


RINGKASAN = json.loads((AKAR / "data" / "ringkasan.json").read_text())


def utama() -> None:
    tujuan = AKAR / "data" / "bersih"
    tujuan.mkdir(exist_ok=True)
    for berkas in sorted((AKAR / "data" / "dokumen").glob("*.json")):
        dok = json.loads(berkas.read_text())
        teks = dok.pop("teks")
        if dok["bahasa"] == "en":
            bagian, ditahan = RINGKASAN[dok["id"]], 0
        else:
            bagian, ditahan = bersihkan(dok["id"], teks)
        dok["bagian"] = bagian
        dok["perubahan"] = ("Diterjemahkan dan diringkas." if dok["bahasa"] == "en"
                            else "Dirapikan; sebagian isi dihapus.")
        (tujuan / berkas.name).write_text(json.dumps(dok, ensure_ascii=False, indent=2))
        print(f"{dok['id']:<14}{len(bagian):>4} bagian{sum(len(b['teks']) for b in bagian):>8} huruf{ditahan:>4} ditahan")


if __name__ == "__main__":
    utama()
