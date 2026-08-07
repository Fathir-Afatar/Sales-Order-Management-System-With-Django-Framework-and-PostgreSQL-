from datetime import datetime

from django.db import transaction
from django.core.exceptions import ValidationError

from pos_pintar.models import (TransaksiPembelian, DetailPembelian, 
                               Produk, Supplier)
from pos_pintar.services import stok_services

def validasi_keranjang(daftar_barang):
    """
    Validate the structure and values of items in the shopping cart.

    Translation:
    - 'validasi_keranjang' means 'validate_cart'
    - 'harga_beli' means 'purchase_price' (cost price from supplier)
    - 'daftar_barang' means 'item_list' / 'cart_items'
    - 'qty' means 'quantity'

    Technical Details:
    Ensures that the cart is not empty, every item contains both 'qty' and 
    'harga_beli' keys, and both values are strictly greater than zero (> 0).

    Args:
        daftar_barang (list[dict]): A list of dictionaries, where each 
        dict represents a cart item containing keys like 'qty', 'harga_beli'.

    Returns:
        bool: True if the cart is non-empty and all items are valid, False otherwise.
    """
    return bool(daftar_barang) and all(
        ("qty" in item and "harga_beli" in item and item["qty"] > 0 and item[
            "harga_beli"] > 0) for item in daftar_barang)

def hitung_total_keranjang(daftar_barang):
    """
    Calculate the total price of all items in the shopping cart.

    Translation:
    - 'hitung_total_keranjang' means 'calculate_cart_total'
    - 'daftar_barang' means 'item_list' / 'cart_items'
    - 'harga_beli' means 'purchase_price' (cost price from supplier)

    Technical Details:
    Iterates through the cart items and sums up their cost. It uses the 
    pre-calculated 'subtotal' if available; otherwise, it falls back to 
    calculating (qty * harga_beli).

    Args:
        daftar_barang (list[dict]): A list of dictionaries, where each 
        dict represents a cart item containing keys like 'qty', 
        'harga_beli', and optionally 'subtotal'.

    Returns:
        float/int: The accumulated total price of the cart.
    """
    return sum(item.get("subtotal", item["qty"] * item[
        "harga_beli"]) for item in daftar_barang)

def tambah_pembelian(supplier_id, daftar_barang, subtotal, diskon_persen, 
                     nominal_diskon, total_akhir, nama_supplier=None):
    """
    Process and save a new supply purchase transaction.

    Translation:
    - 'nama_supplier' means 'supplier_name' (name of supplier)
    - 'tambah_pembelian' means 'add_purchase' (restocking transaction 
        from supplier)
    - 'nominal_diskon' means 'discount_amount' (flat monetary value 
        of discount)
    - 'total_akhir' means 'final_total' (grand total after discount)
    - 'TransaksiPembelian' / 'DetailPembelian' means 'PurchaseTransaction' 
        / 'PurchaseDetail'
    - 'catat_log_stok' means 'record_stock_log'
    - 'MASUK' means 'INCOMING' (stock movement direction)

    Technical Details:
    This function wraps database operations in a Django atomic 
        transaction block. It performs 
    the following steps sequentially:
    1. Validates the cart structure using `validasi_keranjang`.
    2. Fetches the supplier and determines their final recorded name.
    3. Creates a parent `TransaksiPembelian` record.
    4. Iterates through items to create `DetailPembelian` entries, 
        increments the physical product stock (`Produk.stok`), and logs 
        the inventory movement via `stok_services`.

    Args:
        supplier_id (int): The unique ID of the target Supplier.
        daftar_barang (list[dict]): List of items being purchased.
          Each item must contain  'kode_produk', 'nama_produk', 'qty', 
          and 'harga_beli'.
        subtotal (Decimal/float): Total price before discounts.
        diskon_persen (float): Discount rate percentage (e.g., 10 for 10%).
        nominal_diskon (Decimal/float): Total price deducted by the discount.
        total_akhir (Decimal/float): Final grand total to be paid.
        nama_supplier (str, optional): Override name for the supplier. 
        Defaults to None.

    Returns:
        int: The unique identifier (`id_pembelian`) of the newly created 
        purchase record.

    Raises:
        ValidationError: If the cart validation fails, or if any database 
        operation fails 
            during execution (triggering a full rollback).
    """
    if not validasi_keranjang(daftar_barang):
        raise ValidationError("Daftar barang tidak valid.")
    try:
        with transaction.atomic():
            supplier = Supplier.objects.get(id_supplier=supplier_id)

            nama_supplier_final = (nama_supplier
                                   or getattr(supplier, "nama_supplier", None)
                                   or getattr(supplier, "nama", None)
                                   or "-")

            pembelian = TransaksiPembelian.objects.create(
                supplier = supplier,
                nama_supplier=nama_supplier_final,
                tanggal = datetime.today(),
                subtotal=subtotal,
                diskon_persen=diskon_persen,
                nominal_diskon=nominal_diskon,
                total_harga=total_akhir,
                status="SUKSES"
            )
            for item in daftar_barang:
                total_item = item.get("subtotal", item["qty"] * item["harga_beli"])
                DetailPembelian.objects.create(
                    pembelian=pembelian,
                    kode_produk=item["kode_produk"],
                    nama_produk=item["nama_produk"],
                    qty=item["qty"],
                    harga_beli=item["harga_beli"],
                    total=total_item
                )
                produk = Produk.objects.filter(kode_produk=item["kode_produk"]).first()
                if produk:
                    stok_awal = produk.stok or 0
                    stok_akhir = stok_awal + item["qty"]
                    produk.stok = stok_akhir
                    produk.save()
                    stok_services.catat_log_stok(
                        produk_id=produk.id_produk,
                        stok_awal=stok_awal,
                        stok_akhir=stok_akhir,
                        jenis_perubahan="MASUK",
                        jumlah=item["qty"],
                        keterangan="Pembelian",
                        pembelian=pembelian
                    )
                    
            return pembelian.id_pembelian
    except Exception as e:
        raise ValidationError(f"Gagal menyimpan pembelian: {e}")
    
