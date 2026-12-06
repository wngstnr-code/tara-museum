"""Jalankan: uv run uvicorn tara.server:app --port 8000"""
from contextlib import asynccontextmanager
from pathlib import Path
import os
from threading import Lock, Thread

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool
from pydantic import BaseModel, Field

from tara.cari import Pencari
from tara.kenali_foto import UKURAN_MAKS, FotoTidakSah, PengenalFoto
from tara.maksud import Pengenal
from tara.penjawab import GLM, Berlomba, Gemini, jawab
from tara.suara import FOLDER_USER, UKURAN_AUDIO_MAKS, Pendengar, Pengucap, SuaraTidakSah, soal_rekam

LLM = Berlomba(GLM(), Gemini())  # tanya keduanya, pakai yang lebih dulu menjawab

kunci = Lock()
kunci_foto = Lock()
kunci_suara = Lock()


class PencariAman:
    """Model pencarian dipakai bergantian; panggilan AI tidak ikut mengantre."""

    def __init__(self):
        self.dasar = Pencari()
        self.pengenal = Pengenal(self.dasar.makna.model)

    def cari(self, tanya, n=3, awalan=None):
        with kunci:
            return self.dasar.cari(tanya, n, awalan)

    def kenali(self, tanya):
        with kunci:
            return self.pengenal.kenali(tanya)


terakhir_dipakai = [0.0]
JEDA_JAGA = 45  # detik


def panaskan_suara():
    """Ucapkan "halo" lalu dengarkan lagi: kedua model termuat dan siap sebelum pengunjung pertama.
    Sesudahnya, bila server diam > 45 dtk, ulangi kecil-kecilan supaya model tidak terdorong ke swap (RAM 8 GB)."""
    import logging
    import time
    mulai = time.perf_counter()
    contoh = muat("pengucap", Pengucap).ucap("halo, selamat datang")
    muat("pendengar", Pendengar).dengar(contoh)
    logging.getLogger("uvicorn.error").info("Model suara siap (%.1f dtk)", time.perf_counter() - mulai)
    terakhir_dipakai[0] = time.monotonic()
    while os.environ.get("TARA_JAGA_PANAS", "1") == "1":
        time.sleep(JEDA_JAGA / 3)
        if time.monotonic() - terakhir_dipakai[0] > JEDA_JAGA:
            app.state.pengucap.ucap("halo")
            app.state.pendengar.dengar(contoh)
            app.state.pencari.cari("keris")
            terakhir_dipakai[0] = time.monotonic()


@asynccontextmanager
async def hidup(app):
    app.state.pencari = PencariAman()
    if os.environ.get("TARA_PANASKAN_SUARA", "1") == "1":  # muat model suara di latar belakang
        Thread(target=panaskan_suara, daemon=True).start()
    yield


app = FastAPI(title="Tara", lifespan=hidup)


class Pesan(BaseModel):
    tanya: str = Field(min_length=1, max_length=500)
    riwayat: list[str] = Field(default=[], max_length=10)


@app.get("/")
def halaman():
    return FileResponse(Path(__file__).parent / "web" / "index.html")


@app.post("/api/chat")
def chat(p: Pesan):
    return jawab(p.tanya.strip(), [r[:500] for r in p.riwayat], app.state.pencari, LLM, app.state.pencari)


def pengenal_foto() -> PengenalFoto:
    """Dimuat saat foto pertama datang, supaya server chat tetap cepat menyala."""
    with kunci_foto:
        if getattr(app.state, "foto", None) is None:
            app.state.foto = PengenalFoto()
        return app.state.foto


@app.post("/api/foto")
async def foto(r: Request):
    """Badan permintaan berisi berkas foto mentah (bukan form)."""
    data = bytearray()
    async for bagian in r.stream():
        data += bagian
        if len(data) > UKURAN_MAKS:
            raise HTTPException(413, "Ukuran foto harus di bawah 8 MB.")
    try:
        return pengenal_foto().kenali(bytes(data))
    except FotoTidakSah as e:
        raise HTTPException(400, str(e)) from e


