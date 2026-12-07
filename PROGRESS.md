# Progres Tara

Terakhir diperbarui: 6 Desember 2026 (sore)

**Posisi sekarang: tahap 10 selesai. Berikutnya tahap 11 (penggabungan). Aplikasi: http://127.0.0.1:8010. Pantauan: http://localhost:8001**

Tanda: ✅ selesai · 🔄 dikerjakan · ⬜ belum

| | Tahap | Hasil akhirnya |
|---|---|---|
| ✅ | 1. Kerangka proyek | Proyek bisa dijalankan |
| ✅ | 2. Data foto | Daftar foto untuk 10 benda |
| ✅ | 3. Dokumen | Bahan jawaban Tara |
| ✅ | 4. Pencarian | Tara menemukan sumber yang tepat |
| ✅ | 5. Chat | Tara bisa diajak mengobrol |
| ✅ | 6. Pengenal maksud | Tara paham keinginan pengunjung |
| ✅ | 7. Penolakan jawaban | Tara berani bilang "tidak tahu" |
| ✅ | 8. Pengenal foto | Tara mengenali 10 benda |
| ✅ | 9. Suara | Tara mendengar dan berbicara |
| ✅ | 10. Avatar | Tara punya wajah dan gerak bibir |
| ⬜ | 11. Penggabungan | Semua menjadi satu aplikasi |
| ⬜ | 12. Pengujian | Laporan dengan angka nyata |
| ⬜ | 13. Portofolio | Siap dipakai mendaftar |
| ⬜ | 14. Deploy | Tara bisa dicoba orang lain lewat tautan |

## ✅ 1. Kerangka proyek
Menyiapkan folder, alat, dan tes otomatis.
- [x] Susunan folder
- [x] Alat Python
- [x] Tes otomatis

## ✅ 2. Data foto
Mencari foto yang izinnya jelas, lalu memilih 10 benda.
- [x] Mengambil keterangan 1.662 foto dari 14 calon benda
- [x] Menyaring foto menurut format, ukuran, dan izin
- [x] Memilih 10 benda

Catatan: fotonya belum diunduh. Itu bagian dari tahap 8.

## ✅ 3. Dokumen
Menyiapkan bacaan yang menjadi sumber jawaban Tara.
- [x] Mengambil artikel
- [x] Membersihkan teks dan menahan isi meragukan
- [x] Menambah artikel supaya Tara tahu lebih banyak
- [x] Menulis info kunjungan museum fiktif

Catatan: fakta di artikel belum diperiksa satu per satu.

## ✅ 4. Pencarian
Membuat Tara menemukan bacaan yang cocok dengan pertanyaan.
- [x] Memotong dokumen jadi 353 bagian pendek
- [x] Membuat pencarian kata
- [x] Membuat pencarian makna
- [x] Menulis 300 soal uji
  - [x] 20 soal museum
  - [x] 60 soal tanpa jawaban (dipakai di tahap 7)
  - [x] 180 soal tentang 10 benda
  - [x] 40 soal dari user dan teman (35 ada jawabannya, 5 tidak)
- [x] Membandingkan versi pertama dengan 80 soal latihan
  - Kata: 63/80 · Makna: 67/80 · Gabungan: 65/80
- [x] Memperbaiki sampai minimal 72/80 di soal latihan (hasil: 74/80)
  - Pilihan: multilingual-e5-small + pemeriksa kedua
  - Model e5-base juga 74/80, jadi model kecil dipertahankan
- [x] Memperbaiki info museum (soal latihan: 77/80; pertanyaan pendek baru: 9/12)
- [x] Menilai sekali dengan 155 soal ujian: 138 benar (89,0%)
  - Soal AI: 110/120 · Soal manusia: 28/35
  - Target 90% (140/155) BELUM tercapai, kurang 2 soal
  - 4 soal manusia menanyakan fakta yang juga ada di soal latihan

- [x] Mencoba 6 variasi (calon 20/30/40, tambahan hasil pencarian kata 0/5/10): soal latihan tidak berubah sama sekali (77/80, top-1 72, MRR 0,933). Soal latihan sudah jenuh, tidak bisa membedakan perbaikan.

Selesai jika: sumber yang benar masuk 3 teratas pada 90% soal ujian (140 dari 155).
Keputusan user (5 Des): terima 89% dan lanjut; diuji ulang di tahap 12.

