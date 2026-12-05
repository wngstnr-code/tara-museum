"""Pengenal maksud pengunjung.

uv run python -m tara.maksud            # bandingkan model di data validasi
uv run python -m tara.maksud --ujian    # latih pemenang dengan semua data latih, nilai sekali di ujian
"""
import json
import pickle
import re
import sys
import time

import numpy as np

from tara.cari import AKAR

MAKSUD = ["koleksi", "kunjungan", "sapaan", "petugas", "luar_topik"]
LUAR = {11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60}
KOLEKSI = set(range(21, 41))
BERKAS_MODEL = AKAR / "data" / "maksud" / "model_makna.pkl"  # dipilih sebelum ujian: e5 + regresi logistik


def label_tanpa_jawaban(s: dict) -> str:
    n = int(s["id"].rsplit("-", 1)[1])
    return "luar_topik" if n in LUAR else "koleksi" if n in KOLEKSI else "kunjungan"


def normal(t: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", t.lower())).strip()


def data() -> dict[str, list[tuple[str, str]]]:
    hasil = {"latih": [], "uji": []}
    tulisan = json.loads((AKAR / "data" / "maksud" / "tulisan.json").read_text())
    for bagian, kelompok in (("latih", "latih"), ("uji", "uji")):
        for m, daftar in tulisan[kelompok].items():
            hasil[bagian] += [(t, m) for t in daftar]
    for f in sorted((AKAR / "data" / "soal").glob("*.json")):
        for s in json.loads(f.read_text()):
            if f.stem == "tanpa_jawaban":
                m = label_tanpa_jawaban(s)
            else:
                m = "kunjungan" if s["benda"] == "museum" else "koleksi"
            hasil["latih" if s["pembagian"] == "latihan" else "uji"].append((s["pertanyaan"], m))
    latih = {normal(t) for t, _ in hasil["latih"]}
    hasil["uji"] = [(t, m) for t, m in hasil["uji"] if normal(t) not in latih]  # cegah kebocoran
    return hasil


class ModelKata:
    """TF-IDF kata dan huruf, lalu regresi logistik."""
    nama = "kata (TF-IDF)"

    def latih(self, teks, label):
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.linear_model import LogisticRegression
        from sklearn.pipeline import make_pipeline, make_union
        self.m = make_pipeline(
            make_union(TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True),
                       TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True)),
            LogisticRegression(C=10, max_iter=2000, class_weight="balanced"))
        self.m.fit([normal(t) for t in teks], label)
        return self

    def tebak(self, teks):
        return list(self.m.predict([normal(t) for t in teks]))


class ModelMakna:
    """Vektor e5-small (model pencarian Tara), lalu regresi logistik."""
    nama = "makna (e5-small)"

    def _vektor(self, teks):
        from sentence_transformers import SentenceTransformer
        if not hasattr(self, "e5"):
            self.e5 = SentenceTransformer("intfloat/multilingual-e5-small")
        return self.e5.encode([f"query: {t}" for t in teks], normalize_embeddings=True)

    def latih(self, teks, label):
        from sklearn.linear_model import LogisticRegression
        self.m = LogisticRegression(C=10, max_iter=2000, class_weight="balanced").fit(self._vektor(teks), label)
        return self

    def tebak(self, teks):
        return list(self.m.predict(self._vektor(teks)))