def get_histori_pembelian(bulan_str=None):
    """
    Retrieve the transaction history for supply purchases.

    Translation:
    - 'get_histori_pembelian' means 'get_purchase_history'
    - 'bulan_str' means 'month_string' (formatted as YYYY-MM)

    Technical Details:
    Optimizes the database query using Django's `select_related('supplier')` 
    to prevent N+1 query issues. Orders results by purchase ID in 
    descending order. 
    If a valid `bulan_str` is provided, it extracts the year and month 
    to filter the results.

    Args:
        bulan_str (str, optional): A string date formatted as "YYYY-MM". 
        Defaults to None.

    Returns:
        QuerySet[TransaksiPembelian]: A Django QuerySet containing 
        purchase records.
    """
    qs = TransaksiPembelian.objects.select_related(
        "supplier").order_by("-id_pembelian")

    if bulan_str:
        try:
            year, month = map(int, bulan_str.split("-"))
            qs = qs.filter(tanggal__year=year, tanggal__month=month)
        except ValueError:
            pass
    return qs

def get_detail_pembelian(pembelian_id):
    """
    Retrieve and format the item details of a specific purchase.

    Translation:
    - 'get_detail_pembelian' means 'get_purchase_details'
    - 'pembelian_id' means 'purchase_id'
    - 'detail_raw' means 'raw_details' (unformatted database records)

    Technical Details:
    Queries the `DetailPembelian` model filtered by the given 
    purchase ID, then iterates and serializes the database objects into 
    a clean list of dictionaries.

    Args:
        pembelian_id (int): The unique ID of the target purchase 
        transaction.

    Returns:
        list[dict]: A list of serialized dictionaries, each containing 
        keys:  'kode_produk', 'nama_produk', 'qty', and 'harga_beli'.
    """
    detail_raw = DetailPembelian.objects.filter(pembelian=pembelian_id)
    detail = []
    for d in detail_raw:
        print("Kode dari detail:", repr(d.kode_produk))
        detail.append({
            "kode_produk": d.kode_produk,
            "nama_produk": d.nama_produk,
            "qty": d.qty,
            "harga_beli": d.harga_beli
        })
    return detail
    
