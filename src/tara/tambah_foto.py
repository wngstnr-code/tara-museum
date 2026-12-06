"""Gelombang 2: tambah foto dari pencarian teks Commons (pengunggah baru saja).

uv run python -m tara.tambah_foto catat    # cari catatan foto -> data/mentah/cari_<benda>.json
uv run python -m tara.tambah_foto unduh    # unduh -> data/foto/<benda>/, daftar di data/foto/daftar_2.json
"""
import json
import random
import sys
import time
from collections import defaultdict

import httpx

from tara.cari import AKAR
from tara.commons import _panggil
from tara.pantau import Pekerjaan
from tara.saring import buang_kembar, layak
from tara.unduh_foto import AGEN, JEDA, alamat_kecil

MENTAH = AKAR / "data" / "mentah"
FOLDER = AKAR / "data" / "foto"
KATA = {
    "keris": ["keris", "kris dagger"], "rencong": ["rencong", "rentjong"], "mandau": ["mandau"],
    "angklung": ["angklung"], "gong": ["gong gamelan", "gong ageng"], "wayang_kulit": ["wayang kulit"],
    "wayang_golek": ["wayang golek"], "barong": ["barong bali", "barong dance"], "ondel_ondel": ["ondel-ondel"],
    "kendang": ["kendang"],
    # benda lain baru untuk ujian "tidak kenal"
    "kujang": ["kujang"], "tifa": ["tifa papua", "tifa drum"], "kolintang": ["kolintang"], "noken": ["noken"],
}
LEMAH = {"rencong", "mandau", "wayang_golek", "ondel_ondel"}
TARGET = {**{b: 30 for b in KATA}, **{b: 90 for b in LEMAH}}
PER_PENGUNGGAH = 4
MAKS_HASIL = 500


def cari(q: str) -> list[dict]:
    params = {"action": "query", "generator": "search", "gsrsearch": f"{q} filetype:bitmap", "gsrnamespace": 6,
              "gsrlimit": 50, "prop": "imageinfo", "iiprop": "url|sha1|mime|size|user|extmetadata",
              "iiextmetadatafilter": "LicenseShortName|LicenseUrl|Artist"}
    hasil, lanjut = [], {}
    while len(hasil) < MAKS_HASIL:
        d = _panggil({**params, **lanjut})
        for h in d.get("query", {}).get("pages", {}).values():
            if not h.get("imageinfo"):
                continue
            i, meta = h["imageinfo"][0], h["imageinfo"][0].get("extmetadata", {})
            hasil.append({"judul": h["title"], "url": i["url"], "halaman": i["descriptionurl"], "sha1": i["sha1"],
                          "mime": i["mime"], "lebar": i["width"], "tinggi": i["height"], "pengunggah": i.get("user", ""),
                          "lisensi": meta.get("LicenseShortName", {}).get("value", ""),
                          "url_lisensi": meta.get("LicenseUrl", {}).get("value", "")})
        lanjut = d.get("continue", {})
        if not lanjut:
            break
    return hasil


def lama() -> tuple[set, dict]:
    """sha1 yang sudah ada di mana pun, dan pengunggah lama per benda."""
    d = json.loads((FOLDER / "daftar.json").read_text())
    pengunggah = defaultdict(set)
    for f in d:
        pengunggah[f["benda"]].add(f["pengunggah"])
    sha = {f["sha1"] for f in d}
    for p in MENTAH.glob("*.json"):
        if not p.name.startswith("cari_"):
            sha |= {f["sha1"] for f in json.loads(p.read_text())}
    # foto yang muncul di pencarian lebih dari satu benda dianggap ambigu
    hitung = defaultdict(int)
    for b in KATA:
        for h in {f["sha1"] for f in json.loads((MENTAH / f"cari_{b}.json").read_text())}:
            hitung[h] += 1
    return sha | {h for h, n in hitung.items() if n > 1}, pengunggah


def pilih(benda: str, sha_lama: set, pengunggah_lama: set) -> list[dict]:
    semua = buang_kembar([f for f in json.loads((MENTAH / f"cari_{benda}.json").read_text())
                          if layak(f) and f["sha1"] not in sha_lama and f["pengunggah"] not in pengunggah_lama])
    random.Random("g2" + benda).shuffle(semua)
    per, hasil = defaultdict(int), []
    for f in semua:
        if per[f["pengunggah"]] < PER_PENGUNGGAH and len(hasil) < TARGET[benda]:
            per[f["pengunggah"]] += 1
            hasil.append(f)
    return hasil


if __name__ == "__main__":
    if sys.argv[1] == "catat":
        for b, kata in KATA.items():
            semua = buang_kembar([f for q in kata for f in cari(q)])
            (MENTAH / f"cari_{b}.json").write_text(json.dumps(semua, ensure_ascii=False, indent=1))
            print(b, len(semua), flush=True)
    else:
        sha_lama, peng_lama = lama()
        rencana = [(b, f) for b in KATA for f in pilih(b, sha_lama, peng_lama[b])]
        sudah = {f["sha1"] for _, f in rencana}
        assert len(sudah) == len(rencana), "foto sama muncul di dua benda"
        kerja = Pekerjaan("Gelombang 2: mengunduh foto tambahan", len(rencana))
        daftar, gagal = [], 0
        with httpx.Client(headers=AGEN, follow_redirects=True, timeout=30) as klien:
            for b, f in rencana:
                tujuan = FOLDER / b / f"{f['sha1']}.jpg"
                tujuan.parent.mkdir(parents=True, exist_ok=True)
                mulai = time.time()
                if not tujuan.exists():
                    r = None
                    for _ in range(3):
                        try:
                            r = klien.get(alamat_kecil(f))
                        except httpx.HTTPError:
                            time.sleep(5)
                            continue
                        if r.status_code == 429:
                            time.sleep(30)
                            continue
                        break
                    time.sleep(JEDA)
                    if r is None or r.status_code != 200 or not r.headers.get("content-type", "").startswith("image/"):
                        gagal += 1
                        kerja.catat(f["judul"][:60], "gagal", "gagal", time.time() - mulai)
                        continue
                    tujuan.write_bytes(r.content)
                    kerja.catat(f["judul"][:60], b, "ok", time.time() - mulai)
                daftar.append({"benda": b, "berkas": str(tujuan.relative_to(AKAR)), "koleksi": b in KATA and b not in
                               {"kujang", "tifa", "kolintang", "noken"}, "gelombang": 2,
                               **{k: f[k] for k in ("judul", "halaman", "sha1", "pengunggah", "lisensi", "url_lisensi")}})
        (FOLDER / "daftar_2.json").write_text(json.dumps(daftar, ensure_ascii=False, indent=1))
        kerja.selesai(ringkas=f"{len(daftar)} foto, {gagal} gagal")
        print({b: sum(f["benda"] == b for f in daftar) for b in KATA}, "gagal", gagal)
