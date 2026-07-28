from pos_pintar.models.master import Member
from pos_pintar.models.produk import Produk, Paket
from pos_pintar.models.log import LogStok
from pos_pintar.models.transaksi import DetailPenjualan, TransaksiPenjualan
from pos_pintar.models.pengaturan import FormatNota
from pos_pintar.views.nota_views import format_nota_thermal
from pos_pintar.services.pengaturan_services import ambil_printer_default
import csv
from django.db import transaction
from local_escpos.printer import Usb
import usb.backend.libusb1
from django.shortcuts import redirect, render
from dateutil.relativedelta import relativedelta
from datetime import datetime
from pos_pintar.services.penjualan_services import get_daftar_member
from pos_pintar.services.product_services import semua_produk

def get_nama_pembeli(member_id): #
    """
    Deprecated: This function is no longer used.
    """
    if not member_id:
        return "Tanpa Member"
    member = Member.objects.filter(pk=member_id).first()
    return member.nama if member else "Tanpa Member"

# ── Cek Produk Stok Rendah ──
def cek_stok_minimum(threshold): #
    """
    Deprecated: This function is no longer used.
    """
    return Produk.objects.filter(stok__lte=threshold).values("id", "nama_produk", "stok")

# ── Simpan Nota Penjualan ke CSV ──
def simpan_nota_penjualan_csv(transaksi_id, daftar_barang, total, path="nota.csv"): #
    """
    Deprecated: This function is no longer used.
    """
    try:
        with open(path, 'w', newline='', encoding='utf-8') as file:
            writer = csv.writer(file)
            writer.writerow(["Produk", "Jumlah", "Harga Satuan", "Subtotal"])
            for item in daftar_barang:
                subtotal = item["jumlah"] * item["harga_satuan"]
                writer.writerow([item["nama_produk"], item["jumlah"], item["harga_satuan"], subtotal])
            writer.writerow(["", "", "Total", total])
        print(f"[INFO] Nota transaksi {transaksi_id} berhasil disimpan ke {path}")
    except Exception as e:
        print(f"[ERROR] simpan_nota_penjualan_csv {e}")
        raise e

def simpan_detail_penjualan(transaksi, item_list): #
    """
    Deprecated: This function is no longer used.
    """
    try:
        with transaction.atomic():
            for item in item_list:
                produk_id = item["produk_id"]
                jumlah = item["jumlah"]
                # ambil data produk
                produk = Produk.objects.select_for_update().get(pk=produk_id)
                if produk.stok < jumlah:
                    raise ValueError(f"Stok Produk ID {produk_id} tidak cukup.")
                subtotal = produk.harga_jual * jumlah
                # Simpan detail penjualan
                DetailPenjualan.objects.create(
                    transaksi=transaksi,
                    produk=produk,
                    nama_produk=produk.nama_produk,
                    jumlah=jumlah,
                    harga_satuan=produk.harga_jual,
                    subtotal=subtotal
                )
                # Update stok dan log
                stok_awal = produk.stok
                produk.stok -= jumlah
                produk.save()

                LogStok.objects.create(
                    produk=produk,
                    tanggal = transaksi.tanggal,
                    stok_awal = stok_awal,
                    stok_akhir=produk.stok,
                    jenis_perubahan="KELUAR"
                )
                print(f"[INFO] Produk {produk.nama_produk} ({produk_id}) dikurangi {jumlah}. Stok: {stok_awal} -> {produk.stok}")
            print(f"[INFO] Detail Penjualan untuk transaksi {transaksi.id} berhasil disimpan.")
    except Exception as e:
        print(f"[ERROR] simpan_detail_penjualan {e}")
        raise e


def cetak_nota_view(request, transaksi_id):
    """
    Deprecated: This function is no longer used.
    """
    transaksi = TransaksiPenjualan.objects.get(pk=transaksi_id)
    detail = DetailPenjualan.objects.filter(transaksi=transaksi)
    pengaturan = FormatNota.objects.first()
    keranjang = [{
        "nama_produk": d.nama_produk,
        "jumlah": d.jumlah,
        "harga_satuan": d.harga_satuan,
        "subtotal": d.subtotal
    } for d in detail]

    nota_text = format_nota_thermal(
        transaksi.id_transaksi,
        transaksi.nama_member,
        keranjang,
        transaksi.total_harga,
        ongkir=transaksi.ongkos_kirim,
        tanggal=transaksi.tanggal,
        pengaturan=pengaturan,
        voucher=transaksi.voucher
    )

    # Simpan ke file sementara
    try:
        printer = ambil_printer_default()
        p = Usb(int(printer.vendor_id, 16), int(printer.product_id, 16), backend=usb.backend.libusb1.get_backend(), close_port_after_job=True)
        p.open()
        p.text(nota_text + "\n")
        p.cut()
        p.close()
    except Exception as e:
        print("[ERROR] Gagal cetak:", e)

    return redirect("preview_nota", transaksi_id=transaksi_id)

def penjualan_tabs_view(request):
    """
    Deprecated: This function is no longer used.
    """
    tab = request.GET.get("tab", "transaksi") # default ke transaksi
    bulan_str = request.GET.get("bulan")     # format YYYY-MM
    transaksi_list = TransaksiPenjualan.objects.order_by("-tanggal")
    
    if not bulan_str:
        today = datetime.today()
        bulan_str = f"{today.year}-{today.month:02d}"

    year, month = map(int, bulan_str.split("-"))
    current_date = datetime(year, month, 1)

    prev_date = current_date - relativedelta(months=1)
    next_date = current_date + relativedelta(months=1)
    transaksi_list = transaksi_list.filter(tanggal__year=year, tanggal__month=month)

    daftar_produk = semua_produk()
    daftar_paket = Paket.objects.all()
    daftar_member = get_daftar_member()
    member_nama = request.session.get("member_nama", "")
    tanggal_transaksi = request.session.get("tanggal_transaksi", "")
    keranjang = request.session.get("keranjang", [])
    total = sum(item["subtotal"] for item in keranjang)
    ongkir = request.session.get("ongkir", 0)
    print("[DEBUG] session member:", request.session.get("member_nama"))
    print("[DEBUG] session tanggal:", request.session.get("tanggal_transaksi"))


    return render(request, "penjualan/penjualan_tabs.html", {
        "transaksi_list": transaksi_list,
        "daftar_produk": daftar_produk,
        "daftar_paket": daftar_paket,
        "daftar_member": daftar_member,
        "keranjang": keranjang,
        "total": total,
        "ongkir": ongkir,
        "member_nama": member_nama,
        "tanggal_transaksi": tanggal_transaksi,
        "tab": tab,
        "bulan": bulan_str,
        "prev_bulan": prev_date.strftime("%Y-%m"),
        "next_bulan": next_date.strftime("%Y-%m")
    })