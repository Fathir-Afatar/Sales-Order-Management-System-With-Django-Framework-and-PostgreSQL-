from pos_pintar.models.pengaturan import FormatNota, PengaturanPrinter
from pos_pintar.models.transaksi import DetailPenjualan
import usb
import usb.backend.libusb1
from pos_pintar.models.transaksi import TransaksiPenjualan
from local_escpos.printer import Usb
from pos_pintar.services import debug_services
from pos_pintar.services import pengaturan_services
from django.shortcuts import render, redirect
from django.contrib import messages

def ambil_printer_default():
    """
    Deprecated: This function is no longer used.
    """
    return PengaturanPrinter.objects.first()

def test_cetak_usb(vendor_id, product_id, text="Tes cetak berhasil."):
    """
    Deprecated: This function is no longer used.
    """
    try:
        printer = Usb(vendor_id, product_id, close_port_after_job=True)
        printer.open()
        printer.text(text + "\n")
        printer.text("Printer ini siap digunakan.\n")
        printer.cut()
        printer.close()
        debug_services.log_info(
            f"Tes berhasil ke printer ({vendor_id}, {product_id})")
        return True
    except Exception as e:
        print("[ERROR] Tes cetak gagal:", e)
        return False


def cetak_nota_thermal(transaksi_id):
    """
    Deprecated: This function is no longer used.
    """
    try:
        transaksi = TransaksiPenjualan.objects.get(id=transaksi_id)
        items = DetailPenjualan.objects.filter(transaksi_id=transaksi_id)
        nota_str = pengaturan_services.format_nota_thermal(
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
        printer = ambil_printer_default()
        p = Usb(int(printer.vendor_id, 16), int(printer.product_id, 16), 
                backend=usb.backend.libusb1.get_backend(), 
                close_port_after_job=True)
        p.open()
        p.text(nota_str)
        p.cut()
        p.close()
        debug_services.log_cetak_berhasil(transaksi_id)
    except Exception as e:
        debug_services.log_cetak_gagal(transaksi_id, str(e))

def simpan_printer_default(vendor, product):
    """
    Deprecated: This function is no longer used.
    """
    printer = PengaturanPrinter.objects.first()
    if printer:
        printer.vendor_id = vendor
        printer.product_id = product
        printer.save()
    else:
        PengaturanPrinter.objects.create(vendor_id=vendor, product_id=product)

def cetak_nota_perayaan():
    """
    Deprecated: This function is no longer used.
    """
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
        p = Usb(int(printer.vendor_id, 16), int(printer.product_id, 16), 
                backend=usb.backend.libusb1.get_backend(), 
                close_port_after_job=True)
        p.open()
        p.text(nota_perayaan + "\n")
        p.cut()
        p.close()
        print("🎉 Nota perayaan berhasil dicetak.")
    except Exception as e:
        print("[ERROR] Gagal cetak nota perayaan:", e)


def cetak_nota_perayaan_view(request):
    """
    Deprecated: This function is no longer used.
    """
    if request.method == "POST":
        pengaturan_services.cetak_nota_perayaan()
        messages.success(request, "Nota perayaan berhasil dicetak.")
    return redirect("pengaturan")