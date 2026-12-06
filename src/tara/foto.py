"""Pengenal foto 10 benda koleksi.

uv run python -m tara.foto            # bandingkan model di validasi (data latih saja)
uv run python -m tara.foto --ujian    # latih model terpilih dengan semua data latih, nilai sekali di ujian
"""
import json
import pickle
import sys
from collections import Counter, defaultdict

import numpy as np

from tara.cari import AKAR
from tara.tambah_lain import KATEGORI as _LAIN_LATIH
from tara.tambah_lain import UJI as _LAIN_UJI
from tara.tambah_lain import UJI_LAMA as _LAIN_UJI_LAMA
from tara.unduh_foto import KOLEKSI

FOLDER = AKAR / "data" / "foto"
# Gelombang 1 sudah pernah dipakai menguji, jadi seluruhnya latih/validasi.
# Ujian baru hanya dari gelombang 2 (pengunggah yang tidak ada di gelombang 1).
# Benda lain ujian lama (kujang, tifa, kolintang, noken) sudah terlihat hasilnya, jadi sekarang ikut validasi.
# Begitu juga ujian gelombang 5 (balafon, ranat, talempong, kampilan, celurit).
LAIN_VALIDASI = ["canting", "moko", "sasando", "tau_tau", "kujang", "tifa", "kolintang", "noken", *_LAIN_UJI_LAMA]
LAIN_UJIAN = list(_LAIN_UJI)
MIRIP = 0.95  # foto ujian yang semirip ini dengan foto latih dianggap kembar
TIDAK_KENAL = "tidak_kenal"
BUKAN = "bukan_koleksi"  # kelas latihan untuk benda di luar koleksi
LAIN_LATIH = list(_LAIN_LATIH)
PAKAI_NEGATIF = True  # validasi (--negatif) dengan negatif mirip: lebih baik di semua tingkat kesalahan (mis. 73% vs 63% yakin&benar pada 5% salah)
MODEL = {"dinov2-small": "facebook/dinov2-small", "clip-b32": "openai/clip-vit-base-patch32"}
DIPAKAI = "dinov2-small"  # diisi setelah validasi, sebelum ujian
BERKAS_MODEL = FOLDER / "model_foto.pkl"


BUANG = set()
for _n in ("buang_ujian.json", "buang_2.json", "buang_3.json", "buang_4.json", "buang_5.json", "buang_6.json"):  # foto yang isinya bukan bendanya (dicek manual)
    if (FOLDER / _n).exists():
        BUANG |= set(json.loads((FOLDER / _n).read_text())["sha1"])


def daftar() -> list[dict]:
    semua = []
    for n in ("daftar.json", "daftar_2.json", "daftar_3.json", "daftar_4.json", "daftar_5.json", "daftar_6.json"):
        if (FOLDER / n).exists():
            semua += json.loads((FOLDER / n).read_text())
    return [f for f in semua if (AKAR / f["berkas"]).exists() and f["sha1"] not in BUANG]


def bagi(foto: list[dict]) -> dict[str, list[dict]]:
    """Gelombang 1 -> latih. Gelombang 2-3 per benda: separuh pengunggah -> ujian, sisanya latih."""
    hasil = {"latih": [], "ujian": [], "lain_latih": [], "lain_validasi": [], "lain_ujian": []}
    per_benda = defaultdict(list)
    for f in foto:
        per_benda[f["benda"]].append(f)
    for b, isi in per_benda.items():
        if b in LAIN_LATIH:
            hasil["lain_latih"] += isi
        elif b in LAIN_VALIDASI:
            hasil["lain_validasi"] += isi
        elif b in LAIN_UJIAN:
            hasil["lain_ujian"] += isi
        elif b in KOLEKSI:
            baru = [f for f in isi if f.get("gelombang", 1) >= 2]
            hasil["latih"] += [f for f in isi if f.get("gelombang", 1) == 1]
            hitung = Counter(f["pengunggah"] for f in baru)
            uji, n = set(), 0
            for u in sorted(hitung, key=lambda u: (hash_tetap(b + u), u)):
                if n >= len(baru) / 2:
                    break
                uji.add(u)
                n += hitung[u]
            for f in baru:
                hasil["ujian" if f["pengunggah"] in uji else "latih"].append(f)
    return hasil


def hash_tetap(t: str) -> int:
    import hashlib
    return int(hashlib.md5(t.encode()).hexdigest()[:8], 16)