## ✅ 5. Chat
Membuat Tara menjawab dan menunjukkan sumbernya.
- [x] Memilih layanan AI: Gemini 3.5 Flash-Lite
- [x] Menyusun jawaban dari sumber (21/21 benar saat Gemini membalas; 9/30 tidak dibalas)
- [x] Memahami pertanyaan lanjutan (aturan sederhana)
- [x] Mengatasi layanan AI yang sering sibuk: GLM-4.5-Flash (Z.ai, gratis) utama, Gemini cadangan
  - 30 soal baru dengan GLM: 20/20 terjawab benar, 9/10 ditolak benar, 1 gagal terbaca (sudah diperbaiki); waktu tengah 2,3 detik (Gemini 9,7)
  - 6 soal lama: keris, rencong, bambu, mandau-parang terjawab; wayang kulit dan tokoh wayang golek ditolak
  - Risiko: Z.ai mengumumkan GLM-4.5-Flash akan dipensiunkan; GLM-4.7-Flash sering sibuk
- [x] Membuat halaman chat
- [x] User mencoba chat: "kamu siapa" dan "ini museum apa" salah → ditambah info museum dan Tara
  - Layanan kini dipanggil bersamaan, jawaban tercepat dipakai: 30 soal baru 30/30 benar, waktu tengah 2,1 detik, terlama 5,5
  - Pencarian soal latihan tetap 77/80
  - Tara tidak lagi memperkenalkan diri di jawaban yang tidak menanyakannya
- [x] Tahap 5 dinyatakan aman oleh user

## ✅ 6. Pengenal maksud
Melatih AI membedakan pertanyaan, sapaan, dan permintaan petugas.
5 maksud: koleksi, kunjungan, sapaan, petugas, luar_topik.
- [x] Membuat data: 310 latih, 310 ujian (soal lama + contoh tulisan tangan di data/maksud/tulisan.json)
- [x] Melatih 3 model, dipilih dari validasi (25% data latih): TF-IDF 0,81 · e5 0,92 · IndoBERT 0,94
- [x] Dipakai: e5 + regresi logistik (dipilih SEBELUM ujian; tanpa model tambahan, ringan untuk RAM 8 GB)
- [x] Nilai sekali di ujian (macro-F1): TF-IDF 0,83 · **e5 0,91** · IndoBERT 0,98
- [x] Pertanyaan kunjungan hanya dicarikan di info museum ("ada wc?" kini benar)
- [x] Sapaan, petugas, dan luar topik dijawab tanpa layanan AI; bila ragu (yakin < 0,6) tetap dicarikan jawaban
- [x] 261 pertanyaan berjawaban: 0 tersesat ke sapaan/petugas/luar topik

Catatan jujur: data latih dan ujian sama-sama tulisanku (AI), jadi angka ujian kemungkinan lebih tinggi dari kenyataan.

Selesai jika: nilai macro-F1 minimal 0,85.

## ✅ 7. Penolakan jawaban
Mengatur kapan Tara harus bilang "tidak tahu".
- [x] Soal tanpa jawaban: 60 (20 latihan, 40 ujian), diuji lewat seluruh alur chat
- [x] Latihan: 20/20 ditolak, jadi batas yakin tambahan tidak diperlukan
- [x] Ujian (sekali): **40/40 ditolak (100%)**; 6 lewat pengenal maksud (luar topik), 34 lewat AI
- [x] Pembanding soal berjawaban: 20/20 terjawab benar, 10/10 tanpa jawaban ditolak
- [x] Memperbaiki bug: AI kadang menulis nomor sumber sebagai teks ("1"), jawaban benar ikut dibuang
  (contoh: "Asep Sunandar lahir kapan?"). Hasil "tidak tahu" di uji tahap 5 bisa jadi sebagian karena bug ini.
- [x] Mengarahkan pengunjung ke petugas (pesan "tidak tahu" dan maksud petugas)

Catatan jujur: 60 soal tanpa jawaban ditulis AI; pertanyaan asli pengunjung bisa lebih licin.

Selesai jika: 85% soal tanpa jawaban ditolak.

## ✅ 8. Pengenal foto
Melatih AI mengenali benda dari gambar.
- [x] Mengunduh dan melihat foto (Commons, Openverse, Europeana, Met), semua dicek lewat lembar kontak
- [x] Membuang foto salah dan kembar
- [x] Membagi data latihan dan ujian (dibagi per pengunggah; foto ujian yang mirip foto latih dibuang)
- [x] Melatih model (DINOv2-small + regresi logistik; dipilih di validasi, bukan di ujian)
- [x] Menguji foto benda lain
- [x] Menyambung ke aplikasi: unggah foto → "Tampaknya ini X" / "Mungkin ini A? bisa juga B" / "belum kenal"
- [x] Contoh "bukan koleksi" yang mirip (gamelan berbilah, xilofon, badik, golok, pedang, katana, talwar)
- Ditunda: pedang/pisau lain masih kadang tertebak keris atau rencong (dicatat sebagai kelemahan)

