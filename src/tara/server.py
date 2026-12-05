"""Jalankan: uv run uvicorn tara.server:app --port 8000"""
from contextlib import asynccontextmanager
from pathlib import Path
from threading import Lock

from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from tara.cari import Pencari
from tara.penjawab import GLM, Berlomba, Gemini, jawab

LLM = Berlomba(GLM(), Gemini())  # tanya keduanya, pakai yang lebih dulu menjawab

kunci = Lock()


class PencariAman:
    """Model pencarian dipakai bergantian; panggilan AI tidak ikut mengantre."""

    def __init__(self):
        self.dasar = Pencari()

    def cari(self, tanya, n=3):
        with kunci:
            return self.dasar.cari(tanya, n)


@asynccontextmanager
async def hidup(app):
    app.state.pencari = PencariAman()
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
    return jawab(p.tanya.strip(), [r[:500] for r in p.riwayat], app.state.pencari, LLM)
