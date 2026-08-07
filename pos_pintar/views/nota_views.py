# Standard library
from datetime import datetime

# Django
from django.http import JsonResponse
from django.utils import timezone

# Local application
from pos_pintar.models import TransaksiPenjualan, DetailPenjualan
from pos_pintar.models.produk import Paket
from pos_pintar.models.pengaturan import FormatNota


def nota_json(request, transaksi_id):
    """
    Convert a sales transaction into JSON format.

    This view retrieves a sales transaction and its details, then
    contstructs a JSON response containing product items, subtotal,
    shipping cost, voucher, and total. It also inclides receipt
    formatting settings (header, footer, paper width). If the product
    is a package, its contents are expanded into item details.

    Args:
        request (HttpRequest): The incoming HTTP request.
        transaksi_id (int): Primary key of the sales transaction.
    
    Returns:
        JsonResponse: JSON object containing:
            - transaksi_id (int): Transaction ID>
            - tanggal (str): Localized transaction date/time.
            - pembeli (str): Buyer name.
            - items (list[dict]): List of product items with details.
            - subtotal (int): Sum of item subtotals.
            - status (str): Transaction status.
            - pengaturan (dict): Receipt formatting settings.
            - total (int): Final total after shipping/voucher adjustments.
            - ongkir (int, optional): Shipping cost if present.
            - voucher (int, optional): Voucher amount if present.
    """
    transaksi = TransaksiPenjualan.objects.get(pk=transaksi_id)
    items = []
    for d in DetailPenjualan.objects.filter(transaksi=transaksi):
        item = {
            "nama_produk": d.nama_produk,
            "jumlah": d.jumlah,
            "harga_satuan": d.harga_satuan,
            "subtotal": d.subtotal,
            "diskon": d.diskon,
            "catatan": d.catatan,
            "is_paket": False,
        }

        # kalau produk adalah paket
        if d.nama_produk.startswith("Paket:"):
            item["is_paket"] = True
            try:
                paket = Paket.objects.get(
                    nama_paket=d.nama_produk.replace("Paket: ", ""))
                item["isi_paket"] = [
                    {"nama_produk": p.produk.nama_produk, "jumlah": p.qty}
                    for p in paket.items.all()
                ]
            except Paket.DoesNotExist:
                item["isi_paket"] = []

        items.append(item)

    pengaturan = FormatNota.objects.first()

    # hitung ulang subtotal dari items 

    subtotal = sum(item["subtotal"] for item in items)
    ongkir = transaksi.ongkos_kirim or 0
    voucher = transaksi.voucher or 0

    # kondisi gabungan (sama dengan format_nota_thermal)

    if ongkir and voucher:
        total = (subtotal + ongkir) - voucher
    elif ongkir:
        total = subtotal + ongkir
    elif voucher:
        total = subtotal - voucher
    else:
        total = subtotal

    data = {
        "transaksi_id": transaksi.id_transaksi,
        "tanggal": timezone.localtime(transaksi.tanggal).strftime("%d %B %Y %H:%M"),
        "pembeli": transaksi.nama_member,
        "items": items,
        "subtotal": subtotal,
        "status": transaksi.status or "DRAFT",
        "pengaturan": {
            "header": pengaturan.header if pengaturan else "POS Pintar",
            "footer": pengaturan.footer if pengaturan else "Terima kasih",
            "lebar_kertas": pengaturan.lebar_kertas if pengaturan else "80mm"
        },
        "total": total
    }

    # hanya tambahkan ongkir kalau ada
    if ongkir > 0:
        data["ongkir"] = ongkir

    # hanya tambahkan voucher kalau ada
    if voucher > 0:
        data["voucher"] = voucher

    data["total"] = total

    return JsonResponse(data)

LEBAR_BARIS = 42
def format_nota_thermal(transaksi_id, pembeli, items, total, status="DRAFT", 
                        ongkir=0, tanggal=None, pengaturan=None, voucher=0):
    """
    Generate a formatted thermal receipt string.

    This function builds a receipt layout using header/footer configuration,
    transaction metadata, item details, discounts, notes, shipping cost,
    and total price. It outputs a string for thermal printer.

    Args:
        transaksi (TransaksiPenjualan): Transaction object containing metadata.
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
    tanggal_str = (tanggal or datetime.now()).strftime("%d %B %Y")
    lines = []
    header_lines = [line.strip() for line in pengaturan.header.splitlines() if line.strip()] 
    footer_lines = [line.strip() for line in pengaturan.footer.splitlines() if line.strip()]
    # Header
    lines.append("=" * LEBAR_BARIS)
    for line in header_lines:
        lines.append(line.center(LEBAR_BARIS))
    lines.append("="* LEBAR_BARIS)
    # Info Transaksi
    lines.append(f"Transaksi : #{transaksi_id}")
    lines.append(f"Tanggal   : {tanggal_str}")
    lines.append(f"Pembeli   : {pembeli}")
    lines.append("-" * LEBAR_BARIS)
    lines.append(f"{'Produk':<30} {'Subtotal':>12}")
    lines.append("-"* LEBAR_BARIS)
    # Detail Item
    for item in items:
        nama = item.get("nama_produk") or item.get("produk_nama") or "Produk"
        jumlah = item["jumlah"]
        harga = item["harga_satuan"]
        subtotal = item["subtotal"]
        # tampilkan paket
        if item.get("is_paket"):
            lines.append(f"{nama[:30]:<30} Rp{subtotal:>10,.0f}")
            lines.append(f"{jumlah} x Rp{harga:,.0f}")
            lines.append(" Isi Paket:")
            for isi in item.get("isi_paket", []):
                lines.append(f"   - {isi['nama_produk']} x{isi['jumlah']}")
        else:
            lines.append(f"{nama[:30]:<30} Rp{subtotal:>10,.0f}")
            lines.append(f"{jumlah} x Rp{harga:,.0f}")

        if item.get("diskon"):
            lines.append(f"{'Diskon':30} Rp{item['diskon']:>10,.0f}")
        if item.get("catatan"):
            lines.append(f"Catatan: {item['catatan'][:LEBAR_BARIS-9]}")
    # Ringkasan
    subtotal = sum(item["subtotal"] for item in items)

    lines.append("-" * LEBAR_BARIS)
    lines.append(f"{'Subtotal':<24}{f'Rp {subtotal:,.0f}':>18}")

    # Kondisi gabungan
    if ongkir and voucher:
        lines.append(f"{'Ongkir':<24}{f'Rp {ongkir:,.0f}':>18}")
        lines.append(f"{'Voucher':<24}{f'-Rp {voucher:,.0f}':>18}")
        grand_total = (subtotal + ongkir) - voucher
    elif ongkir:
        lines.append(f"{'Ongkir':<24}{f'Rp {ongkir:,.0f}':>18}")
        grand_total = subtotal + ongkir
    elif voucher:
        lines.append(f"{'Voucher':<24}{f'-Rp {voucher:,.0f}':>18}")
        grand_total = subtotal - voucher
    else:
        grand_total = subtotal

    lines.append(f"{'Total':<24}{f'Rp {grand_total:,.0f}':>18}")
    lines.append("=" * LEBAR_BARIS)

    #Footer
    for line in footer_lines:
        lines.append(line.center(LEBAR_BARIS))
    lines.append("=" * LEBAR_BARIS)
    return "\n".join(lines)