def update_pembelian(pembelian_id, hasil_koreksi):
    """
    Update an existing purchase transaction and its related item details.

    Translation:
    - 'update_pembelian' means 'update_purchase'
    - 'hasil_koreksi' means 'corrected_results' / 'updated_items'
    - 'total_baru' means 'new_total'

    Technical Details:
    Executes within a Django `transaction.atomic()` block to ensure 
    database integrity. It deletes all existing `DetailPembelian` records 
    linked to the ID, recalculates the total price using 
    `hitung_total_keranjang`, recreates the corrected item details, 
    and updates the grand total in the `TransaksiPembelian` table.

    Args:
        pembelian_id (int): The unique ID of the purchase transaction 
        to update. 
        hasil_koreksi (list[dict]): A list of corrected items, where 
        each dict must contain 'kode_produk', 'qty', and 'harga_beli'.

    Raises:
        ValidationError: If any exception occurs during the database 
        atomic operation.
    """
    try:
        with transaction.atomic():
            DetailPembelian.objects.filter(pembelian_id=pembelian_id).delete()
            total_baru = hitung_total_keranjang(hasil_koreksi)
            for item in hasil_koreksi:
                DetailPembelian.objects.create(
                    pembelian_id=pembelian_id,
                    kode_produk=item["kode_produk"],
                    qty=item["qty"],
                    harga_beli=item["harga_beli"],
                    total=item["qty"] * item["harga_beli"]
                )
            TransaksiPembelian.objects.filter(
                id_pembelian=pembelian_id).update(total_harga=total_baru)
    except Exception as e:
        raise ValidationError(f"Gagal update pembelian: {e}")

def get_pembelian_untuk_koreksi(pembelian_id):
    """
    Fetch both header and item details of a purchase for correction 
    purposes.

    Translation:
    - 'get_pembelian_untuk_koreksi' means 'get_purchase_for_correction'
    - 'header' means 'transaction_header' (the main transaction record)

    Technical Details:
    Fetches the main transaction data (`header`) using `select_related` 
    and aggregates 
    it with the formatted item list retrieved from `get_detail_pembelian`.

    Args:
        pembelian_id (int): The unique ID of the purchase transaction.

    Returns:
        dict: A dictionary containing:
            - 'header' (TransaksiPembelian or None): The main purchase record.
            - 'detail' (list[dict]): The list of purchase item details.
    """
    header = TransaksiPembelian.objects.select_related(
        "supplier").filter(id_pembelian=pembelian_id).first()
    detail = get_detail_pembelian(pembelian_id)
    return {"header": header, "detail": list(detail)}

def generate_flat_nota_pembelian(pembelian_id):
    """
    Generate a flattened row structure for printing or displaying a 
    purchase receipt.

    Translation:
    - 'generate_flat_nota_pembelian' means 'generate_flat_purchase_receipt'
    - 'rows' means 'receipt_rows' / 'table_rows'
    - 'baris barang' means 'item row'

    Technical Details:
    Transforms the transaction and its details into a flat table 
    structure with 4 columns (`col1` to `col4`). 
    It merges the quantity and product name into `col1`. The final item 
    row appends the grand subtotal 
    to `col4`. If a discount exists, a dedicated discount summary row is 
    appended to the bottom.

    Args:
        pembelian_id (int): The unique ID of the target purchase transaction.

    Returns:
        list[dict]: A list of row dictionaries mapping keys 'col1', 
        'col2', 'col3', and 'col4' to their respective receipt string 
        or numeric values.
    """
    pembelian = TransaksiPembelian.objects.get(id_pembelian=pembelian_id)
    detail_list = DetailPembelian.objects.filter(
        pembelian=pembelian).select_related()

    rows = []
    # baris barang: qty + nama digabung di kolom pertama
    for idx, d in enumerate(detail_list):
        subtotal_item = d.qty * d.harga_beli
        # baris terakhir item → tambahkan total di col4
        if idx == len(detail_list) - 1:
            rows.append({
                "col1": f"{d.qty}{getattr(d, 'nama_produk', d.kode_produk)}",
                "col2": "",
                "col3": "",
                "col4": pembelian.subtotal  # total semua barang
            })
        else:
            rows.append({
                "col1": f"{d.qty}{getattr(d, 'nama_produk', d.kode_produk)}",
                "col2": "",
                "col3": "",
                "col4": subtotal_item
            })

    # diskon bila ada
    if pembelian.diskon_persen and pembelian.diskon_persen > 0:
        rows.append({
            "col1": f"Diskon ({pembelian.diskon_persen}%)",
            "col2": pembelian.nominal_diskon,
            "col3": "",
            "col4": pembelian.nominal_diskon
        })

    return rows
