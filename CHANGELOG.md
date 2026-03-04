# Changelog

Semua perubahan penting pada proyek ini didokumentasikan dalam file ini.

## [6.0] 
### Added
- Copy Flat Nota
- Generate flat nota
- Tracking Pesanan
- Prediksi
- Voucher
- Kalender style untuk laporan
- Dataset laporan export Excel

### Fixed
- floatformat, intcomma html
- Minor, format tahun pada html

## [5.0]
### Added
- Ubah Logic Laporan dan GUI Laporan
- Ringkasan untuk transaksi per hari
- Pencatatan stok untuk paket
- Class untuk Pengeluaran
- Gizi
- Sampah

### Fixed
- Gagal query untuk Paket

## [4.0]
### Added
- Export Excel untuk Member, Produk, Supplier, Stok
- @property pada class Produk untuk selisih dan margin
- Paket pada produk
- Modul Form untuk pelacatakan transaksi
- Pencatatan Stok, Kartu Stok, Rekap stok

### Fixed
- GUI
- HTML Laporan
- JS untuk grafik dihilangkan beberapa, grafik ada pakai dari Python

## [3.0]
> Versi 3.0 dan seterusnya berupa Web dengan Framework Django dan Database PostgreSQL
### Added
- Migrasi ke Database PostgreSQL
- Migrasi dari Pyinstaller, Tkinter ke Django Framework
- Copy Flat Nota
- Printer Bridging, untuk mencetak nota dari VPS ke dekstop windows
- Pengaturan untuk format nota
- Login admin

### Fixed
- Pencatatan Stok
- Import dari Excel
- Laporan
- Proses cetak dengan printer bridging

## [2.0]
> Versi 1.0 dan 2.0 berbentuk aplikasi Dekstop
### Added
- Log untuk printer thermal, database
- Pengaturan untuk format nota
- Isi Laporan untuk Penjualan, Pembelian, Pengeluaran
- Pencatatan Stok

### Fixed
- Bug GUI
- Bug Import Excel pada Member, Supplier, Produk
- Isi Laporan berupa angka
- Refactor semua modul untuk Migrasi ke Django dan PostgreSQL

## [1.0]
> Versi 1.0 dan 2.0 berbentuk aplikasi Dekstop.
### Added
- Database SQLite3.
- Modul Member, Supplier, Produk, Pengeluaran, Transaksi Penjualan, Transaksi Pembelian.
- Cetak nota langsung ke printer thermal
- 