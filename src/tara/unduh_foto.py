"""Unduh foto kecil (lebar 500 px) dari Wikimedia Commons: uv run python -m tara.unduh_foto"""
import json
import random
import time
import urllib.parse
from collections import defaultdict

import httpx

from tara.cari import AKAR
from tara.pantau import Pekerjaan
from tara.saring import buang_kembar, layak

KOLEKSI = ["keris", "rencong", "mandau", "angklung", "gong", "wayang_kulit", "wayang_golek", "barong",
           "ondel_ondel", "kendang"]
LAIN = ["canting", "moko", "sasando", "tau_tau"]  # bukan koleksi: untuk menguji "tidak kenal"
PER_BENDA, PER_PENGUNGGAH, LEBAR, JEDA = 150, 20, 500, 0.5
FOLDER = AKAR / "data" / "foto"
AGEN = {"User-Agent": "tara-museum-demo/0.1 (portfolio project; small thumbnails, rate-limited)"}


def pilih(benda: str) -> list[dict]:
    semua = buang_kembar([f for f in json.loads((AKAR / "data" / "mentah" / f"{benda}.json").read_text()) if layak(f)])
    random.Random(benda).shuffle(semua)
    per, hasil = defaultdict(int), []
    for f in semua:
        if per[f["pengunggah"]] < PER_PENGUNGGAH and len(hasil) < PER_BENDA:
            per[f["pengunggah"]] += 1
            hasil.append(f)
    return hasil


def alamat_kecil(f: dict) -> str:
    nama = f["judul"].removeprefix("File:")
    return f"https://commons.wikimedia.org/wiki/Special:FilePath/{urllib.parse.quote(nama)}?width={LEBAR}"


if __name__ == "__main__":
    rencana = [(b, f) for b in KOLEKSI + LAIN for f in pilih(b)]
    kerja = Pekerjaan("Mengunduh foto kecil dari Wikimedia Commons", len(rencana))
    daftar, gagal = [], 0
    try:
        with httpx.Client(headers=AGEN, follow_redirects=True, timeout=30) as klien:
            for b, f in rencana:
                tujuan = FOLDER / b / f"{f['sha1']}.jpg"
                tujuan.parent.mkdir(parents=True, exist_ok=True)
                mulai = time.time()
                if not tujuan.exists():
                    kerja.sedang(f"{b}: {f['judul'][:60]}")
                    for coba in range(3):
                        try:
                            r = klien.get(alamat_kecil(f))
                        except httpx.HTTPError:
                            time.sleep(5)
                            continue
                        if r.status_code == 429:
                            time.sleep(int(r.headers.get("retry-after", "30")) if r.headers.get("retry-after", "").isdigit() else 30)
                            continue
                        break
                    else:
                        r = None
                    time.sleep(JEDA)
                    if r is None or r.status_code != 200 or not r.headers.get("content-type", "").startswith("image/"):
                        gagal += 1
                        kerja.catat(f["judul"][:60], f"gagal ({getattr(r, 'status_code', 'putus')})", "gagal", time.time() - mulai)
                        continue
                    tujuan.write_bytes(r.content)
                    kerja.catat(f["judul"][:60], f"{b}, {len(r.content) // 1024} KB", "ok", time.time() - mulai)
                daftar.append({"benda": b, "berkas": str(tujuan.relative_to(AKAR)), "koleksi": b in KOLEKSI,
                               **{k: f[k] for k in ("judul", "halaman", "sha1", "pengunggah", "lisensi", "url_lisensi")}})
    except BaseException as e:
        kerja.selesai("gagal", type(e).__name__)
        raise
    (FOLDER / "daftar.json").write_text(json.dumps(daftar, ensure_ascii=False, indent=1))
    kerja.selesai(ringkas=f"{len(daftar)} foto, {gagal} gagal")
    print(len(daftar), "foto,", gagal, "gagal")
