# 00. Gambaran besar

## 1. Pipeline
Sistem AI jarang berupa satu model. Tara adalah rangkaian (pipeline): keluaran
satu tahap menjadi masukan tahap berikutnya.

suara -> ASR -> teks -> intent -> retrieval -> LLM -> teks -> TTS -> avatar
kamera -> klasifikasi gambar -> nama benda -> retrieval

Akibatnya, kesalahan merambat. Jika "keris" terdengar sebagai "kertas",
pencarian ikut salah walaupun mesin pencarinya bagus. Karena itu setiap tahap
diukur terpisah, lalu seluruh rangkaian diukur bersama.

Ilustrasi: lima tahap yang masing-masing benar 95%, jika kesalahannya saling
bebas dan semua harus benar, menghasilkan 0,95^5 = sekitar 77%.

## 2. Istilah
| Istilah | Arti |
|---|---|
| ASR | Mengubah suara menjadi teks |
| Intent | Maksud pengguna |
| Embedding | Deretan angka yang mewakili makna |
| Retrieval | Mencari dokumen yang relevan |
| LLM | Model yang menyusun teks |
| RAG | Retrieval dulu, lalu LLM menjawab dari hasilnya |
| TTS | Mengubah teks menjadi suara |

## 3. Kenapa RAG
LLM menyusun kelanjutan teks yang mungkin, sehingga dapat terdengar yakin tetapi
salah (halusinasi). RAG memberinya sumber, mengurangi risiko itu, dan membuat
jawaban dapat diperiksa. RAG tidak menghapus halusinasi sepenuhnya.

## 4. Generalisasi
Model yang baik bekerja pada data baru, bukan hanya data latihan. Menghafal data
latihan disebut overfitting. Data latih dipakai belajar, data validasi dipakai
memilih pengaturan, data uji dipakai menilai di akhir.

Jenis benda vs satu benda: mengenali "keris" adalah klasifikasi kategori;
mengenali satu keris tertentu adalah pengenalan instance. Kategori punya lebih
banyak foto dan variasi, tetapi model harus memahami bentuk umum.

## 5. Baseline
Baseline adalah cara sederhana sebagai pembanding. Tanpa baseline, kita tidak
tahu apakah model rumit memang lebih baik.

## Periksa pemahaman
1. Kenapa tiap tahap diukur terpisah?
2. Apa bedanya jawaban LLM biasa dan RAG?
3. Kenapa nilai 99% pada data latihan belum membuktikan modelnya bagus?
