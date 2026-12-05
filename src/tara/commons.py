"""Mengambil catatan foto (bukan file fotonya) dari Wikimedia Commons."""
import json
import time
import urllib.error
import urllib.parse
import urllib.request

API = "https://commons.wikimedia.org/w/api.php"
JEDA = 2  # detik; jangan membebani server


def _panggil(params: dict, coba: int = 4) -> dict:
    url = API + "?" + urllib.parse.urlencode({**params, "format": "json", "maxlag": 5})
    req = urllib.request.Request(url, headers={"User-Agent": "photo-inventory-script/0.1"})
    for ke in range(coba):
        time.sleep(JEDA)
        try:
            with urllib.request.urlopen(req, timeout=30) as res:
                hasil = json.load(res)
            if "error" in hasil:
                raise RuntimeError(hasil["error"])
            return hasil
        except urllib.error.HTTPError as e:
            if e.code not in (429, 503) or ke == coba - 1:
                raise
            tunggu = e.headers.get("Retry-After", "")
            time.sleep(int(tunggu) if tunggu.isdigit() else 30)
    raise RuntimeError("tidak terjangkau")


def ambil_kategori(kategori: str) -> list[dict]:
    """Catatan semua gambar langsung di satu kategori (tanpa subkategori)."""
    params = {
        "action": "query", "generator": "categorymembers",
        "gcmtitle": f"Category:{kategori}", "gcmtype": "file", "gcmlimit": 50,
        "prop": "imageinfo", "iiprop": "url|sha1|mime|size|user|extmetadata",
        "iiextmetadatafilter": "LicenseShortName|LicenseUrl|Artist",
    }
    halaman: dict[str, dict] = {}
    lanjut: dict = {}
    while True:
        data = _panggil({**params, **lanjut})
        for pid, h in data.get("query", {}).get("pages", {}).items():
            halaman.setdefault(pid, {}).update(h)
        lanjut = data.get("continue", {})
        if not lanjut:
            break
    foto = []
    for h in halaman.values():
        if not h.get("imageinfo"):
            continue
        i = h["imageinfo"][0]
        meta = i.get("extmetadata", {})
        foto.append({
            "judul": h["title"], "url": i["url"], "halaman": i["descriptionurl"],
            "sha1": i["sha1"], "mime": i["mime"],
            "lebar": i["width"], "tinggi": i["height"], "pengunggah": i.get("user", ""),
            "lisensi": meta.get("LicenseShortName", {}).get("value", ""),
            "url_lisensi": meta.get("LicenseUrl", {}).get("value", ""),
            "pembuat_html": meta.get("Artist", {}).get("value", ""),
        })
    return foto
