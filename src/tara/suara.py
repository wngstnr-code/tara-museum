"""Suara: ucapan -> teks (faster-whisper) dan teks -> ucapan (MMS-TTS bahasa Indonesia).

uv run python -m tara.suara            # pilih ukuran whisper di separuh "pilih" FLEURS id (dev)
uv run python -m tara.suara --ujian    # nilai sekali ukuran terpilih di separuh "ujian", plus kecepatan TTS
Lisensi: faster-whisper MIT, MMS-TTS CC-BY-NC 4.0 (non-komersial), FLEURS CC-BY 4.0.
"""
import csv
import io
import re
import sys
import time
import wave
from threading import Lock

import numpy as np

from tara.cari import AKAR

FOLDER = AKAR / "data" / "suara"
# Dipilih di separuh "pilih" (80 rekaman): tiny 62%, base 41%, small 20%, medium 10,5% kata salah (CPU);
# large-v3-turbo di GPU Mac (MPS) paling akurat dan cukup cepat.
WHISPER_DIPAKAI = "large-v3-turbo"


def perangkat_terbaik() -> str:
    import torch
    return "mps" if torch.backends.mps.is_available() else "cpu"
TTS = "facebook/mms-tts-ind"
UKURAN_AUDIO_MAKS = 10 * 1024 * 1024
DETIK_MAKS = 30


class SuaraTidakSah(ValueError):
    pass


def rapikan(t: str) -> list[str]:
    """Huruf kecil, tanpa tanda baca, angka jadi kata: untuk menghitung kesalahan kata."""
    t = re.sub(r"\d{1,3}(?:\.\d{3})+|\d+", lambda m: " " + terbilang(int(m[0].replace(".", ""))) + " ", t)
    return re.sub(r"[^\w\s]", " ", t.lower()).split()


def wer(acuan: list[str], hasil: list[str]) -> tuple[int, int]:
    """(jumlah kesalahan kata, jumlah kata acuan) dengan jarak edit."""
    d = list(range(len(hasil) + 1))
    for i, a in enumerate(acuan, 1):
        sebelum, d[0] = d[0], i
        for j, h in enumerate(hasil, 1):
            sebelum, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, sebelum + (a != h))
    return d[-1], len(acuan)


SATUAN = ["", "satu", "dua", "tiga", "empat", "lima", "enam", "tujuh", "delapan", "sembilan", "sepuluh", "sebelas"]


def terbilang(n: int) -> str:
    if n < 12:
        return SATUAN[n] if n else "nol"
    if n < 20:
        return terbilang(n - 10) + " belas"
    for besar, nama in ((10**12, "triliun"), (10**9, "miliar"), (10**6, "juta"), (1000, "ribu"), (100, "ratus"), (10, "puluh")):
        if n >= besar:
            depan, sisa = divmod(n, besar)
            kata = ("se" + nama) if depan == 1 and besar in (1000, 100) else f"{terbilang(depan)} {nama}"
            return kata + (" " + terbilang(sisa) if sisa else "")
    return str(n)


def _angka(t: str) -> str:
    return t.replace(".", "")


def untuk_suara(teks: str) -> list[tuple[str, float]]:
    """Teks jawaban -> potongan yang bisa diucapkan MMS-TTS, masing-masing dengan jeda sesudahnya (detik).
    Kosakata model hanya huruf kecil dan beberapa angka, jadi angka/jam/rupiah ditulis sebagai kata."""
    t = teks.replace("\n", ". ")
    t = re.sub(r"\b(\d{1,2})[.:](\d{2})\b(?!\.\d)", lambda m: terbilang(int(m[1])) + ("" if m[2] == "00" else " " + terbilang(int(m[2]))), t)
    t = re.sub(r"Rp\s?(\d{1,3}(?:\.\d{3})+|\d+)(?:,-)?", lambda m: terbilang(int(_angka(m[1]))) + " rupiah", t)
    t = re.sub(r"\bke-?(\d+)", lambda m: "ke" + terbilang(int(m[1])), t)
    t = re.sub(r"(\d+),(\d+)", lambda m: terbilang(int(m[1])) + " koma " + " ".join(terbilang(int(c)) for c in m[2]), t)
    t = re.sub(r"\d{1,3}(?:\.\d{3})+|\d+", lambda m: terbilang(int(_angka(m[0]))), t)
    t = re.sub(r"(?<=\w)\s*[–—]\s*(?=\w)", " sampai ", t)
    for singkat, panjang in (("cm", "sentimeter"), ("km", "kilometer"), ("kg", "kilogram"), ("dll", "dan lain lain"),
                             ("dsb", "dan sebagainya"), ("mis", "misalnya"), ("No", "nomor"), ("WIB", "waktu indonesia barat")):
        t = re.sub(rf"\b{singkat}\b(\.(?=\s+[a-z]))?", panjang, t)  # titik akhir kalimat dibiarkan
    t = t.replace("%", " persen").replace("&", " dan ").replace("q", "k").replace("x", "ks").replace("Q", "K").replace("X", "Ks")
    hasil = []
    for bagian, tanda in re.findall(r"([^.,;:!?()]+)([.,;:!?()]*)", t):
        bersih = re.sub(r"[^a-zA-Z' -]", " ", bagian).strip()
        bersih = re.sub(r"\s+", " ", bersih)
        if bersih:
            hasil.append((bersih, 0.35 if any(c in tanda for c in ".!?") else 0.15))
    return hasil