Hasil ujian terakhir (6 Des, model dengan contoh "bukan koleksi"):
- 92 foto koleksi dari pengunggah lain: 81 dijawab yakin dan benar (88%), 9 ragu (semuanya benar di 2 tebakan teratas), 1 belum kenal, 1 salah
- Tanpa batas penolakan: 88/92 benar (95,7%)
- 21 foto benda lain baru (kukri, panabas): 4 lolos yakin; model sebelumnya 10
- Alat musik berbilah (gambang, kolintang, balafon) kini umumnya ditolak

Catatan:
- Ujian benda lain sudah dipakai tiga kali (kujang/tifa/kolintang/noken → balafon/ranat/talempong/kampilan/celurit → kukri/panabas). Yang sudah terlihat dipindah ke validasi.
- Kelemahan: kampilan (pedang Filipina) masih 6/12 tertebak keris di validasi. Ondel-ondel dan kendang datanya sedikit.
- Kategori "Kalis" di Commons ternyata foto pemandangan, jadi dibuang.

Selesai jika: 85% foto dari sumber lain ditebak benar. (Tercapai: 95,7% tanpa batas, 88% yakin dan benar.)

## ✅ 9. Suara
Mengubah ucapan jadi teks, dan jawaban jadi suara.
- [x] Suara ke teks: whisper large-v3-turbo; di Mac lewat mlx-whisper, di komputer lain faster-whisper
  - Dipilih di 80 rekaman FLEURS bahasa Indonesia (CC-BY 4.0): tiny 62%, base 41%, small 20%, medium 10,5%, turbo 7,1% kata salah
  - Ujian sekali di 176 rekaman lain: 5,7% kata salah, median 2,7 dtk untuk rekaman ±11 dtk
  - Ganti ke mlx-whisper (model sama): tetap 5,7%, median 1,3 dtk; rekaman 3 dtk ±1,1 dtk
  - Model suara dipanaskan saat server menyala supaya pengunjung pertama tidak menunggu
  - Uji kedua user: dengar 18–24 dtk karena RAM 8 GB penuh (server 4,4 GB, swap hampir habis)
  - Perbaikan memori: cache MLX dibatasi + turbo 4-bit (8,3% vs 6,8% kata salah di 80 rekaman "pilih"); server jadi 2,9 GB, rekaman 3 dtk ±1,15 dtk
- [x] Teks ke suara: MMS-TTS bahasa Indonesia (Meta, CC-BY-NC 4.0). Piper tidak dipakai karena lisensi suaranya tidak jelas
  - Angka, jam, rupiah, dan singkatan diubah jadi kata (kosakata model tidak punya angka 3/7/8/9 dan tanda baca)
  - ±10x lebih cepat dari panjang suaranya
- [x] Tombol "Bicara" di aplikasi: rekam → teks → jawaban dibacakan per kalimat; rekaman tidak disimpan
- [x] Mengukur kecepatan dengan suara sungguhan (sasaran median 4 dtk sampai suara mulai)
  - Uji pertama user (faster-whisper): dengar 5–8 dtk, total 8–14 dtk → penyebab: whisper memproses jendela 30 dtk dan model belum panas