def muat(nama: str, buat):
    """Model suara dimuat saat pertama dipakai."""
    with kunci_suara:
        if getattr(app.state, nama, None) is None:
            setattr(app.state, nama, buat())
        return getattr(app.state, nama)


async def baca_badan(r: Request, maks: int, pesan: str) -> bytes:
    data = bytearray()
    async for bagian in r.stream():
        data += bagian
        if len(data) > maks:
            raise HTTPException(413, pesan)
    return bytes(data)


def dengar_sinkron(data: bytes) -> dict:
    import time
    terakhir_dipakai[0] = time.monotonic()
    try:
        return {"teks": muat("pendengar", Pendengar).dengar(data)}
    except SuaraTidakSah as e:
        raise HTTPException(400, str(e)) from e


@app.post("/api/dengar")
async def dengar(r: Request):
    """Badan permintaan berisi rekaman mentah (webm/ogg/wav). Rekaman tidak disimpan."""
    data = await baca_badan(r, UKURAN_AUDIO_MAKS, "Rekaman harus di bawah 10 MB.")
    return await run_in_threadpool(dengar_sinkron, data)


class Ucapan(BaseModel):
    teks: str = Field(min_length=1, max_length=600)


@app.post("/api/ucap")
def ucap(u: Ucapan):
    import time
    terakhir_dipakai[0] = time.monotonic()
    return Response(muat("pengucap", Pengucap).ucap(u.teks), media_type="audio/wav")


# Rekam soal untuk menguji suara ke teks (hanya dari laptop ini; rekaman disimpan di data/suara/user, tidak ikut git)
def hanya_lokal(r: Request):
    if r.client is None or r.client.host not in ("127.0.0.1", "::1"):
        raise HTTPException(403, "Hanya bisa dari komputer server.")


@app.get("/rekam")
def halaman_rekam(r: Request):
    hanya_lokal(r)
    return FileResponse(Path(__file__).parent / "web" / "rekam.html")


@app.get("/api/rekam")
def daftar_rekam(r: Request):
    hanya_lokal(r)
    return [{**x, "sudah": (FOLDER_USER / f"{x['id']}.webm").exists()} for x in soal_rekam()]


@app.post("/api/rekam/{soal_id}")
async def simpan_rekam(soal_id: str, r: Request):
    hanya_lokal(r)
    if soal_id not in {x["id"] for x in soal_rekam()}:
        raise HTTPException(404, "Soal tidak dikenal.")
    data = await baca_badan(r, UKURAN_AUDIO_MAKS, "Rekaman harus di bawah 10 MB.")
    FOLDER_USER.mkdir(parents=True, exist_ok=True)
    (FOLDER_USER / f"{soal_id}.webm").write_bytes(data)
    return {"ok": True}


# Pratinjau calon avatar (tahap 10): hanya dari laptop ini; berkas calon tidak ikut git
CALON_AVATAR = Path(__file__).resolve().parents[2] / "data" / "avatar_calon"


@app.get("/pilih-avatar")
def halaman_pilih_avatar(r: Request):
    hanya_lokal(r)
    return FileResponse(Path(__file__).parent / "web" / "pilih_avatar.html")


@app.get("/api/avatar-calon")
def daftar_avatar_calon(r: Request):
    hanya_lokal(r)
    import json
    return json.loads((CALON_AVATAR / "calon.json").read_text())


@app.get("/avatar-calon/{berkas}")
def berkas_avatar_calon(berkas: str, r: Request):
    hanya_lokal(r)
    import json
    sah = {x["berkas"] for x in json.loads((CALON_AVATAR / "calon.json").read_text())}
    if berkas not in sah:
        raise HTTPException(404, "Tidak ada.")
    return FileResponse(CALON_AVATAR / berkas, media_type="model/gltf-binary")


# Berkas statis untuk tokoh 3D (modul tokoh.js dan part LDraw)
WEB = Path(__file__).parent / "web"
app.mount("/statis", StaticFiles(directory=WEB), name="statis")


@app.get("/tokoh")
def halaman_tokoh():
    return FileResponse(WEB / "tokoh.html")