# 4-bit dipilih di 80 rekaman "pilih": 8,3% vs 6,8% kata salah, tapi memori 746 MB vs 1.751 MB (laptop 8 GB)
# Petunjuk awal untuk whisper: dipilih di 22 rekaman user putaran 1 (4-bit: 18,7% -> 13,4% kata salah, nama koleksi 8/17 -> 13/17)
PETUNJUK = ("Tanya jawab pemandu museum tentang keris, rencong, mandau, angklung, gong, kendang, wayang kulit, "
            "wayang golek, barong, dan ondel-ondel.")
MLX_MODEL = {"large-v3-turbo": "mlx-community/whisper-large-v3-turbo-q4"}


def mesin_terbaik() -> str:
    """mlx-whisper di Mac chip Apple (jauh lebih cepat untuk rekaman pendek), selain itu faster-whisper."""
    try:
        import mlx_whisper  # noqa: F401
        return "mlx"
    except ImportError:
        return "ct2"


class Pendengar:
    def __init__(self, ukuran: str = WHISPER_DIPAKAI, perangkat: str | None = None, mesin: str | None = None):
        self.mesin = mesin or (mesin_terbaik() if ukuran in MLX_MODEL else "ct2")
        if self.mesin == "mlx":
            import mlx.core as mx
            import mlx_whisper
            mx.set_cache_limit(0)  # tanpa ini MLX menimbun cache: 3,4 GB vs 1,75 GB, kecepatan sama (RAM laptop 8 GB)
            self.mlx, self.repo = mlx_whisper, MLX_MODEL[ukuran]
        else:
            from faster_whisper import WhisperModel
            perangkat = perangkat or perangkat_terbaik()
            try:
                self.model = WhisperModel(ukuran, device=perangkat, compute_type="int8" if perangkat == "cpu" else "float16")
            except Exception:  # MPS di CTranslate2 masih eksperimental
                self.model = WhisperModel(ukuran, device="cpu", compute_type="int8")
        self.kunci = Lock()

    def dengar(self, data: bytes | str) -> str:
        from faster_whisper import decode_audio
        if isinstance(data, bytes):
            if not data or len(data) > UKURAN_AUDIO_MAKS:
                raise SuaraTidakSah("Rekaman harus di bawah 10 MB.")
            data = io.BytesIO(data)
        try:
            audio = decode_audio(data, sampling_rate=16000)
        except Exception as e:  # berkas rusak / bukan audio
            raise SuaraTidakSah("Rekaman tidak bisa dibaca.") from e
        if len(audio) > DETIK_MAKS * 16000:
            raise SuaraTidakSah(f"Rekaman maksimal {DETIK_MAKS} detik.")
        if len(audio) < 1600 or float(np.abs(audio).max(initial=0)) < 1e-3:
            return ""  # terlalu pendek atau hening
        with self.kunci:
            if self.mesin == "mlx":
                r = self.mlx.transcribe(audio, path_or_hf_repo=self.repo, language="id", initial_prompt=PETUNJUK,
                                        condition_on_previous_text=False, verbose=None)
                return " ".join(b["text"].strip() for b in r["segments"] if b.get("no_speech_prob", 0) < 0.6).strip()
            bagian, _ = self.model.transcribe(audio, language="id", beam_size=1, vad_filter=True, initial_prompt=PETUNJUK)
            return " ".join(b.text.strip() for b in bagian).strip()


