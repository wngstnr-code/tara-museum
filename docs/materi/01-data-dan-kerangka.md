# 01. Data dan kerangka

## 1. Metadata
Metadata adalah data tentang data. Untuk foto: ukuran, pembuat, lisensi, tautan.
Kita memeriksanya dulu supaya foto yang tidak layak tidak perlu diunduh.
Kode: src/tara/commons.py

## 2. Data mentah dan data olahan
Data mentah disimpan apa adanya; hasil saring dihitung darinya. Jika aturan
berubah, saring ulang tanpa mengambil ulang.
Kode: data/mentah/ (mentah), src/tara/saring.py (aturan)

## 3. Dapat diulang (reproducible)
Langkah yang sama pada data dan aturan yang sama memberi hasil yang sama.
Isi Commons dapat berubah, jadi salinan mentah kita menjadi patokan.
Kode: pyproject.toml dan uv.lock mengunci alat.

## 4. Pemisahan tugas
Satu bagian untuk satu tugas: mengambil, menyaring, menampilkan. Kesalahan lebih
mudah dicari. Ini gagasan yang sama dengan menguji tahap pipeline terpisah.
Kode: commons.py, saring.py, inventaris.py

## 5. Tes kode vs evaluasi model
Tes kode: aturan pasti, hasil benar/salah. Evaluasi model: performa berupa angka
pada data baru. Kode yang lulus tes belum tentu menghasilkan model yang bagus.
Kode: tests/test_saring.py

## Periksa pemahaman
1. Tara salah menjawab. Kenapa pengujian terpisah membantu?
2. Kenapa data mentah tidak langsung ditimpa hasil saringan?
3. Semua tes kode lulus, apakah model pasti bagus? Kenapa?
