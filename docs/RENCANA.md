# Rencana Tara

Asumsi: dikerjakan sendiri, Python menengah, pengalaman AI belum diketahui, sekitar 10 jam per minggu, 6 minggu,
Mac M3 RAM 8 GB, biaya serendah mungkin. Sesuaikan jika keliru.

Konsep: museum fiktif berisi 10 JENIS benda budaya Indonesia (misalnya keris,
angklung), bukan 10 benda tertentu di satu museum.

## Alur
Kamera/mikrofon -> kenali koleksi dan ubah suara jadi teks -> tentukan maksud
-> cari dokumen -> susun jawaban -> ubah jadi suara -> avatar berbicara

## Fitur
### Wajib
- Chat tentang 10 koleksi dan info kunjungan, jawaban disertai sumber
- Menolak menjawab jika sumber tidak ada, lalu mengarahkan ke petugas
- Model pengenal maksud: koleksi, info_kunjungan, sapaan, minta_petugas, di_luar_topik
- Model pengenal 10 koleksi dari foto, dengan hasil "tidak dikenali"
- Input suara, output suara Indonesia
- Avatar 3D dengan gerak bibir
- Pertanyaan lanjutan, misalnya "itu dibuat tahun berapa?"
- Laporan pengujian

### Tambahan (hanya jika yang wajib selesai)
- Menyapa saat wajah terdeteksi
- Ekspresi avatar
- Memotong ucapan avatar
- Bahasa Inggris

### Tidak dibuat
Pengenalan identitas wajah, login, pembayaran tiket, video wajah realistis.
Deteksi wajah berjalan di browser dan gambarnya tidak disimpan.

## Alat (pilihan awal, cek lisensi dan batas gratis sebelum dipakai)
| Bagian | Alat |
|---|---|
| Server | Python, FastAPI |
| Tampilan | TypeScript, Vite |
| Avatar | three.js, three-vrm |
| Pencarian dokumen | multilingual-e5-small; NumPy dulu, lalu FAISS |
| Pengenal maksud | TF-IDF + Logistic Regression sebagai pembanding, lalu IndoBERT |
| Pengenal koleksi | PyTorch, MobileNetV3 (transfer learning); bandingkan dengan embedding gambar siap pakai |
| Suara ke teks | faster-whisper |
| Teks ke suara | Piper, suara Indonesia |
| Deteksi wajah | MediaPipe |
| Penyusun jawaban | Layanan LLM di balik satu antarmuka agar mudah diganti |

## Rencana kerja
| Minggu | Dibuat | Dipelajari | Selesai jika |
|---|---|---|---|
| 1 | Data 10 koleksi, pencarian, chat teks | Embedding, RAG | Jawaban menampilkan sumber; 30 soal uji tersedia |
| 2 | Pengenal maksud, penolakan jawaban | Data latih/uji, F1, fine-tuning | Dua model dibandingkan pada data uji yang sama |
| 3 | Pengenal koleksi | CNN, transfer learning, augmentasi | Ada confusion matrix dan uji foto di luar koleksi |
| 4 | Suara masuk dan keluar | ASR, TTS, latensi | Tanya jawab suara berjalan penuh |
| 5 | Avatar dan penggabungan | 3D web, lip-sync | Demo foto -> tanya -> jawab berjalan |
| 6 | Pengujian, rapikan, video demo | Evaluasi, menulis teknis | README, angka hasil, dan video 2 menit siap |

Titik aman: akhir minggu 3 sudah layak ditampilkan sebagai chat + pengenal foto.

## Data
- Foto dari internet dengan lisensi terbuka; utamakan Wikimedia Commons
- Cek jumlah foto layak sebelum mengunci 10 jenis benda
- Target awal 40 foto per koleksi, berbagai sudut dan cahaya
- Hapus foto kembar; bagi latih/uji menurut benda/pengunggah/seri foto, bukan acak
- Jika bisa, tambah foto HP sendiri khusus untuk uji nyata
- Tambahkan foto benda lain untuk menguji "tidak dikenali"
- Catat URL, pembuat, dan lisensi setiap foto dan teks

## Target pengujian (angka sasaran, bukan hasil)
| Bagian | Ukuran | Sasaran |
|---|---|---|
| Pencarian | Sumber benar masuk 3 teratas | 90% |
| Jawaban | Sesuai sumber, diperiksa manual | 90% |
| Penolakan | Soal tanpa jawaban ditolak | 85% |
| Maksud | Macro-F1 | 0,85 |
| Koleksi | Akurasi pada foto dari sumber berbeda | 85% |
| Respons | Median sampai suara mulai | 4 detik |

## Cara belajar
Belajar teori per checkpoint; lihat docs/CHECKPOINT.md. Claude mengerjakan kode.
