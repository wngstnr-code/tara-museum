"""Jalankan: uv run uvicorn tara.server:app --port 8000"""
from contextlib import asynccontextmanager
from pathlib import Path
import os
from threading import Lock, Thread

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, Response
from starlette.concurrency import run_in_threadpool
from pydantic import BaseModel, Field

from tara.cari import Pencari
from tara.kenali_foto import UKURAN_MAKS, FotoTidakSah, PengenalFoto
from tara.maksud import Pengenal
from tara.penjawab import GLM, Berlomba, Gemini, jawab
from tara.suara import UKURAN_AUDIO_MAKS, Pendengar, Pengucap, SuaraTidakSah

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


@asynccontextmanager
async def hidup(app):
    app.state.pencari = PencariAman()
    if os.environ.get("TARA_PANASKAN_SUARA", "1") == "1":  # muat model suara di latar belakang
        Thread(target=lambda: (muat("pendengar", Pendengar), muat("pengucap", Pengucap).ucap("halo")), daemon=True).start()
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
    return Response(muat("pengucap", Pengucap).ucap(u.teks), media_type="audio/wav")
