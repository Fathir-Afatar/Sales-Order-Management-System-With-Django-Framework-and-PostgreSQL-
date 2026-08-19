from pos_pintar.models.pengaturan import FormatNota, PengaturanPrinter
from pos_pintar.models.transaksi import DetailPenjualan
import usb
import usb.backend.libusb1
from pos_pintar.models.transaksi import TransaksiPenjualan
from local_escpos.printer import Usb
from pos_pintar.services import debug_services

"""
pengaturan_services.py
-------------------
Service layer for the configuration.

Notes:
- This function only works for nota (receipt) function, since this project
    running on VPS (Production), so you need a bridging to connect between your thermal
    printer to this WEB Appilication.
- This function for printer, only works while on Development.
"""


def simpan_format_nota(data):
    """
    Save or update receipt format configuration.

    This function updates the existing FormatNota record with new header,
    footer, font size, margins, and paper width. If no record exists, it
    creates a new one using the provided data.

    Args:
        data (dict): Dictionary containing configuration fields:
            - "header" (str): Header text for the receipt.
            - "footer" (str): Footer text for the receipt.
            - "font_sized" (int): Font size used in printing.
            - "margin_kiri" (int): Left margin size.
            - "margin_kanan" (int): Paper width.
    
    Returns:
        None
    """
    nota = FormatNota.objects.first()
    if nota:
        nota.header = data["header"]
        nota.footer = data["footer"]
        nota.font_size = data["font_size"]
        nota.margin_kiri = data["margin_kiri"]
        nota.margin_kanan = data["margin_kanan"]
        nota.lebar_kertas = data["lebar_kertas"]
        nota.save()
    else:
        FormatNota.objects.create(** data)

def ambil_format_nota():
    """
    Retrieve receipt format configuration.

    This function returns the first FormatNota record if available.
    If none exists, it creates a new default FormatNota record.

    Returns:
        FormatNota: A FormatNota object containing receipt configurations.
    """
    return FormatNota.objects.first() or FormatNota.objects.create()

def ambil_printer_default():
    """
    Deprecated: This function is no longer used.
    """
    return PengaturanPrinter.objects.first()


def get_usb_printer_list():
    """
    Deprecated: This function is no longer used.
    """
    backend = usb.backend.libusb1.get_backend()
    devices = usb.core.find(find_all=True, backend=backend)
    return [f"{hex(d.idVendor)[2:]}:{hex(d.idProduct)[2:]}" for d in devices if d.idVendor and d.idProduct]

    
LEBAR_BARIS = 42

def format_item_thermal(nama, harga, qty, subtotal, max_width=LEBAR_BARIS):
    """
    Format a single item line for thermal receipt printing.

    This function truncates product names to 30 characters, align subtotal
    to the right, and prints quantity with unit price on the next line.

    Args:
        nama (str): Product name.
        harga (int) : Unit price of the product.
        qty (int): Quantity purchased.
        subtotal (int): Subtotal for the item.
        max_width (int, optional): Maximum line width. Defaults to 
        LEBAR_BARIS.
    
    Returns:
        str: Formatted string representing the item line.
    """
    lines = []
    nama = nama[:30] if len(nama) > 30 else nama
    lines.append(f"{nama:<30}{subtotal:>12,.0f}")
    lines.append(f"{qty} x {harga:,.0f}")
    return "\n".join(lines)                               

def format_nota_thermal(transaksi,transaksi_id, pembeli, items, total, 
                        status="DRAFT", ongkir=0, tanggal = None):
    """
    Generate a formatted thermal receipt string.

    This function builds a receipt layout using header/footer configuration,
    transaction metadata, item details, discounts, notes, shipping cost,
    and total price. It outputs a string for thermal printer.

    Args:
        transaksi (TransaksiPenjualan): Transaction object containing 
        metadata.
        transaksi_id (int): Transaction identifier.
        pembeli (str): Buyer name.
        items (ist[dict]): List of item dictionaries with keys:
            - "produk_nama" (str)
            - "harga_satuan" (int)
            - "jumlah" (int)
            - "subtotal" (int)
            - "diskon" (int, optional)
            - "catatan" (str, optional)
        total (int): Total transaction amount.
        status (str, optional): Transaction status. Defaults to "DRAFT".
        ongkir (int, optional): Shipping cost. Defaults to 0.
        tanggal (datetime, optional): Transaction date. Defaults to None.
    
    Returns:
        str: Formatted receipt string for thermal printing.
    """
    config = ambil_format_nota()
    tanggal_str = transaksi.tanggal.strftime("%d %B %Y")
    lines = []

    lines.append("=" * LEBAR_BARIS)
    for baris in config["header"].split("\n"):
        lines.append(baris.strip().center(LEBAR_BARIS))
    lines.append("=" * LEBAR_BARIS)
    lines.append(f"Transaksi : #{transaksi_id}")
    lines.append(f"Tanggal   : {tanggal_str}")
    lines.append(f"Pembeli   : {pembeli}")
    lines.append(f"-" * LEBAR_BARIS)
    lines.append(f"{'Produk':<30} {'Subtotal':>12}")
    lines.append("-" * LEBAR_BARIS)

    for item in items:
        lines.append(format_item_thermal(
            item["produk_nama"],
            item["harga_satuan"],
            item["jumlah"],
            item["subtotal"]
            ))
        
        if item.get("diskon"):
            lines.append(f"{'Diskon':<30}{item['diskon']:>12,.0f}")
        if item.get("catatan"):
            lines.append(f"{'Catatan':<9} {item['catatan'][:LEBAR_BARIS-9]}")
    
    lines.append("-" * LEBAR_BARIS)
    lines.append(f"{'Subtotal':<24}{f'Rp {total - ongkir:,.0f}':>18}")
    lines.append(f"{'Ongkir':<24}{f'Rp {ongkir:,.0f}':>18}")
    lines.append(f"{'Total':<24}{f'Rp {total:,.0f}':>18}")
    lines.append("=" * LEBAR_BARIS)
    for baris in config["footer"].split("\n"):
        lines.append(baris.strip().center(LEBAR_BARIS))
    lines.append("=" * LEBAR_BARIS)
    return "\n".join(lines)
