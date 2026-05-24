from pos_pintar.models import Produk
from django.core.exceptions import ValidationError
from pos_pintar.services.stok_services import catat_log_stok

def tambah_produk(data):
    # cek duplikasi kode_produk
    if Produk.objects.filter(kode_produk=data["kode_produk"]).exists():
        raise ValidationError(f"Kode Produk '{data['kode_produk']}' sudah dipakai.")
    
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
                jenis_perubahan= "AWAL",
                keterangan="Baru"
            )
        return produk
    except Exception as e:
        raise ValidationError(f"Gagal tambah produk: {e}")

def hapus_produk(id_produk):
    produk = Produk.objects.filter(id_produk=id_produk).first()
    if produk:
        produk.delete()

def update_produk(id_produk, data):
    try:
        produk = Produk.objects.get(id_produk=id_produk)
        for key, value in data.items():
            setattr(produk, key, value)
        produk.save()
        return produk
    except Produk.DoesNotExist:
        raise ValidationError("Produk tidak ditemukan")

def semua_produk():
    return Produk.objects.all().order_by("nama_produk")

def bersihkan_angka(nilai):
    try:
        if not nilai: return 0.0
        nilai_bersih = str(nilai).replace("Rp", "").replace(",", "").strip()
        return float(nilai_bersih)
    except Exception as e:
        print("[ERROR] Gagal parsing angka:", nilai, e)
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