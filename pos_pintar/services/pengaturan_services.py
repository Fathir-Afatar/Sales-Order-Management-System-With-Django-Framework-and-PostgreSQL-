from pos_pintar.models.pengaturan import FormatNota, PengaturanPrinter
from pos_pintar.models.transaksi import DetailPenjualan
import usb
import usb.backend.libusb1
from pos_pintar.models.transaksi import TransaksiPenjualan
from local_escpos.printer import Usb
from django.utils import timezone
from pos_pintar.services.debug_services import log_cetak_berhasil, log_cetak_gagal, log_info

def simpan_format_nota(data):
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
    return FormatNota.objects.first() or FormatNota.objects.create()

def get_usb_printer_list():
    backend = usb.backend.libusb1.get_backend()
    devices = usb.core.find(find_all=True, backend=backend)
    return [f"{hex(d.idVendor)[2:]}:{hex(d.idProduct)[2:]}" for d in devices if d.idVendor and d.idProduct]

def ambil_printer_default():
    return PengaturanPrinter.objects.first()

def test_cetak_usb(vendor_id, product_id, text="Tes cetak berhasil."):
    try:
        printer = Usb(vendor_id, product_id, close_port_after_job=True)
        printer.open()
        printer.text(text + "\n")
        printer.text("Printer ini siap digunakan.\n")
        printer.cut()
        printer.close()
        log_info(f"Tes berhasil ke printer ({vendor_id}, {product_id})")
        return True
    except Exception as e:
        print("[ERROR] Tes cetak gagal:", e)
        return False
    
LEBAR_BARIS = 42


def format_item_thermal(nama, harga, qty, subtotal, max_width=LEBAR_BARIS):
    lines = []
    nama = nama[:30] if len(nama) > 30 else nama
    lines.append(f"{nama:<30}{subtotal:>12,.0f}")
    lines.append(f"{qty} x {harga:,.0f}")
    return "\n".join(lines)                               

def format_nota_thermal(transaksi,transaksi_id, pembeli, items, total, status="DRAFT", ongkir=0, tanggal = None):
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


def cetak_nota_thermal(transaksi_id):
    try:
        transaksi = TransaksiPenjualan.objects.get(id=transaksi_id)
        items = DetailPenjualan.objects.filter(transaksi_id=transaksi_id)
        nota_str = format_nota_thermal(
            transaksi_id=transaksi.id_transaksi,
            pembeli=transaksi.nama_member,
            items=[{
                "nama_produk": d.nama_produk,
                "jumlah": d.jumlah,
                "harga_satuan": d.harga_satuan,
                "subtotal": d.subtotal,
                "diskon": getattr(d, "diskon", 0),
                "catatan": getattr(d, "catatan", "")
            } for d in items],
            total=transaksi.total_harga,
            status=transaksi.status,
            ongkir=transaksi.ongkos_kirim,
            tanggal=transaksi.tanggal,
            pengaturan=FormatNota.objects.first()
            )
        print("DEBUG nota_str:\n", nota_str)
        printer = ambil_printer_default()
        p = Usb(int(printer.vendor_id, 16), int(printer.product_id, 16), backend=usb.backend.libusb1.get_backend(), close_port_after_job=True)
        p.open()
        p.text(nota_str)
        p.cut()
        p.close()
        log_cetak_berhasil(transaksi_id)
    except Exception as e:
        log_cetak_gagal(transaksi_id, str(e))

def simpan_printer_default(vendor, product):
    printer = PengaturanPrinter.objects.first()
    if printer:
        printer.vendor_id = vendor
        printer.product_id = product
        printer.save()
    else:
        PengaturanPrinter.objects.create(vendor_id=vendor, product_id=product)

def cetak_nota_perayaan():
    from local_escpos.printer import Usb
    import usb.backend.libusb1

    nota_perayaan = """
================================
     SELAMAT FATHIR 🎉🎉     
================================
SISTEMMU SUDAH HIDUP!

Printer thermal berhasil cetak
langsung dari Django.

Ini bukan sekadar nota...
Ini adalah bukti bahwa
kerja keras, debugging,
dan visi jangka panjang
berbuah nyata.

Transaksi pertama akan jadi
sejarah. Dan kamu adalah
arsitek di balik semuanya.

Dengan ini pos-pintar-versi-
django sudah lahir.
================================
     POS PINTAR BY FATHIR     
================================
"""

    try:
        printer = ambil_printer_default()
        p = Usb(int(printer.vendor_id, 16), int(printer.product_id, 16), backend=usb.backend.libusb1.get_backend(), close_port_after_job=True)
        p.open()
        p.text(nota_perayaan + "\n")
        p.cut()
        p.close()
        print("🎉 Nota perayaan berhasil dicetak.")
    except Exception as e:
        print("[ERROR] Gagal cetak nota perayaan:", e)