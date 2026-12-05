"""Halaman pantauan: uv run uvicorn tara.pantau:app --port 8001

Pekerjaan apa pun bisa tampil: buat Pekerjaan("nama", total), lalu panggil .catat() dan .selesai().
"""
import json
import os
import re
import time
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse

AKAR = Path(__file__).resolve().parents[2]
FOLDER = AKAR / "data" / "pantau"


class Pekerjaan:
    def __init__(self, nama: str, total: int):
        FOLDER.mkdir(parents=True, exist_ok=True)
        self.berkas = FOLDER / f"{time.strftime('%Y%m%d-%H%M%S')}-{os.getpid()}.json"
        self.d = {"nama": nama, "total": total, "status": "berjalan", "pid": os.getpid(),
                  "mulai": time.time(), "sedang": "Menyiapkan", "baris": []}
        self._tulis()

    def _tulis(self):
        self.d["diperbarui"] = time.time()
        tmp = self.berkas.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.d, ensure_ascii=False))
        tmp.replace(self.berkas)

    def sedang(self, teks: str):
        self.d["sedang"] = teks
        self._tulis()

    def catat(self, judul: str, isi: str, tanda: str, detik: float):
        self.d["baris"].append({"judul": judul, "isi": isi, "tanda": tanda, "detik": round(detik, 1)})
        self._tulis()

    def selesai(self, status: str = "selesai", ringkas: str = ""):
        self.d.update(status=status, sedang=ringkas)
        self._tulis()


def hidup(pid: int) -> bool:
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def tahapan(teks: str) -> list[dict]:
    return [{"tanda": m[1], "nama": m[2].strip(), "hasil": m[3].strip()}
            for m in re.finditer(r"^\| (✅|🔄|⬜) \| (\d+\. [^|]+)\|([^|]+)\|", teks, re.M)]


app = FastAPI(title="Pantauan Tara")


@app.get("/")
def halaman():
    return FileResponse(Path(__file__).parent / "web" / "pantau.html")


@app.get("/api/pantau")
def data():
    kerja = []
    for f in sorted(FOLDER.glob("*.json"), reverse=True)[:8]:
        d = json.loads(f.read_text())
        if d["status"] == "berjalan" and not hidup(d["pid"]):
            d["status"] = "terhenti"
        d["id"] = f.stem
        kerja.append(d)
    return {"tahap": tahapan((AKAR / "PROGRESS.md").read_text()), "kerja": kerja}
