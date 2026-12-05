# Tara, Pemandu Museum Virtual

Avatar yang menyapa pengunjung, mengenali koleksi lewat kamera, dan menjawab
pertanyaan dengan suara Indonesia berdasarkan sumber yang jelas.

Status: perencanaan. Lihat [docs/RENCANA.md](docs/RENCANA.md).

## Menjalankan
```sh
uv sync
uv run pytest
uv run python -m tara.inventaris ambil     # ambil catatan foto
uv run python -m tara.inventaris ringkas   # setelah saring.py diisi
```
