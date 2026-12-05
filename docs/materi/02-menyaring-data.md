# 02. Menyaring data

1. Garbage in, garbage out: data buruk menghasilkan model buruk.
2. Kriteria kelayakan ditulis sebagai aturan: format, ukuran, lisensi.
   CC BY: sebut pembuat. SA: turunan karya dibagikan dengan lisensi sejenis.
   NC: nonkomersial. ND: versi ubahan tidak boleh dibagikan. NC/ND dihindari.
3. Hash: sidik jari file. SHA-1 sama praktis berarti file sama di sini, tetapi
   foto yang diubah ukurannya mendapat hash berbeda. Perceptual hash membandingkan
   kemiripan tampilan; dipakai setelah foto diunduh (checkpoint 12).
4. Data leakage: informasi data uji bocor ke latihan, misalnya lewat foto kembar.
   Nilai uji menjadi terlalu tinggi.
5. Bias sumber dan shortcut learning: model memakai petunjuk kebetulan, misalnya
   latar pengunggah, bukan bentuk benda. Karena itu porsi_terbesar dihitung.

## Periksa pemahaman
1. Kenapa foto kembar di latih dan uji membuat nilai menipu?
2. Kenapa SHA-1 tidak menangkap foto sama yang diperkecil?
3. 78% foto mandau dari satu pengunggah. Apa yang mungkin dipelajari model?