class Penyandi:
    """Mengubah gambar menjadi vektor. Dipakai saat melatih dan di aplikasi, supaya caranya sama persis."""

    def __init__(self, nama: str):
        import torch
        self.torch = torch
        self.alat = "mps" if torch.backends.mps.is_available() else "cpu"
        if nama.startswith("clip"):
            from transformers import CLIPModel, CLIPProcessor
            self.proc = CLIPProcessor.from_pretrained(MODEL[nama])
            self.m = CLIPModel.from_pretrained(MODEL[nama]).to(self.alat).eval()
            self.clip = True
        else:
            from transformers import AutoImageProcessor, AutoModel
            self.proc = AutoImageProcessor.from_pretrained(MODEL[nama])
            self.m = AutoModel.from_pretrained(MODEL[nama]).to(self.alat).eval()
            self.clip = False

    def __call__(self, gambar: list) -> np.ndarray:
        torch = self.torch
        with torch.no_grad():
            x = self.proc(images=gambar, return_tensors="pt").to(self.alat)
            if self.clip:
                o = self.m.get_image_features(**x)
                v = o if isinstance(o, torch.Tensor) else o.pooler_output
            else:
                h = self.m(**x).last_hidden_state
                v = torch.cat([h[:, 0], h[:, 1:].mean(1)], dim=1)
        return v.float().cpu().numpy()


def normal(v: np.ndarray) -> np.ndarray:
    return v / np.linalg.norm(v, axis=1, keepdims=True)


def fitur(nama: str, foto: list[dict]) -> np.ndarray:
    """Vektor gambar (disimpan di cache per sha1)."""
    from PIL import Image
    cache_f = FOLDER / f"fitur_{nama}.npz"
    cache = dict(np.load(cache_f)) if cache_f.exists() else {}
    kurang = [f for f in foto if f["sha1"] not in cache]
    if kurang:
        sandi = Penyandi(nama)
        for i in range(0, len(kurang), 16):
            kel = kurang[i:i + 16]
            v = sandi([Image.open(AKAR / f["berkas"]).convert("RGB") for f in kel])
            for f, vv in zip(kel, v):
                cache[f["sha1"]] = vv
        np.savez(cache_f, **cache)
    return normal(np.stack([cache[f["sha1"]] for f in foto]))


def buang_mirip(latih_v, uji_v, uji):
    sim = (uji_v @ latih_v.T).max(1)
    jaga = sim < MIRIP
    return [f for f, j in zip(uji, jaga) if j], uji_v[jaga], int((~jaga).sum())


def pengklasifikasi():
    from sklearn.linear_model import LogisticRegression
    return LogisticRegression(C=2, max_iter=3000, class_weight="balanced")


def batas_terbaik(prob_kenal, benar_kenal, prob_lain) -> float:
    """Batas yakin: rata-rata (foto koleksi ditebak benar) dan (foto lain ditolak) paling tinggi."""
    terbaik, t_best = -1, 0.5
    for t in np.arange(0.2, 0.95, 0.01):
        skor = np.mean((prob_kenal >= t) & benar_kenal) / 2 + np.mean(prob_lain < t) / 2
        if skor > terbaik:
            terbaik, t_best = skor, float(t)
    return round(t_best, 2)


LAIN_RAGU_MAKS, TOP2_RAGU_MIN = 0.20, 0.85


def batas_ragu(prob, y, kelas, prob_lain, batas) -> float:
    """Batas bawah pita "mungkin ini ...?": serendah mungkin, asal benda lain yang masuk pita
    paling banyak 20% dan foto koleksi di pita paling sedikit 85% benar di dua tebakan teratas."""
    atas, top2 = prob.max(1), kelas[np.argsort(prob, 1)[:, ::-1][:, :2]]
    for t in np.arange(0.20, batas, 0.05):
        di = (atas >= t) & (atas < batas)
        lain = np.mean((prob_lain >= t) & (prob_lain < batas))
        if di.any() and lain <= LAIN_RAGU_MAKS and np.mean((top2[di] == y[di, None]).any(1)) >= TOP2_RAGU_MIN:
            return round(float(t), 2)
    return batas


KELAS = np.array(sorted(KOLEKSI))


def prob_koleksi(m, X) -> np.ndarray:
    """Peluang 10 benda koleksi saja (kolom kelas BUKAN dibuang), urut seperti KELAS."""
    return m.predict_proba(X)[:, [list(m.classes_).index(k) for k in KELAS]]