class ModelIndoBERT:
    """IndoBERT dilatih ulang (fine-tune) untuk 5 maksud."""
    nama = "IndoBERT"
    SUMBER = "indobenchmark/indobert-base-p1"

    def latih(self, teks, label, putaran=6):
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer
        torch.manual_seed(0)
        self.alat = "mps" if torch.backends.mps.is_available() else "cpu"
        self.tok = AutoTokenizer.from_pretrained(self.SUMBER)
        self.m = AutoModelForSequenceClassification.from_pretrained(self.SUMBER, num_labels=len(MAKSUD)).to(self.alat)
        y = torch.tensor([MAKSUD.index(l) for l in label])
        opt = torch.optim.AdamW(self.m.parameters(), lr=3e-5, weight_decay=0.01)
        bobot = torch.tensor(len(y) / (len(MAKSUD) * np.bincount(y.numpy(), minlength=len(MAKSUD))), dtype=torch.float)
        rugi = torch.nn.CrossEntropyLoss(weight=bobot.to(self.alat))
        self.m.train()
        g = torch.Generator().manual_seed(0)
        for _ in range(putaran):
            for idx in torch.randperm(len(teks), generator=g).split(16):
                x = self.tok([teks[i] for i in idx], padding=True, truncation=True, max_length=64,
                             return_tensors="pt").to(self.alat)
                loss = rugi(self.m(**x).logits, y[idx].to(self.alat))
                loss.backward()
                opt.step()
                opt.zero_grad()
        return self

    def tebak(self, teks):
        import torch
        self.m.eval()
        hasil = []
        with torch.no_grad():
            for i in range(0, len(teks), 32):
                x = self.tok(teks[i:i + 32], padding=True, truncation=True, max_length=64,
                             return_tensors="pt").to(self.alat)
                hasil += [MAKSUD[j] for j in self.m(**x).logits.argmax(-1).tolist()]
        return hasil


def nilai(benar, tebak) -> dict:
    from sklearn.metrics import accuracy_score, f1_score
    per = f1_score(benar, tebak, labels=MAKSUD, average=None, zero_division=0)
    return {"macro_f1": round(float(np.mean(per)), 3), "akurasi": round(accuracy_score(benar, tebak), 3),
            **{m: round(float(f), 2) for m, f in zip(MAKSUD, per)}}


MODEL = [ModelKata, ModelMakna, ModelIndoBERT]

if __name__ == "__main__":
    from sklearn.model_selection import train_test_split

    from tara.pantau import Pekerjaan
    d = data()
    teks, label = zip(*d["latih"])
    print("latih:", len(d["latih"]), {m: label.count(m) for m in MAKSUD})
    ujian = "--ujian" in sys.argv
    if not ujian:
        tl, tv, ll, lv = train_test_split(list(teks), list(label), test_size=0.25, stratify=label, random_state=0)
        kerja = Pekerjaan("Pengenal maksud: membandingkan 3 model (validasi)", len(MODEL))
        for M in MODEL:
            kerja.sedang(f"Melatih {M.nama}")
            t = time.time()
            m = M().latih(tl, ll)
            tebak = m.tebak(tv)
            n = nilai(lv, tebak)
            salah = [f"{x} → {p} (benar: {b})" for x, p, b in zip(tv, tebak, lv) if p != b]
            print(M.nama, n, f"{time.time() - t:.0f} detik", *salah, sep="\n  ", flush=True)
            kerja.catat(M.nama, f"macro-F1 {n['macro_f1']}", "ok", time.time() - t)
        kerja.selesai(ringkas="Perbandingan selesai")
    else:
        teks_u, label_u = zip(*d["uji"])
        print("uji:", len(d["uji"]), {m: label_u.count(m) for m in MAKSUD})
        kerja = Pekerjaan("Pengenal maksud: nilai sekali di ujian", len(MODEL))
        for M in MODEL:
            kerja.sedang(f"Melatih {M.nama} dengan semua data latih")
            t = time.time()
            m = M().latih(list(teks), list(label))
            tebak = m.tebak(list(teks_u))
            n = nilai(label_u, tebak)
            salah = [f"{x} → {p} (benar: {b})" for x, p, b in zip(teks_u, tebak, label_u) if p != b]
            print(M.nama, n, *salah, sep="\n  ", flush=True)
            kerja.catat(M.nama, f"macro-F1 {n['macro_f1']}", "ok", time.time() - t)
            if M is ModelMakna:
                BERKAS_MODEL.write_bytes(pickle.dumps(m.m))
        kerja.selesai(ringkas="Ujian selesai")


class Pengenal:
    """Dipakai saat chat: e5 dari pencarian + regresi logistik yang sudah dilatih."""

    def __init__(self, e5):
        self.e5 = e5
        self.m = pickle.loads(BERKAS_MODEL.read_bytes())

    def kenali(self, tanya: str) -> tuple[str, float]:
        v = self.e5.encode([f"query: {tanya}"], normalize_embeddings=True)
        p = self.m.predict_proba(v)[0]
        i = int(np.argmax(p))
        return str(self.m.classes_[i]), float(p[i])