- Uji ketiga user: total 4,6 dtk (pertanyaan pertama), 9–11,5 dtk (lainnya); "siapa kamu?" ditolak → diperbaiki: pertanyaan identitas diarahkan ke info museum (soal uji tolak tidak terpengaruh)
- Uji keempat user: total 14,6 dtk lagi. Server 2,7 GB tapi hanya ±16 MB yang ada di RAM (sisanya di swap): di laptop 8 GB waktu naik-turun tergantung aplikasi lain yang terbuka
- Ditunda untuk ditinjau ulang: kecepatan suara di laptop 8 GB (sasaran 4 dtk baru tercapai sesekali, mis. 4,6 dtk)
- [x] Halaman rekam soal (http://127.0.0.1:8010/rekam, hanya dari laptop ini): 22 soal pendek dari bagian ujian
- [x] Skrip ujian ujung ke ujung: `uv run python -m tara.suara --user` (kata salah, nama koleksi tertangkap, waktu tiap tahap)
- [x] Penjaga panas: model dipakai kecil-kecilan tiap 45 dtk diam supaya tidak terdorong ke swap
- [x] Putaran 1 (22 rekaman user, dipakai memilih): tanpa petunjuk 18,7% kata salah, nama koleksi 8/17;
  dengan petunjuk nama koleksi untuk whisper 13,4%, 13/17 (model penuh + petunjuk 13,4%, 14/17 → tetap 4-bit demi memori).
  Waktu: median total 3,6–4,3 dtk (dengar ±1,2 · jawab 1,5–1,9 · mulai bicara ±0,7); bagian "jawab" naik-turun karena layanan AI luar
- [x] Putaran 2 (22 soal lain, ujian akhir sekali, suara user):
  - Median dari selesai bicara sampai suara Tara mulai: 3,8 dtk (sasaran 4 dtk ✅); 13/22 di bawah 4 dtk
    (dengar 1,3 · jawab 1,5 · mulai bicara 0,9; terlama 7,0 dtk saat layanan AI lambat)
  - Kata salah 19,6% (sebagian karena salah ketik di soal acuan: "kerris", "yg", "punakwan"); nama koleksi 13/17
  - Kelemahan: kata langka/daerah (Buleleng, asoq, landung, Banyuwangi) dan ondel-ondel kadang salah ditangkap
- Catatan: laptop 8 GB; waktu naik-turun bila aplikasi lain berat. Rekaman user ada di data/suara/user (tidak ikut git)

Catatan: FLEURS berisi kalimat berita umum, bukan pertanyaan museum; nama koleksi diuji lewat rekaman user (putaran 1 dan 2).

## ✅ 10. Avatar

- Dilihat dulu 11 calon tokoh CC0 dari 100Avatars (halaman `/pilih-avatar`); tidak ada yang terasa Indonesia.
- **Keputusan user: tokoh minifig laki-laki berbatik, dari pustaka LDraw.**
- [x] Part minifig LDraw (63 berkas, 340 KB, CC BY 2.0) di `src/tara/web/ldraw/`, atribusi di `CATATAN.txt`
- [x] `src/tara/web/tokoh.js`: rakitan minifig, batik kawung (digambar di kanvas), peci, wajah kanvas
  (kedip, mulut membuka mengikuti keras-lemah suara), gerak diam, lengan & kepala bergerak saat bicara
- [x] Halaman pratinjau `/tokoh` (tombol Coba bicara)
- [x] Dipasang di halaman utama: berdiri di kiri chat (layar lebar), menempel di atas (HP);
  mulut bergerak saat jawaban dibacakan (suara dialirkan ke penganalisis audio; bila gagal suara tetap jalan tanpa gerak bibir)
  - Diuji di browser: penganalisis menerima suara (keras suara 0,1–0,25 saat bicara), mulut membuka; tampilan HP 390 px dicek
  - Jawaban hanya dibacakan untuk pertanyaan lewat suara (seperti rancangan tahap 9)
- Catatan: bentuk minifig adalah merek dagang LEGO; aman untuk purwarupa nonkomersial, jangan pakai nama "LEGO"

## ⬜ 11. Penggabungan
Menyatukan chat, foto, suara, dan avatar.
- [ ] Menghubungkan semua bagian
- [ ] Mengatasi bagian yang gagal

## ⬜ 12. Pengujian
Mengukur ketepatan dan kecepatan aplikasi.
- [ ] Menguji setiap bagian
- [ ] Menguji aplikasi utuh
- [ ] Menulis kelemahannya

## ⬜ 13. Portofolio
Membuat proyek mudah dipahami orang lain.
- [ ] Merapikan README
- [ ] Mencantumkan sumber dan izin
- [ ] Merekam video 2 menit

## ⬜ 14. Deploy
Membuat Tara bisa dicoba lewat tautan (dikerjakan setelah tahap 11–13, supaya yang tayang versi rapi).
Rencana: Hugging Face Spaces (Docker, CPU gratis); Space tidur bila lama tak dipakai (bangun ±1 menit).
- [ ] Dockerfile (dengar pakai faster-whisper CPU, karena mlx hanya jalan di Mac)
- [ ] Kunci API Z.ai & Gemini sebagai rahasia Space, bukan di kode
- [ ] Batas pemakaian per pengunjung (lindungi kuota API)
- [ ] Mengukur ulang kecepatan di CPU server; pilih ukuran whisper yang masih masuk akal
- [ ] Halaman lokal-saja (/rekam, /pilih-avatar) tetap tertutup
- Catatan: demo gratis nonkomersial (MMS-TTS CC-BY-NC, bentuk minifig merek LEGO)

