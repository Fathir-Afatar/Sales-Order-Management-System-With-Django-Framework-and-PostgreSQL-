# Django
from django.core.exceptions import ValidationError

# Local application
from pos_pintar.models import Produk
from pos_pintar.services import stok_services

def tambah_produk(data):
    """
    Add a new prodcut to the database.

    This function validates that the product code is unique, the creates
    a new Produk record. If the product has initial stock, it logs the
    stock changes as "AWAL".
    
    Args:
        data (dict): Dictionary containing product details:
            - "nama_produk" (str): Product name.
            - "kode_produk" (str): Unique product code.
            - "kategori_produk" (str): Product category.
            - "merk" (str): Product brand.
            - "harga_beli" (float): Purchase price.
            - "harga_jual" (float): Selling price.
            - "stok" (int): stock quantity.
            - "berat" (float): Product weight.

    Returns:
        Produk : The created product object.
    
    Raises:
        ValidationError: If product code is already used or creation fails.
    """
    if Produk.objects.filter(kode_produk=data["kode_produk"]).exists():
        raise ValidationError(
            f"Kode Produk '{data['kode_produk']}' sudah dipakai.")
    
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
            stok_services.catat_log_stok(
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
    """
    Delete a product by ID.

    Args:
        id_produk (int): Product ID.
    
    Returns:
        None
    """
    produk = Produk.objects.filter(id_produk=id_produk).first()
    if produk:
        produk.delete()

def update_produk(id_produk, data):
    """
    Update an existing product.

    This function updates fields of a product with the provided data.

    Args:
        id_produk (int): Product ID.
        data (dict): Dictionary of fields to update.
    
    Returns:
        Produk: The updated product object.
    
    Raises:
        ValidationError: If the product does not exist.
    """
    try:
        produk = Produk.objects.get(id_produk=id_produk)
        for key, value in data.items():
            setattr(produk, key, value)
        produk.save()
        return produk
    except Produk.DoesNotExist:
        raise ValidationError("Produk tidak ditemukan")

def semua_produk():
    """
    Retrieve all products ordered by name.

    Returns:
        QuertSet: All Produk objects ordered alphabetically.
    """
    return Produk.objects.all().order_by("nama_produk")

def bersihkan_angka(nilai):
    """
    Clean numeric string input and convert to float.

    This function removes currency symbols and commas, then converts
    the result to a float.

    Args:
        nilai (str): Input string, e.g. "Rp 1,000".

    Returns:
        float: Cleaned numeric values.
        None: If conversion fails.
    """
    try:
        if not nilai: return 0.0
        nilai_bersih = str(nilai).replace("Rp", "").replace(",", "").strip()
        return float(nilai_bersih)
    except Exception as e:
        return None

def get_produk_by_id(id_produk):
    """
    Retrieve product details by ID.

    Args:
        id_produk (int): Product ID.

    Returns:
        dict: Dictionary containing product details:
            - "nama_produk" (str): Product name.
            - "kode_produk" (str): Unique product code.
            - "kategori_produk" (str): Product category.
            - "merk" (str): Product brand.
            - "harga_beli" (float): Purchase price.
            - "harga_jual" (float): Selling price.
            - "stok" (int): stock quantity.
            - "berat" (float): Product weight.
            None: If product does not exist.
    """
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
    """
    Safely convert a value to float.

    Args:
        value (any): Value to convert.
        default (float, optional): Fallback if conversion fails. 
        Defaults to 0.0
    
    Returns:
        float: Converted float or default value.
    """
    try:
        return float(value)
    except (ValueError, TypeError):
        return default

def safe_int(value, default=0):
    """
    Safely convert a value to int.

    Args:
        value (any): Value to convert.
        default (int, optional): Fallback if conversion fails. Defaults to 0.
    
    Returns:
        int: Converted integer or default value.
    """
    try:
        return int(value)
    except (ValueError, TypeError):
        return default