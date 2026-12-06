"""Gelombang 3: foto dari Openverse (Flickr CC dll., tanpa Wikimedia), Europeana, dan The Met.

uv run python -m tara.tambah_museum catat   # catatan -> data/mentah/g3_<benda>.json
uv run python -m tara.tambah_museum unduh   # foto -> data/foto/<benda>/, daftar -> data/foto/daftar_3.json
Hanya lisensi yang boleh dipakai ulang dan diubah (CC0, PDM, CC BY, CC BY-SA).
"""
import hashlib
import json
import random
import sys
import time
from collections import defaultdict

import httpx

from tara.cari import AKAR
from tara.pantau import Pekerjaan
from tara.tambah_foto import KATA, LEMAH

MENTAH = AKAR / "data" / "mentah"
FOLDER = AKAR / "data" / "foto"
AGEN = {"User-Agent": "photo-inventory-script/0.1"}
LAIN_BARU = {"kujang", "tifa", "kolintang", "noken"}
KATA_MET = {"rencong": ["rencong"], "mandau": ["mandau"], "keris": ["keris", "kris"]}
TARGET = {**{b: 30 for b in KATA}, **{b: 80 for b in LEMAH}}
PER_SUMBER = 8  # maksimum foto per pengunggah/museum per benda
JEDA = 1.0


def openverse(k: httpx.Client, q: str) -> list[dict]:
    hasil = []
    for hal in (1, 2, 3, 4, 5):
        r = k.get("https://api.openverse.org/v1/images/", params={
            "q": q, "license_type": "commercial,modification", "excluded_source": "wikimedia",
            "page_size": 20, "page": hal})
        time.sleep(JEDA)
        if r.status_code != 200:
            break
        d = r.json()
        for x in d["results"]:
            hasil.append({"judul": x.get("title") or "", "gambar": x["thumbnail"], "halaman": x["foreign_landing_url"],
                          "pengunggah": f"openverse:{x.get('creator') or x['source']}",
                          "lisensi": f"CC {x['license'].upper()} {x.get('license_version') or ''}".strip(),
                          "url_lisensi": x.get("license_url", ""), "id": f"ov:{x['id']}"})
        if hal >= d.get("page_count", 0):
            break
    return hasil


def europeana(k: httpx.Client, q: str) -> list[dict]:
    r = k.get("https://api.europeana.eu/record/v2/search.json", params={
        "wskey": "api2demo", "query": q, "media": "true", "qf": "TYPE:IMAGE", "reusability": "open", "rows": 100})
    time.sleep(JEDA)
    if r.status_code != 200:
        return []
    hasil = []
    for x in r.json().get("items", []):
        hak = (x.get("rights") or [""])[0]
        if not x.get("edmPreview") or ("/nc" in hak or "/nd" in hak):
            continue
        hasil.append({"judul": (x.get("title") or [""])[0], "gambar": x["edmPreview"][0] + "&size=w400",
                      "halaman": x.get("guid", "").split("?")[0], "pengunggah": f"europeana:{(x.get('dataProvider') or ['?'])[0]}",
                      "lisensi": hak.rstrip("/").split("/licenses/")[-1].split("/mark/")[-1] or hak, "url_lisensi": hak,
                      "id": f"eu:{x['id']}"})
    return hasil


def met(k: httpx.Client, q: str) -> list[dict]:
    r = k.get("https://collectionapi.metmuseum.org/public/collection/v1.1/search",
              params={"q": q, "hasImages": "true", "limit": 60})
    time.sleep(JEDA)
    hasil = []
    for i in (r.json().get("objectIDs") or [])[:60]:
        o = k.get(f"https://collectionapi.metmuseum.org/public/collection/v1/objects/{i}").json()
        time.sleep(JEDA)
        if o.get("isPublicDomain") and o.get("primaryImageSmall"):
            hasil.append({"judul": o.get("title", ""), "gambar": o["primaryImageSmall"], "halaman": o.get("objectURL", ""),
                          "pengunggah": "met", "lisensi": "CC0",
                          "url_lisensi": "https://creativecommons.org/publicdomain/zero/1.0/", "id": f"met:{i}"})
    return hasil


def pilih(benda: str, dipakai: set) -> list[dict]:
    semua = [f for f in json.loads((MENTAH / f"g3_{benda}.json").read_text()) if f["id"] not in dipakai]
    random.Random("g3" + benda).shuffle(semua)
    per, hasil = defaultdict(int), []
    for f in semua:
        if per[f["pengunggah"]] < PER_SUMBER and len(hasil) < TARGET[benda]:
            per[f["pengunggah"]] += 1
            hasil.append(f)
    return hasil


if __name__ == "__main__":
    if sys.argv[1] == "catat":
        with httpx.Client(headers=AGEN, timeout=30, follow_redirects=True) as k:
            for b, kata in KATA.items():
                semua, lihat = [], set()
                for q in kata:
                    for f in openverse(k, q) + europeana(k, q):
                        if f["id"] not in lihat:
                            lihat.add(f["id"])
                            semua.append(f)
                for q in KATA_MET.get(b, []):
                    for f in met(k, q):
                        if f["id"] not in lihat:
                            lihat.add(f["id"])
                            semua.append(f)
                (MENTAH / f"g3_{b}.json").write_text(json.dumps(semua, ensure_ascii=False, indent=1))
                print(b, len(semua), flush=True)
    else:
        # id yang muncul di lebih dari satu benda dianggap ambigu
        hitung = defaultdict(int)
        for b in KATA:
            for i in {f["id"] for f in json.loads((MENTAH / f"g3_{b}.json").read_text())}:
                hitung[i] += 1
        ambigu = {i for i, n in hitung.items() if n > 1}
        rencana = [(b, f) for b in KATA for f in pilih(b, ambigu)]
        kerja = Pekerjaan("Gelombang 3: foto dari Openverse, Europeana, The Met", len(rencana))
        daftar, gagal, sha_lihat = [], 0, set()
        with httpx.Client(headers=AGEN, follow_redirects=True, timeout=30) as k:
            for b, f in rencana:
                mulai = time.time()
                try:
                    r = k.get(f["gambar"])
                except httpx.HTTPError:
                    r = None
                time.sleep(JEDA)
                if r is None or r.status_code != 200 or not r.headers.get("content-type", "").startswith("image/"):
                    gagal += 1
                    kerja.catat(f["judul"][:60], "gagal", "gagal", time.time() - mulai)
                    continue
                sha = hashlib.sha1(r.content).hexdigest()
                if sha in sha_lihat:
                    continue
                sha_lihat.add(sha)
                tujuan = FOLDER / b / f"{sha}.jpg"
                tujuan.parent.mkdir(parents=True, exist_ok=True)
                tujuan.write_bytes(r.content)
                kerja.catat(f["judul"][:60], b, "ok", time.time() - mulai)
                daftar.append({"benda": b, "berkas": str(tujuan.relative_to(AKAR)), "koleksi": b not in LAIN_BARU,
                               "gelombang": 3, "sha1": sha,
                               **{x: f[x] for x in ("judul", "halaman", "pengunggah", "lisensi", "url_lisensi", "id")}})
        (FOLDER / "daftar_3.json").write_text(json.dumps(daftar, ensure_ascii=False, indent=1))
        kerja.selesai(ringkas=f"{len(daftar)} foto, {gagal} gagal")
        print({b: sum(f["benda"] == b for f in daftar) for b in KATA}, "gagal", gagal)