class Pengucap:
    def __init__(self):
        import torch
        from transformers import AutoTokenizer, VitsModel
        self.torch = torch
        self.model, self.tok = VitsModel.from_pretrained(TTS), AutoTokenizer.from_pretrained(TTS)
        self.kunci = Lock()

    def ucap(self, teks: str) -> bytes:
        """WAV 16-bit mono. Tiap potongan diucapkan terpisah lalu disambung dengan jeda."""
        rate, potong = self.model.config.sampling_rate, []
        with self.kunci, self.torch.no_grad():
            for kalimat, jeda in untuk_suara(teks[:600]):
                self.torch.manual_seed(0)
                potong += [self.model(**self.tok(kalimat, return_tensors="pt")).waveform[0].numpy(), np.zeros(int(rate * jeda))]
        gelombang = np.concatenate(potong) if potong else np.zeros(rate // 10)
        b = io.BytesIO()
        with wave.open(b, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(rate)
            w.writeframes((np.clip(gelombang, -1, 1) * 32767).astype("<i2").tobytes())
        return b.getvalue()


FOLDER_USER = FOLDER / "user"  # rekaman suara user untuk ujian (tidak ikut git)
NAMA_KOLEKSI = ["keris", "rencong", "mandau", "angklung", "gong", "kendang", "wayang kulit", "wayang golek",
                "barong", "ondel ondel"]


PUTARAN_REKAM = 2  # putaran 1 dipakai memilih (petunjuk, model); putaran 2 untuk ujian akhir


def soal_rekam(putaran: int = PUTARAN_REKAM) -> list[dict]:
    """22 soal pendek dari bagian ujian: 2 per koleksi + 2 museum, berbeda tiap putaran. Dibaca user untuk menguji suara ke teks."""
    import json
    hasil = []
    for berkas in sorted((AKAR / "data" / "soal").glob("*.json")):
        if berkas.stem in ("tanpa_jawaban", "manusia"):
            continue
        pilih = [x for x in json.loads(berkas.read_text()) if x["pembagian"] == "ujian" and len(x["pertanyaan"]) < 75]
        pilih = pilih[2 * (putaran - 1):2 * putaran]
        hasil += [{"id": x["id"], "benda": x["benda"], "teks": x["pertanyaan"]} for x in pilih]
    return hasil


def nama_tertangkap(acuan: str, hasil: str) -> tuple[int, int]:
    """(nama koleksi yang ikut tertulis benar, nama koleksi yang diucapkan)."""
    a, h = " ".join(rapikan(acuan.replace("-", " "))), " ".join(rapikan(hasil.replace("-", " ")))
    ada = [n for n in NAMA_KOLEKSI if re.search(rf"\b{n}\b", a)]
    return sum(bool(re.search(rf"\b{n}\b", h)) for n in ada), len(ada)


def fleurs() -> dict[str, list[dict]]:
    """Separuh kalimat untuk memilih, separuh untuk ujian (dibagi menurut nomor kalimat, bukan acak per rekaman)."""
    baris = list(csv.reader(open(FOLDER / "dev.tsv", encoding="utf-8"), delimiter="\t", quoting=csv.QUOTE_NONE))
    hasil = {"pilih": [], "ujian": []}
    for r in baris:
        berkas = FOLDER / "fleurs_dev" / "dev" / r[1]
        if berkas.exists():
            hasil["pilih" if int(r[0]) % 2 == 0 else "ujian"].append({"berkas": berkas, "teks": r[2], "detik": int(r[5]) / 16000})
    return hasil


def nilai(ukuran: str, contoh: list[dict], perangkat: str = "cpu", mesin: str = "ct2") -> dict:
    p = Pendengar(ukuran, perangkat, mesin)
    p.dengar(str(contoh[0]["berkas"]))  # pemanasan
    salah = kata = 0
    waktu, durasi = [], []
    for c in contoh:
        durasi.append(c["detik"])
        mulai = time.perf_counter()
        teks = p.dengar(str(c["berkas"]))
        waktu.append(time.perf_counter() - mulai)
        s, n = wer(rapikan(c["teks"]), rapikan(teks))
        salah, kata = salah + s, kata + n
    return {"ukuran": ukuran, "mesin": mesin, "perangkat": perangkat, "wer": round(salah / kata * 100, 1), "rekaman": len(contoh),
            "median_detik": round(float(np.median(waktu)), 2), "median_durasi": round(float(np.median(durasi)), 1)}


def ujian_user(putaran: int = PUTARAN_REKAM) -> dict:
    """Rekaman user (data/suara/user): ketepatan + waktu tiap tahap seperti di aplikasi (tanpa jeda browser)."""
    import json
    from tara.penjawab import jawab
    from tara.server import LLM, PencariAman
    soal = {x["id"]: x for x in soal_rekam(putaran)}
    rekaman = sorted(f for f in FOLDER_USER.glob("*.webm") if f.stem in soal)
    if not rekaman:
        sys.exit("Belum ada rekaman. Buka http://127.0.0.1:8010/rekam dulu.")
    dengar, ucap, pencari = Pendengar(), Pengucap(), PencariAman()
    dengar.dengar(ucap.ucap("halo, selamat datang"))  # pemanasan, sama seperti server
    salah = kata = kena = nama = 0
    baris = []
    for f in rekaman:
        acuan = soal[f.stem]["teks"]
        t0 = time.perf_counter()
        teks = dengar.dengar(f.read_bytes())
        t1 = time.perf_counter()
        d = jawab(teks, [], pencari, LLM, pencari)
        t2 = time.perf_counter()
        pertama = (re.findall(r"[^.!?]+[.!?]*", d["jawaban"]) or [d["jawaban"]])[0]
        ucap.ucap(pertama)
        t3 = time.perf_counter()
        s_, n_ = wer(rapikan(acuan), rapikan(teks))
        k_, m_ = nama_tertangkap(acuan, teks)
        salah, kata, kena, nama = salah + s_, kata + n_, kena + k_, nama + m_
        baris.append({"id": f.stem, "acuan": acuan, "hasil": teks, "salah_kata": s_, "nama": f"{k_}/{m_}",
                      "dengar": round(t1 - t0, 2), "jawab": round(t2 - t1, 2), "suara": round(t3 - t2, 2),
                      "total": round(t3 - t0, 2), "mode": d["mode"]})
        print(baris[-1], flush=True)
    med = lambda k: round(float(np.median([b[k] for b in baris])), 2)
    hasil = {"rekaman": len(baris), "wer": round(salah / kata * 100, 1), "nama_koleksi": f"{kena}/{nama}",
             **{f"median_{k}": med(k) for k in ("dengar", "jawab", "suara", "total")},
             "total_di_bawah_4_dtk": f"{sum(b['total'] <= 4 for b in baris)}/{len(baris)}"}
    (FOLDER / f"hasil_suara_user_putaran{putaran}.json").write_text(json.dumps({"ringkas": hasil, "rinci": baris}, ensure_ascii=False, indent=1))
    return hasil


if __name__ == "__main__":
    if "--user" in sys.argv:
        print(ujian_user(int(sys.argv[sys.argv.index("--putaran") + 1]) if "--putaran" in sys.argv else PUTARAN_REKAM))
        sys.exit()
    data = fleurs()
    print({k: len(v) for k, v in data.items()}, flush=True)
    if "--ujian" not in sys.argv:
        for ukuran, perangkat in (("tiny", "cpu"), ("base", "cpu"), ("small", "cpu"), ("medium", "cpu"),
                                  ("medium", "mps"), ("large-v3-turbo", "mps")):
            print(nilai(ukuran, data["pilih"][:80], perangkat), flush=True)  # 80 rekaman cukup untuk memilih
    else:
        if "--mlx" in sys.argv:  # ganti mesin (model sama), jadi ujian diulang untuk memastikan tidak lebih buruk
            print("ujian mlx:", nilai(WHISPER_DIPAKAI, data["ujian"], "gpu", "mlx"), flush=True)
            sys.exit()
        print("ujian:", nilai(WHISPER_DIPAKAI, data["ujian"], perangkat_terbaik()), flush=True)
        u = Pengucap()
        contoh = ["Halo, saya Tara, pemandu museum.",
                  "Keris adalah senjata tikam khas Jawa yang bilahnya sering berlekuk.",
                  "Museum buka setiap hari Selasa sampai Minggu, pukul sembilan pagi sampai empat sore."]
        u.ucap("pemanasan")
        for t in contoh:
            mulai = time.perf_counter()
            wav = u.ucap(t)
            dt = time.perf_counter() - mulai
            with wave.open(io.BytesIO(wav)) as w:
                panjang = w.getnframes() / w.getframerate()
            (FOLDER / f"contoh_{contoh.index(t)}.wav").write_bytes(wav)
            print(f"TTS {len(t)} huruf: {dt:.2f} dtk untuk {panjang:.1f} dtk suara", flush=True)
