from pos_pintar.models.produk import Produk, Kategori
from pos_pintar.services.stok_services import catat_log_stok
from django.core.exceptions import ValidationError

def get_produk(kode_produk):
    """
    Deprecated: This function is no longer used.
    """
    try:
        produk = Produk.objects.get(kode_produk=kode_produk)
        return {
            "id": produk.id_produk,
            "nama": produk.nama_produk,
            "harga_jual": produk.harga_jual
        }
    except Produk.DoesNotExist:
        return None

def edit_harga_produk(id_produk, harga_baru):
    """
    Deprecated: This function is no longer used.
    """
    Produk.objects.filter(id_produk=id_produk).update(harga_jual=harga_baru)

def ambil_produk(id_produk):
    """
    Deprecated: This function is no longer used.
    """
    try:
        produk = Produk.objects.get(id_produk=id_produk)
        return produk
    except Produk.DoesNotExist:
        return None

def validate_produk_data(harga_beli, harga_jual, stok, berat):
    """
    Deprecated: This function is no longer used.
    """
    if any(x is None for x in [harga_beli, harga_jual, stok, berat]):
        raise ValueError("Semua nilai numerik wajib diisi.")
    if any (x < 0 for x in [harga_beli, harga_jual, stok, berat]):
        raise ValueError("Nilai tidak boleh negatif")

def log_debug_produk(id_produk, nama, kode, kategori_id, harga_beli, harga_jual, stok, berat):
    """
    Deprecated: This function is no longer used.
    """
    print("[DEBUG] Menjalankan update_produk dengan:")
    print("ID:", id_produk)
    print("Nama:", nama)
    print("Kode:", kode)
    print("Kategori ID:", kategori_id)
    print("Harga Beli:", harga_beli)
    print("Harga Jual:", harga_jual)
    print("Stok:", stok)
    print("Berat:", berat)

def ambil_daftar_produk():
    """
    Deprecated: This function is no longer used.
    """
    return Produk.objects.values("kode_produk", "nama_produk", "harga_beli")

def ambil_produk_by_kategori_id(kategori_id):
    """
    Deprecated: This function is no longer used.
    """
    return Produk.objects.select_related("kategori").filter(kategori_id=kategori_id)
            
def tambah_kategori(nama):
    """
    Deprecated: This function is no longer used.
    """
    nama = nama.strip()
    if not nama:
        raise ValidationError("Nama kategori kosong.")
    try:
        return Kategori.objects.create(nama_kategori=nama)
    except Exception:
        return None

def get_harga_beli(kode_produk):
    """
    Deprecated: This function is no longer used.
    """
    return get_field_by_kode(kode_produk, "harga_beli")

def get_field_by_kode(kode_produk, field): 
    """
    Deprecated: This function is no longer used.
    """
    try:
        produk = Produk.objects.get(kode_produk=kode_produk)
        return getattr(produk, field)
    except Produk.DoesNotExist:
        return None

def ubah_stok_dan_catat_log(produk_id, delta, jenis_perubahan):
    """
    Deprecated: This function is no longer used.
    """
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