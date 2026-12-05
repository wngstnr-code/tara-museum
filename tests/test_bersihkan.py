from tara.bersihkan import bersihkan, rapikan


def test_buang_referensi_dan_pertahankan_isi():
    isi = "Isi pembuka yang cukup panjang supaya tetap disimpan di sini."
    hasil, ditahan = bersihkan("gong", isi + "\n\n== Referensi ==\nTautan luar yang cukup panjang dan tidak berguna.")
    assert hasil == [{"judul": "Ringkasan", "teks": isi}]
    assert ditahan == 0


def test_tahan_paragraf():
    hasil, ditahan = bersihkan("mandau", "Suku Dayak dengan senjata Mandau klaim yang perlu diperiksa.")
    assert hasil == [] and ditahan == 1


def test_rapikan():
    assert rapikan("Besi  lentur.[1]") == "Besi lentur."