def latih(X, y, grup, Xn, gn, Xl, negatif: bool):
    """Validasi silang (foto koleksi) -> batas yakin & batas ragu, lalu model akhir dari semua data latih."""
    from sklearn.model_selection import StratifiedGroupKFold
    if negatif and len(Xn):
        XA, yA, gA = np.vstack([X, Xn]), np.concatenate([y, [BUKAN] * len(Xn)]), np.concatenate([grup, gn])
    else:
        XA, yA, gA = X, y, grup
    prob = np.zeros((len(y), len(KELAS)))
    for tr, va in StratifiedGroupKFold(5, shuffle=True, random_state=0).split(XA, yA, gA):
        mm = pengklasifikasi().fit(XA[tr], yA[tr])
        va = va[va < len(y)]
        prob[va] = prob_koleksi(mm, XA[va])
    m = pengklasifikasi().fit(XA, yA)
    pl = prob_koleksi(m, Xl).max(1)
    t = batas_terbaik(prob.max(1), KELAS[prob.argmax(1)] == y, pl)
    return m, prob, t, batas_ragu(prob, y, KELAS, pl, t), pl


def tingkat(atas, t, tr) -> np.ndarray:
    return np.where(atas >= t, "yakin", np.where(atas >= tr, "ragu", TIDAK_KENAL))


def yakin_benar_pada(prob, y, pl, salah_maks) -> float:
    """Persen foto koleksi yang yakin & benar, bila batas dipasang supaya benda lain yang lolos <= salah_maks."""
    for t in np.arange(0.2, 1.0, 0.005):
        if np.mean(pl >= t) <= salah_maks:
            return float(np.mean((prob.max(1) >= t) & (KELAS[prob.argmax(1)] == y)))
    return 0.0


def ringkas(label, tebak) -> dict:
    label, tebak = np.array(label), np.array(tebak)
    per = {b: f"{int((tebak[label == b] == b).sum())}/{int((label == b).sum())}" for b in sorted(set(label))}
    return {"benar": f"{int((label == tebak).sum())}/{len(label)}", "persen": round(float(np.mean(label == tebak)) * 100, 1), **per}


