# POS Pintar

POS Pintar adalah sistem Point of Sales modern berbasis **Django** yang dirancang untuk bisnis retail.

Tidak hanya mencatat transaksi, POS Pintar juga menghadirkan **laporan interaktif** dengan grafik, ringkasan data, dan tampilan kalender yang memudahkan pemilik usaha memahami data secara instan.



## Fitur Utama
- **Login**: Login untuk pengguna, bertujuan agar melindungi semua data yang ada.
- **Manajemen Transaksi**: Penjualan, pembelian, dan pengeluaran tercatat rapi.
- **Manajemen Member**: Daftar Member, atau pembeli sudah ada serta cukup lengkap.
- **Manajemen Supplier**: Daftar Supplier, atau pemasok sudah ada serta cukup lengkap.
- **Manajemen Produk**: Daftar Produk dengan rincian berat, merk, stok, nilai jual, nilai beli serta perhitungan laba.
- **Import & Export**: Import excel pada Member, Supplier, Produk secara langsung dalam jumlah banyak, serta Export excel pada Stok, Member, Supplier, Produk dan Laporan untuk keperluan analisis.
- **Dataset**: Laporan sudah ada Dataset untuk analisis mulai dari Penjualan, Supplier, Pengeluaran.
- **Manajemen Stok**: Pencatatan pergerakan stok barang dilakukan secara otomatis.
- **Manajemen Stok(2)**: Pencatatan pergerakan stok bila ada transaksi yang keliru atau salah, sehingga ada mekanisme di kembalikan
- **Kalender Laporan**: Tampilan laporan harian dalam bentuk kalender, lengkap dengan hightligt "Hari Ini".
- **Privasi & Transparansi**: Data pengguna dilindungi dengan masking nama dan log pelatihan model.
- **Cetak Nota**: Didukung dengan Pos Bridge untuk cetak nota transaksi Penjualan secara langsung, tanpa proses manual.
- **Ringkasan**: Untuk melihat transaksi dalam 1 hari secara langsung.

## Fitur Lainnya
- **Sampah, Gizi**: Tidak hanya mencatat transaksi yang berupa nilai uang, tapi juga gizi pada produk serta kontribusi member/pembeli terhadap sampah dari produk yang dibeli (Beta)
- **Prediksi**: Prediksi terhadap kemungkinan jumlah Penjualan, Pembelian, Member, Perubahan Stok serta catatan Log training model
- **Form**: Jika bentuk dari bisnis bukan POS(Point of Sales) melainkan SO(Sales Order), Form digunakan sebagai kontrol terhadap status transaksi, metode pembayaran, dan status akhir dari transaksi penjualan.
- **Tracking**: Pelacakan transaksi penjualan, pemesanan oleh Member, nama member di masking untuk melindungi privasi member tersebut (Beta).
- **Wrapped**: Bank Data, ditujukan jika diperlukan untuk membuat laporan interaktif, misal dengan Canva, atau membuat laporan dalam bentuk video presentasi.

## Catatan
- POS Pintar ini berbentuk WEB apps, berjalan di server dan diakses melalui alamat WEB. Diperlukan koneksi internet dan pengaturan Server agar bisa menjalankan.
- Untuk Cetak nota diperlukan aplikasi *Bridging*, dan aplikasi tersebut berjalan di Windows.
- Untuk aplikasi *Bridging* tersebut akan dirilis dalam waktu dekat.

## Prasyarat
- Python 3.10+
- Django 5.x
- PostgreSQL 14+ (digunakan sebagai database utama, bukan SQLite3 default Django)
- Virtualenv (opsional, untuk isolasi environment)

> Catatan: Project ini **tidak menggunakan SQLite3**. Semua konfigurasi database dilakukan melalui file `.env` dengan variabel `DB_NAME`, `DB_USER`, `DB_PASSWORD`,  `DB_HOST`, `DB_PORT`.

## Instalasi
1. Clone repostory:
    ```bash
    https://github.com/Fathir-Afatar/pos-pintar-by-fathir-django.git
    cd pos-pintar-by-fathir-django

2. Buat file .env dengan isi:
    ```bash
    DEBUG=True
    SECRET_KEY=djang-key-xcvx
    DB_NAME=database_nama
    DB_USER=database_user
    DB_PASSWORD=database_password
    DB_HOST=***REMOVED***
    DB_PORT=***REMOVED***
> catatan: Jangan pernah hard-code konfigurasi settings.py. Semua variabel sensitif harus disimpan di .env.

3. Buat virtual environment:
    ```bash
    python -m venv venv
    source venv/bin/activate

4. Install dependencies:
    ```bash
    pip install -r requirements.txt

5. Pastikan PostgreSQL sudah berjalan dan database sesuai `.env` sudah dibuat:
    ```bash
    sudo -u postgres createdb nama_database
    sudo -u postgres createuser fathir --pwprompt
> ganti nama_database dan fathir sesuai konfigurasi di .env

6. Migrasi database:
    ```bash
    python manage.py makemigrations
    python manage.py migrate

7. Buat akun superuser untuk login:
    ```bash
    python manage.py createsuperuser
>Ikuti intruksi untuk mengisi username, email, dan password

8. (Opsional)Kumpulkan static files:
    ```bash
    python manage.py collectstatic

9. Jalankan server(development):
    ```bash
    python manage.py runserver

> (Catatan: Project ini menggukana sistem autentikasi Django. 
Setelah server berjalan, akses http://127.0.0.1:80000/ akan menampilkan halaman login.
    Gunakan akun superuser yang baru dibuat untuk masuk ke sistem)
10. Jalankan server(production, contoh dengan Gunicorn):
    ```bash
    gunicorn pos_pintar.wsgi

## Demo Fitur
- Menu Utama POS Pintar
- Laporan
- Transaksi penjualan

## Kontribusi
Kontribusi terbuka untuk siapa saja. Senang jika POS ini bisa membantu menyelesaikan permasalahan yang ada.

## Changelog
Lihat [CHANGELOG.md](CHANGELOG.md) untuk detail versi dan perkembangan project.

# Lisensi
Proyek ini tersedia secara bebas di bawah [MIT License](LICENSE), dan dapat digunakan, dimodifikasi, serta dibagikan, selama mencantumkan pembuat asli: Fathir Afatar.
