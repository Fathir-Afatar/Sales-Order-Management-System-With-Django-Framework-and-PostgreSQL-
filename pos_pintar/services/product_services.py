from pos_pintar.models import Produk, Kategori
from django.core.exceptions import ObjectDoesNotExist, ValidationError
from pos_pintar.services.stok_services import catat_log_stok

# Get Produk

def get_produk(kode_produk):
    try:
        produk = Produk.objects.get(kode_produk=kode_produk)
        return {
            "id": produk.id_produk,
            "nama": produk.nama_produk,
            "harga_jual": produk.harga_jual
        }
    except Produk.DoesNotExist:
        return None
# Add New Product (untuk transaksi pertama kali)

def tambah_produk(data):
    try:
        produk = Produk.objects.create(
            nama_produk = data["nama_produk"],
            kode_produk = data["kode_produk"],
            kategori_produk=data["kategori_produk"],
            merk = data["merk"],
            harga_beli = data["harga_beli"],
            harga_jual = data["harga_jual"],
            stok = data["stok"],
            berat = data["berat"]
        )
        if produk.stok and produk.stok > 0:
            catat_log_stok(
                produk_id=produk.id_produk,
                stok_awal=0,
                stok_akhir=produk.stok,
                jenis_perubahan= "AWAL"
            )
        return produk
    except Exception as e:
        raise ValidationError(f"Gagal tambah produk: {e}")

# Edit Product Price

def edit_harga_produk(id_produk, harga_baru):
    Produk.objects.filter(id_produk=id_produk).update(harga_jual=harga_baru)

# Delete Product

def hapus_produk(id_produk):
    produk = Produk.objects.filter(id_produk=id_produk).first()
    if produk:
        produk.is_aktif = False
        produk.save()

# Get Product Data by ID

def ambil_produk(id_produk):
    try:
        produk = Produk.objects.get(id_produk=id_produk)
        return produk
    except Produk.DoesNotExist:
        return None

def validate_produk_data(harga_beli, harga_jual, stok, berat):
    if any(x is None for x in [harga_beli, harga_jual, stok, berat]):
        raise ValueError("Semua nilai numerik wajib diisi.")
    if any (x < 0 for x in [harga_beli, harga_jual, stok, berat]):
        raise ValueError("Nilai tidak boleh negatif")

def log_debug_produk(id_produk, nama, kode, kategori_id, harga_beli, harga_jual, stok, berat):
    print("[DEBUG] Menjalankan update_produk dengan:")
    print("ID:", id_produk)
    print("Nama:", nama)
    print("Kode:", kode)
    print("Kategori ID:", kategori_id)
    print("Harga Beli:", harga_beli)
    print("Harga Jual:", harga_jual)
    print("Stok:", stok)
    print("Berat:", berat)

# Update Produk

def update_produk(id_produk, data):
    try:
        produk = Produk.objects.get(id_produk=id_produk)
        for key, value in data.items():
            setattr(produk, key, value)
        produk.save()
        return produk
    except Produk.DoesNotExist:
        raise ValidationError("Produk tidak ditemukan")

# Fungsi untuk log stok.
def ubah_stok_dan_catat_log(produk_id, delta, jenis_perubahan):
    try:
        produk = Produk.objects.get(id_produk=produk_id)
        stok_awal = produk.stok or 0
        stok_akhir = stok_awal + delta
        produk.stok = stok_akhir
        produk.save()
        catat_log_stok(produk_id, stok_awal, stok_akhir, jenis_perubahan)
        print(f"[DEBUG] Update stok: {produk_id} | Awal : {stok_awal} -> Akhir: {stok_akhir}")
        return True
    except Produk.DoesNotExist:
        raise ValueError(f"Produk ID {produk_id} tidak ditemukan")
# Semua Produk

def semua_produk():
    return Produk.objects.all()

# Get_harga_beli dan cek_stok
def get_field_by_kode(kode_produk, field):
    try:
        produk = Produk.objects.get(kode_produk=kode_produk)
        return getattr(produk, field)
    except Produk.DoesNotExist:
        return None

def ambil_daftar_produk():
    return Produk.objects.values("kode_produk", "nama_produk", "harga_beli")

def bersihkan_angka(nilai):
    try:
        if not nilai: return 0.0
        nilai_bersih = str(nilai).replace("Rp", "").replace(",", "").strip()
        return float(nilai_bersih)
    except Exception as e:
        print("[ERROR] Gagal parsing angka:", nilai, e)
        return None

def ambil_produk_by_kategori_id(kategori_id):
    return Produk.objects.select_related("kategori").filter(kategori_id=kategori_id)
            
def tambah_kategori(nama):
    nama = nama.strip()
    if not nama:
        raise ValidationError("Nama kategori kosong.")
    try:
        return Kategori.objects.create(nama_kategori=nama)
    except Exception:
        return None

def get_produk_by_id(id_produk):
    try:
        produk = Produk.objects.get(id_produk=id_produk)
        return {
            "id_produk": produk.id_produk,
            "nama_produk": produk.nama_produk,
            "kode_produk": produk.kode_produk,
            "kategori_produk": produk.kategori_produk,
            "merk": produk.merk,
            "harga_beli": produk.harga_beli,
            "harga_jual": produk.harga_jual,
            "stok": produk.stok,
            "berat": produk.berat 
        }
    except Produk.DoesNotExist:
        return None

def get_harga_beli(kode_produk):
    return get_field_by_kode(kode_produk, "harga_beli")

def safe_float(value, default=0.0):
    try:
        return float(value)
    except (ValueError, TypeError):
        return default

def safe_int(value, default=0):
    try:
        return int(value)
    except (ValueError, TypeError):
        return default