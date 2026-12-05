from tara import pantau


def test_pekerjaan_tampil(tmp_path, monkeypatch):
    monkeypatch.setattr(pantau, "FOLDER", tmp_path)
    k = pantau.Pekerjaan("Uji", 2)
    k.catat("q", "a", "ai", 1.23)
    d = pantau.data()["kerja"][0]
    assert d["status"] == "berjalan" and d["baris"][0]["detik"] == 1.2
    k.selesai()
    assert pantau.data()["kerja"][0]["status"] == "selesai"


def test_pekerjaan_mati_tampil_terhenti(tmp_path, monkeypatch):
    monkeypatch.setattr(pantau, "FOLDER", tmp_path)
    monkeypatch.setattr(pantau, "hidup", lambda pid: False)
    pantau.Pekerjaan("Uji", 1)
    assert pantau.data()["kerja"][0]["status"] == "terhenti"


def test_tahapan():
    assert pantau.tahapan("| ✅ | 1. Kerangka | Jadi |\n")[0]["nama"] == "1. Kerangka"