if __name__ == "__main__":
    from sklearn.model_selection import StratifiedGroupKFold

    from tara.pantau import Pekerjaan
    b = bagi(daftar())
    print({k: len(v) for k, v in b.items()})
    print("ujian per benda:", dict(Counter(f["benda"] for f in b["ujian"])))
    y = np.array([f["benda"] for f in b["latih"]])
    grup = np.array([f["pengunggah"] for f in b["latih"]])
    Xn = fitur(DIPAKAI, b["lain_latih"]) if b["lain_latih"] else np.zeros((0, 768))
    gn = np.array([f["pengunggah"] for f in b["lain_latih"]])
    if "--negatif" in sys.argv:
        # validasi saja: apakah kelas "bukan koleksi" membantu?
        X, Xl = fitur(DIPAKAI, b["latih"]), fitur(DIPAKAI, b["lain_validasi"])
        print("contoh bukan koleksi:", dict(Counter(f["benda"] for f in b["lain_latih"])))
        for neg in (False, True):
            m, prob, t, tr, pl = latih(X, y, grup, Xn, gn, Xl, neg)
            ting, ting_l = tingkat(prob.max(1), t, tr), tingkat(pl, t, tr)
            benar = KELAS[prob.argmax(1)] == y
            print(f"negatif={neg}: batas {t}/{tr} | koleksi benar {benar.mean():.1%}, yakin&benar {np.mean((ting == 'yakin') & benar):.0%}, "
                  f"tidak kenal {np.mean(ting == TIDAK_KENAL):.0%} | benda lain ({len(pl)}): yakin {np.mean(ting_l == 'yakin'):.0%}, "
                  f"ragu {np.mean(ting_l == 'ragu'):.0%}, tidak kenal {np.mean(ting_l == TIDAK_KENAL):.0%}", flush=True)
            print("   yakin&benar pada salah benda lain 0/2.5/5/10%:",
                  [f"{yakin_benar_pada(prob, y, pl, s):.0%}" for s in (0, 0.025, 0.05, 0.10)])
            lv = np.array([f["benda"] for f in b["lain_validasi"]])
            print("   benda lain yakin per benda:", {k: f"{int((ting_l[lv == k] == 'yakin').sum())}/{int((lv == k).sum())}" for k in LAIN_VALIDASI})
    elif "--ujian" not in sys.argv:
        kerja = Pekerjaan("Pengenal foto: membandingkan model (validasi)", len(MODEL))
        for nama in MODEL:
            kerja.sedang(f"Menghitung vektor gambar dengan {nama}")
            X, Xl = fitur(nama, b["latih"]), fitur(nama, b["lain_validasi"])
            prob = np.zeros((len(y), len(KOLEKSI)))
            for tr, va in StratifiedGroupKFold(5, shuffle=True, random_state=0).split(X, y, grup):
                m = pengklasifikasi().fit(X[tr], y[tr])
                prob[va] = m.predict_proba(X[va])[:, [list(m.classes_).index(k) for k in sorted(KOLEKSI)]]
            kelas = np.array(sorted(KOLEKSI))
            tebak = kelas[prob.argmax(1)]
            m = pengklasifikasi().fit(X, y)
            t = batas_terbaik(prob.max(1), tebak == y, m.predict_proba(Xl).max(1))
            hasil = ringkas(y, tebak)
            tolak = float(np.mean(m.predict_proba(Xl).max(1) < t))
            print(nama, hasil, f"batas={t}", f"benda lain ditolak={tolak:.0%}",
                  f"koleksi lolos batas & benar={np.mean((prob.max(1) >= t) & (tebak == y)):.0%}", flush=True)
            kerja.catat(nama, f"{hasil['persen']}% benar (validasi)", "ok", 0)
        kerja.selesai(ringkas="Perbandingan selesai")
    else:
        kerja = Pekerjaan(f"Pengenal foto: nilai sekali di ujian ({DIPAKAI})", 1)
        X = fitur(DIPAKAI, b["latih"])
        Xu, Xl, Xlu = fitur(DIPAKAI, b["ujian"]), fitur(DIPAKAI, b["lain_validasi"]), fitur(DIPAKAI, b["lain_ujian"])
        uji, Xu, kembar = buang_mirip(X, Xu, b["ujian"])
        m, prob, t, tr, _ = latih(X, y, grup, Xn, gn, Xl, PAKAI_NEGATIF)
        yu = np.array([f["benda"] for f in uji])
        pu = prob_koleksi(m, Xu)
        atas, top2 = pu.max(1), KELAS[np.argsort(pu, 1)[:, ::-1][:, :2]]
        tebak = np.where(atas >= t, top2[:, 0], TIDAK_KENAL)
        print(f"kembar dibuang dari ujian: {kembar}; negatif: {PAKAI_NEGATIF}; batas yakin {t}, batas ragu {tr}")
        print("dengan batas:", ringkas(yu, tebak))
        print("tanpa batas :", ringkas(yu, top2[:, 0]))
        ting = tingkat(atas, t, tr)
        yakin, ragu = ting == "yakin", ting == "ragu"
        print(f"tiga tingkat ({len(yu)} foto koleksi): yakin {yakin.sum()} (benar {int((top2[yakin, 0] == yu[yakin]).sum())}), "
              f"ragu {ragu.sum()} (benar di 2 teratas {int((top2[ragu] == yu[ragu, None]).any(1).sum())}), "
              f"tidak kenal {(ting == TIDAK_KENAL).sum()}")
        ting_l = tingkat(prob_koleksi(m, Xlu).max(1), t, tr)
        print(f"benda lain ({', '.join(LAIN_UJIAN)}; {len(ting_l)}): yakin {(ting_l == 'yakin').sum()}, "
              f"ragu {(ting_l == 'ragu').sum()}, tidak kenal {(ting_l == TIDAK_KENAL).sum()}")
        pl_u = prob_koleksi(m, Xlu)
        lu = np.array([f["benda"] for f in b["lain_ujian"]])
        print("   per benda (yakin/ragu/jumlah):", {k: f"{int((ting_l[lu == k] == 'yakin').sum())}/{int((ting_l[lu == k] == 'ragu').sum())}/{int((lu == k).sum())}" for k in LAIN_UJIAN})
        lolos = [(f["benda"], str(KELAS[p.argmax()]), round(float(p.max()), 2), f["berkas"]) for f, p, g in zip(b["lain_ujian"], pl_u, ting_l) if g == "yakin"]
        print("benda lain lolos yakin:", *lolos, sep="\n  ")
        salah = [(f["benda"], str(p), round(float(q), 2), f["berkas"]) for f, p, q in zip(uji, tebak, atas) if p != f["benda"]]
        print("salah:", *salah, sep="\n  ")
        (FOLDER / "hasil_ujian_foto_5.json").write_text(json.dumps({"batas": t, "batas_ragu": tr, "negatif": PAKAI_NEGATIF, "salah": salah, "benda_lain_lolos": lolos}, ensure_ascii=False, indent=1))
        BERKAS_MODEL.write_bytes(pickle.dumps({"model": m, "batas": t, "batas_ragu": tr, "nama": DIPAKAI}))
        kerja.catat(DIPAKAI, f"{ringkas(yu, tebak)['persen']}% benar (ujian)", "ok", 0)
        kerja.selesai(ringkas="Ujian selesai")
