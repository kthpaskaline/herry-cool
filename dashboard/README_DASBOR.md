# Dasbor Streamlit Herry Cool

Side Quest Data Science butir a (Dasbor untuk Memantau Bisnis).

## Menjalankan
```bash
cd dashboard
pip install -r requirements.txt
streamlit run app.py
```

## Data
- Bawaan: `data/produk_final.csv` (22 item), `pengganti_stok_habis.csv`, `cakupan_pembanding.csv`, `item_dikeluarkan.csv`.
- Pembaruan: unggah CSV berformat `produk_final.csv` lewat sidebar. File ditolak jika kolom wajib kurang, `id_produk` kembar, atau memuat kolom sensitif (Harga Beli, Nilai Stok, Barcode, Deskripsi).
- Data adalah satu potret stok per 25 Oktober 2026, tanpa data penjualan.

## Isi tab (sejajar dengan notebook v2)
| Tab | Pertanyaan | Isi |
|---|---|---|
| Ringkasan | semua | Item per jenis dan status, tabel ringkasan per jenis |
| Stok | Q1 | Stok per item, persen habis per kemasan |
| Pengganti | Q2 | Pengganti item habis, selisih harga per satuan, peringatan stok Rendah |
| Harga | Q3 | Harga per kg freon, item menyimpang lebih dari 30% dari median jenis |
| Merek | Q4 | Item dengan merek tidak tercatat jelas |
| Pembanding | Q5 | Jumlah item toko vs merek pembanding, rasio per jenis |
| Kelengkapan data | Q6 | Sel kosong per jenis, jumlah fakta bersumber per item |

## Prinsip visualisasi yang diterapkan
Mengikuti materi "Prinsip-Prinsip dalam Visualisasi Data" (Dicoding):
- Batang selalu mulai dari nol; sumbu jumlah hanya bilangan bulat.
- Warna hanya untuk menyorot: biru tua = perlu perhatian (Habis, menyimpang, rasio rendah, fakta sedikit), abu = konteks. Status stok dibedakan lewat terang-gelap, bukan hanya warna.
- Stok tidak dibandingkan lintas satuan (kg, can, kaleng, tabung, meter); satuan dipilih lebih dulu.
- Setiap sumbu berjudul dengan satuan, nilai 0 tetap ditulis, tanpa garis grid dan bingkai.
- Proporsi (persen) tidak ditampilkan dengan tanda panah naik/turun karena bukan perubahan.
