"""Ambil teks Wikipedia ke data/dokumen (CC BY-SA 4.0, versi dicatat)."""
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

AKAR = Path(__file__).resolve().parents[2]
# id dokumen: (benda, bahasa, judul). Dokumen "en" hanya bahan baca untuk ringkasan.
DAFTAR = {
    "keris": ("keris", "id", "Keris"), "rencong": ("rencong", "id", "Rencong"),
    "mandau": ("mandau", "id", "Mandau"), "angklung": ("angklung", "id", "Angklung"),
    "gong": ("gong", "id", "Gong"), "gong_besar": ("gong", "id", "Gong besar"),
    "wayang_kulit": ("wayang_kulit", "id", "Wayang kulit"), "wayang_golek": ("wayang_golek", "id", "Wayang golek"),
    "barong": ("barong", "id", "Barong (mitologi)"), "ondel_ondel": ("ondel_ondel", "id", "Ondel-ondel"),
    "kendang": ("kendang", "id", "Kendang"),
    "barong_bali": ("barong", "id", "Barong Bali"), "tari_barong": ("barong", "id", "Tari Barong"),
    "rangda": ("barong", "id", "Rangda"), "barong_landung": ("barong", "id", "Barong Landung"),
    "kempul": ("gong", "id", "Kempul"), "gamelan_jawa": ("gong", "id", "Gamelan Jawa"),
    "duhung": ("mandau", "id", "Duhung"), "tari_rencong": ("rencong", "id", "Tari Rencong"),
    "dalang": ("wayang_kulit", "id", "Dalang"), "panakawan": ("wayang_kulit", "id", "Panakawan"),
    "asep_sunandar": ("wayang_golek", "id", "Asep Sunandar Sunarya"),
    "daeng_soetigna": ("angklung", "id", "Daeng Soetigna"), "saung_udjo": ("angklung", "id", "Saung Angklung Udjo"),
    "gendang_beleq": ("kendang", "id", "Gendang beleq"), "ketipung": ("kendang", "id", "Ketipung"),
    "en_gong_ageng": ("gong", "en", "Gong ageng"), "en_ondel_ondel": ("ondel_ondel", "en", "Ondel-ondel"),
    "en_rencong": ("rencong", "en", "Reuncông"), "en_mandau": ("mandau", "en", "Mandau (knife)"),
    "parang": ("mandau", "id", "Parang"), "suku_sunda": ("wayang_golek", "id", "Suku Sunda"),
    "en_kris": ("keris", "en", "Kris"), "en_wayang_kulit": ("wayang_kulit", "en", "Wayang kulit"),
}


def _buka(req: urllib.request.Request, coba: int = 4) -> dict:
    for ke in range(coba):
        time.sleep(8)
        try:
            with urllib.request.urlopen(req, timeout=30) as res:
                return json.load(res)
        except urllib.error.HTTPError as e:
            if e.code not in (429, 503) or ke == coba - 1:
                raise
            tunggu = e.headers.get("Retry-After", "")
            time.sleep(int(tunggu) if tunggu.isdigit() else 60)
    raise RuntimeError("tidak terjangkau")


def utama() -> None:
    tujuan = AKAR / "data" / "dokumen"
    tujuan.mkdir(parents=True, exist_ok=True)
    for nama, (benda, bahasa, judul) in DAFTAR.items():
        berkas = tujuan / f"{nama}.json"
        if berkas.exists() and "bahasa" in json.loads(berkas.read_text()):
            continue
        q = urllib.parse.urlencode({"action": "query", "prop": "extracts|revisions", "explaintext": 1,
                                    "rvprop": "ids|timestamp", "redirects": 1, "titles": judul, "format": "json"})
        r = urllib.request.Request(f"https://{bahasa}.wikipedia.org/w/api.php?{q}",
                                   headers={"User-Agent": "document-fetch-script/0.1"})
        h = next(iter(_buka(r)["query"]["pages"].values()))
        if not h.get("extract"):
            print(nama, "TIDAK ADA")
            continue
        rev = h["revisions"][0]
        berkas.write_text(json.dumps({
            "id": nama, "benda": benda, "bahasa": bahasa, "judul": h["title"], "teks": h["extract"],
            "sumber": f"https://{bahasa}.wikipedia.org/w/index.php?oldid={rev['revid']}",
            "waktu_versi": rev["timestamp"], "lisensi": "CC BY-SA 4.0"}, ensure_ascii=False, indent=2))
        print(nama, h["title"], len(h["extract"]))


if __name__ == "__main__":
    utama()
