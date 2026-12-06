"""Gelombang 4: contoh "bukan koleksi" untuk dilatih (kategori Commons, bukan pencarian teks).

uv run python -m tara.tambah_lain   # -> data/foto/<benda>/, daftar_4.json (latih) dan daftar_6.json (ujian baru; daftar_5 = ujian lama, kini validasi)
Benda latih sengaja berbeda dari benda lain untuk validasi dan ujian, supaya penilaian tetap jujur.
Termasuk "negatif mirip": alat musik berbilah (lawan angklung) dan senjata tajam (lawan keris/rencong/mandau).
"""
import json
import random
import time
from collections import defaultdict

import httpx

from tara.cari import AKAR
from tara.commons import ambil_kategori
from tara.pantau import Pekerjaan
from tara.saring import buang_kembar, layak
from tara.unduh_foto import AGEN, JEDA, alamat_kecil

FOLDER = AKAR / "data" / "foto"
MENTAH = AKAR / "data" / "mentah"
KATEGORI = {
    "klewang": ["Klewang"], "topeng": ["Masks of Indonesia", "Leak"], "kuda_lumping": ["Kuda lumping"],
    "rebab": ["Rebab"], "kacapi": ["Kacapi"], "suling": ["Suling"], "gambus": ["Gambus"], "calung": ["Calung"],
    "batik": ["Batik"], "ulos": ["Ulos"], "rumah_adat": ["Rumah adat"], "tumpeng": ["Tumpeng"],
    "bedug": ["Bedug"], "wayang_beber": ["Wayang beber"],
    # negatif mirip (ditambah setelah gambang/kolintang tertebak angklung)
    "gamelan_bilah": ["Gambang", "Saron", "Slenthem", "Slentem"], "bonang": ["Bonang", "Bonang barung", "Bonang panerus"],
    "xilofon": ["Xylophones", "Marimbas"], "badik": ["Badik", "Badik in the Metropolitan Museum of Art"],
    "karambit": ["Karambit", "Karambit in the Metropolitan Museum of Art"],
    "golok": ["Golok", "Goloks of Indonesia", "Goloks of Malaysia"],
    # negatif mirip tahap 2 (setelah kampilan tertebak keris)
    "pedang_nusantara": ["Swords of Indonesia", "Klewangs of Indonesia", "Klewangs of Aceh", "Parangs of Indonesia",
                         "Machetes of Indonesia"],
    "katana": ["Katana"], "talwar": ["Talwar", "Talwar in the Metropolitan Museum of Art"],
}
# Ujian benda lain gelombang 5: hasilnya sudah terlihat, jadi sekarang dipakai sebagai validasi.
UJI_LAMA = {"balafon": ["Balafon"], "ranat": ["Ranat", "Ranat ek", "Ranat ek lek", "Ranat thum"],
       "talempong": ["Talempong", "Talempong pacik"], "kampilan": ["Kampilan"], "celurit": ["Celurit"]}
# Ujian benda lain yang baru (gelombang 6). Jangan dipakai menyetel apa pun.
# "Kalis" di Commons ternyata nama tempat (foto pemandangan), jadi dibuang.
UJI = {"kukri": ["Kukri", "Kukri in the Metropolitan Museum of Art"], "panabas": ["Panabas"]}
PER_BENDA, PER_UJI, PER_PENGUNGGAH = 40, 25, 5
PER_BENDA_KHUSUS = {"pedang_nusantara": 60}


def sha_lama() -> set:
    sha = set()
    for n in ("daftar.json", "daftar_2.json", "daftar_3.json", "daftar_5.json"):
        if (FOLDER / n).exists():
            sha |= {f["sha1"] for f in json.loads((FOLDER / n).read_text())}
    return sha


def mentah(b: str, kat: list[str]) -> list[dict]:
    berkas = MENTAH / f"lain_{b}.json"
    if not berkas.exists():
        semua = []
        for k in kat:
            semua += ambil_kategori(k)
            time.sleep(1)
        berkas.write_text(json.dumps(semua, ensure_ascii=False, indent=1))
    return json.loads(berkas.read_text())


def rencanakan(kategori: dict, per_benda: int, hindari: set, awalan: str) -> list:
    rencana = []
    for b, kat in kategori.items():
        semua = buang_kembar([f for f in mentah(b, kat) if layak(f) and f["sha1"] not in hindari])
        random.Random(awalan + b).shuffle(semua)
        per, n = defaultdict(int), 0
        for f in semua:
            if per[f["pengunggah"]] < PER_PENGUNGGAH and n < PER_BENDA_KHUSUS.get(b, per_benda):
                per[f["pengunggah"]] += 1
                n += 1
                rencana.append((b, f))
        print(b, n, flush=True)
    return rencana


def unduh(rencana: list, gelombang: int, judul: str) -> list:
    kerja = Pekerjaan(judul, len(rencana))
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
            daftar.append({"benda": b, "berkas": str(tujuan.relative_to(AKAR)), "koleksi": False, "gelombang": gelombang,
                           **{k: f[k] for k in ("judul", "halaman", "sha1", "pengunggah", "lisensi", "url_lisensi")}})
    kerja.selesai(ringkas=f"{len(daftar)} foto, {gagal} gagal")
    print(len(daftar), "foto,", gagal, "gagal")
    return daftar


if __name__ == "__main__":
    lama = sha_lama()
    # foto ujian tidak boleh ikut latih, dan sebaliknya: sha1 yang muncul di keduanya dibuang dari dua-duanya
    sha_uji = {f["sha1"] for b, kat in UJI.items() for f in mentah(b, kat)}
    sha_latih = {f["sha1"] for b, kat in KATEGORI.items() for f in mentah(b, kat)}
    rencana = rencanakan(KATEGORI, PER_BENDA, lama | sha_uji, "g4")
    (FOLDER / "daftar_4.json").write_text(json.dumps(unduh(rencana, 4, "Gelombang 4: contoh bukan koleksi"), ensure_ascii=False, indent=1))
    rencana = rencanakan(UJI, PER_UJI, lama | sha_latih, "g6")
    (FOLDER / "daftar_6.json").write_text(json.dumps(unduh(rencana, 6, "Gelombang 6: ujian benda lain baru"), ensure_ascii=False, indent=1))
