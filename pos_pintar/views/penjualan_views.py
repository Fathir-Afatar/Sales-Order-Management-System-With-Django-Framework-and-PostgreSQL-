from django.shortcuts import render, redirect
from pos_pintar.models import Produk, TransaksiPenjualan, DetailPenjualan, Member
from pos_pintar.models.transaksi import TransaksiLuarPenjualan
from pos_pintar.models.forms import TransaksiLuarPenjualanForm
from pos_pintar.models.pengaturan import FormatNota
from django.contrib import messages
from dateutil.relativedelta import relativedelta
from datetime import datetime, date, timedelta
from django.utils import timezone
from PIL import Image, ImageDraw, ImageFont
import os
from django.conf import settings
from django.http import HttpResponse
import io
from local_escpos.printer import Usb
import usb.backend.libusb1
from django.db.models import F, ExpressionWrapper, DecimalField, Sum
from django.shortcuts import get_object_or_404
from pos_pintar.services.penjualan_services import proses_penjualan, get_nama_pembeli, get_daftar_member
from pos_pintar.services.product_services import semua_produk
from pos_pintar.services.pengaturan_services import ambil_printer_default
from pos_pintar.models.produk import Paket
from openpyxl import Workbook # type: ignore


def penjualan_view(request):
    daftar_produk = semua_produk()
    daftar_paket = Paket.objects.all()
    daftar_member = get_daftar_member()
    keranjang = request.session.get("keranjang", [])
    
    if request.method == "POST":
        # Ambil data dari form
        produk_id_raw = request.POST.get("produk_id", "")
        produk_id = produk_id_raw.split(" - ")[0].strip()
        jumlah = int(request.POST.get("jumlah", 1))
        harga_manual = request.POST.get("harga_manual")
        member_nama = request.POST.get("member_nama")
        ongkir = int(request.POST.get("ongkir", 0))
        request.session["ongkir"] = ongkir
        
        if member_nama:
            request.session["member_nama"] = member_nama

        if produk_id.startswith("PAKET-"): # cek bila produk_id berasal dari paket
            paket_id = produk_id.replace("PAKET-", "")
            paket = Paket.objects.filter(id_paket=paket_id).first()
            if paket: 
                harga = int(harga_manual) if harga_manual else paket.harga_paket
                isi_list = []
                for item in paket.items.all():
                    isi_list.append({
                        "produk_id": item.produk.id_produk,
                        "nama_produk": item.produk.nama_produk,
                        "jumlah": item.qty * jumlah,
                        "harga_satuan": item.produk_harga_jual,
                        "subtotal": item.qty * jumlah * item.produk.harga_jual
                    })
                keranjang.append({
                    "produk_id": paket.id_paket,
                    "nama_produk": f"Paket: {paket.nama_paket}",
                    "jumlah": jumlah,
                    "harga_satuan": harga,
                    "subtotal": harga * jumlah,
                    "is_paket": True,
                    "isi_paket": isi_list   # <-- tambahkan ini
                })
                print(f"[DEBUG] isi_list len: {len(isi_list)} {isi_list}")
                print(f"[DEBUG] paket items count: {paket.items.count()}")
                request.session["keranjang"] = keranjang

        else: # produk biasa
            produk = next((p for p in daftar_produk if str(p.id_produk) == produk_id), None)
            if produk:
                harga = int(harga_manual) if harga_manual else produk.harga_jual
                keranjang.append({
                    "produk_id": produk.id_produk,
                    "nama_produk": produk.nama_produk,
                    "jumlah": jumlah,
                    "harga_satuan": harga,
                    "subtotal": harga * jumlah,
                    "is_paket": False
                })
                request.session["keranjang"] = keranjang

        tanggal_transaksi = request.POST.get("tanggal_transaksi")
        if tanggal_transaksi:
            request.session["tanggal_transaksi"] = tanggal_transaksi

        return redirect("transaksi_penjualan")
    
    print("[DEBUG] POST data:", request.POST)
    print("[DEBUG] Keranjang setelah tambah:", keranjang)
    print("[DEBUG] Flag:", request.POST.get("debug_flag"))

    total = sum(item["subtotal"] for item in keranjang)
    ongkir = request.session.get("ongkir", 0)

    tanggal_transaksi = request.session.get("tanggal_transaksi", "")
    member_nama = request.session.get("member_nama", "")
    print("[DEBUG] session member:", request.session.get("member_nama"))
    print("[DEBUG] session tanggal:", request.session.get("tanggal_transaksi"))

    return render(request, "penjualan/penjualan_form.html", {
        "daftar_produk": daftar_produk,
        "daftar_paket": daftar_paket,
        "daftar_member": daftar_member,
        "keranjang": keranjang,
        "total": total,
        "tanggal_transaksi": tanggal_transaksi,
        "ongkir": ongkir,
        "member_nama": member_nama,
        "harga_produk": {str(p.id_produk): p.harga_jual for p in daftar_produk},
    })

def tambah_ke_keranjang_view(request):
    if request.method == "POST":
        action = request.POST.get("action")
        print("DEBUG action:", action)

        if action == "reset":
            request.session["keranjang"] = []
            request.session["member_nama"] = ""
            request.session["tanggal_transaksi"] = None
            request.session["ongkir"] = 0
            request.session.modified = True
            messages.warning(request, "Transaksi telah direset.")
            return redirect("transaksi_penjualan")

        elif action == "tambah":
            produk_id_raw = request.POST.get("produk_id", "")

            jumlah = int(request.POST.get("jumlah", 1))
            harga_manual = request.POST.get("harga_manual")
            member_nama = request.POST.get("member_nama")
            ongkir = int(request.POST.get("ongkir", 0))
            tanggal_transaksi = request.POST.get("tanggal_transaksi")

            # Simpan nama member ke session            
            request.session["ongkir"] = ongkir
            if member_nama:
                request.session["member_nama"] = member_nama
            if tanggal_transaksi:
                request.session["tanggal_transaksi"] = tanggal_transaksi

            # Kalau produk kosong -> anggap hanya update ongkir/member/tanggal
            if not produk_id_raw:
                # kalau ada ongkir baru, tampilkan pesan
                if ongkir:
                    messages.info(request, f"Ongkir diperbarui: Rp{ongkir}")
                elif member_nama or tanggal_transaksi:
                    messages.info(request, "Data transaksi diperbarui")
                return redirect("transaksi_penjualan")
            
            # Ambil produk dari database
            produk_id = produk_id_raw.split(" - ")[0].strip()
    keranjang = request.session.get("keranjang", [])

    if produk_id.startswith("PAKET-"):   # <-- cek paket
        paket_id = produk_id.replace("PAKET-", "")
        paket = Paket.objects.filter(id_paket=paket_id).first()
        if not paket:
            messages.error(request, "Paket tidak ditemukan.")
            return redirect("transaksi_penjualan")

        harga_satuan = int(harga_manual) if harga_manual else paket.harga_paket
        subtotal = harga_satuan * jumlah

        # baris paket

        item = {
            "produk_id": paket.id_paket,
            "nama_produk": f"Paket: {paket.nama_paket}",
            "jumlah": jumlah,
            "harga_satuan": harga_satuan,
            "subtotal": subtotal,
            "is_paket": True
        }
        keranjang.append(item)

        # expand isi paket (transparansi)
        for isi in paket.items.all():
            keranjang.append({
                "produk_id": isi.produk.id_produk,
                "nama_produk": f"- {isi.produk.nama_produk} (isi paket)",
                "jumlah": isi.qty * jumlah, # qty paket x qty item
                "harga_satuan": isi.produk.harga_jual,
                "subtotal": isi.qty * jumlah * isi.produk.harga_jual,
                "is_paket_item": True,
                "paket_id": paket.id_paket
            })

        request.session["keranjang"] = keranjang
        request.session.modified = True
        messages.success(request, f"Paket {paket.nama_paket} ditambahkan ke keranjang.")
        return redirect("transaksi_penjualan")

    else:   # produk biasa
        produk = Produk.objects.filter(id_produk=produk_id).first()
        if not produk:
            messages.error(request, "Produk tidak ditemukan.")
            return redirect("transaksi_penjualan")

        harga_satuan = int(harga_manual) if harga_manual else produk.harga_jual
        subtotal = harga_satuan * jumlah

        item = {
            "produk_id": produk.id_produk,
            "nama_produk": produk.nama_produk,
            "jumlah": jumlah,
            "harga_satuan": harga_satuan,
            "subtotal": subtotal,
            "is_paket": False
        }
        keranjang.append(item)
        request.session["keranjang"] = keranjang
        request.session.modified = True
        messages.success(request, f"{produk.nama_produk} ditambahkan ke keranjang.")
        return redirect("transaksi_penjualan")
    

def simpan_penjualan_view(request):
    if request.method == "POST":
        action = request.POST.get("action")
        print("DEBUG action:", action)

        # RESET TRANSAKSI
        if action == "reset":
            request.session["keranjang"] = []
            request.session["ongkir"] = 0
            request.session.pop("ongkir", None)
            request.session.modified = True
            request.session["member_nama"] = ""
            request.session["tanggal_transaksi"] = None
            messages.warning(request, "Transaksi telah direset.")
            return redirect("transaksi_penjualan")

        # TAMBAH ITEM KE KERANJANG
        elif action == "tambah":
            ongkir = int(request.POST.get("ongkir", 0))
            request.session["ongkir"] = ongkir
            request.session.modified = True

            produk_raw = request.POST.get("produk_id", "").strip()
            jumlah_str = request.POST.get("jumlah", 1)
            harga_manual = request.POST.get("harga_manual")
            member_nama = request.POST.get("member_nama")
            tanggal_transaksi = request.POST.get("tanggal_transaksi")

            if member_nama:
                request.session["member_nama"] = member_nama
            if tanggal_transaksi:
                request.session["tanggal_transaksi"] = tanggal_transaksi

            # Kalau produk kosong -> hanya update ongkir/member/tanggal
            if not produk_raw:
                if ongkir:
                    messages.info(request, f"Ongkir diperbarui: Rp{ongkir}")
                elif member_nama or tanggal_transaksi:
                    messages.info(request, "Data transaksi diperbarui")
                return redirect("transaksi_penjualan")

            # Ambil ID dari input
            produk_id_str = produk_raw.split(" - ")[0].strip()

            try:
                jumlah = int(jumlah_str)
            except ValueError:
                messages.error(request, "Jumlah harus berupa angka")
                return redirect("transaksi_penjualan")

            keranjang = request.session.get("keranjang", [])

            # --- CEK PAKET ---
            if produk_id_str.startswith("PAKET-"):
                paket_id = produk_id_str.replace("PAKET-", "")
                paket = Paket.objects.filter(pk=paket_id).first()
                if not paket:
                    messages.error(request, "Paket tidak ditemukan.")
                    return redirect("transaksi_penjualan")

                harga_satuan = int(harga_manual) if harga_manual else paket.harga_paket
                subtotal = harga_satuan * jumlah

                item = {
                    "produk_id": paket.id_paket,
                    "nama_produk": f"Paket: {paket.nama_paket}",
                    "jumlah": jumlah,
                    "harga_satuan": harga_satuan,
                    "subtotal": subtotal,
                    "is_paket": True
                }
                keranjang.append(item)
                request.session["keranjang"] = keranjang
                request.session.modified = True
                messages.success(request, f"Paket {paket.nama_paket} ditambahkan ke keranjang.")
                return redirect("transaksi_penjualan")

            # --- CEK PRODUK BIASA ---
            elif produk_id_str.isdigit():
                produk_id = int(produk_id_str)
                produk = Produk.objects.filter(pk=produk_id).first()
                if not produk:
                    messages.error(request, "Produk tidak ditemukan.")
                    return redirect("transaksi_penjualan")

                harga_satuan = int(harga_manual) if harga_manual else produk.harga_jual
                subtotal = harga_satuan * jumlah

                item = {
                    "produk_id": produk.id_produk,
                    "nama_produk": produk.nama_produk,
                    "jumlah": jumlah,
                    "harga_satuan": harga_satuan,
                    "subtotal": subtotal,
                    "is_paket": False
                }
                keranjang.append(item)
                request.session["keranjang"] = keranjang
                request.session.modified = True
                messages.success(request, f"{produk.nama_produk} ditambahkan ke keranjang.")
                return redirect("transaksi_penjualan")

            else:
                messages.error(request, "Produk/Paket ID tidak valid.")
                return redirect("transaksi_penjualan")

        # SIMPAN TRANSAKSI
        elif action == "simpan":
            tanggal_transaksi_str = request.POST.get("tanggal_transaksi") or request.session.get("tanggal_transaksi")
            try:
                if tanggal_transaksi_str and "/" in tanggal_transaksi_str:
                    tanggal_transaksi = datetime.strptime(tanggal_transaksi_str, "%d/%m/%Y").date()
                elif tanggal_transaksi_str:
                    tanggal_transaksi = datetime.strptime(tanggal_transaksi_str, "%Y-%m-%d").date()
                else:
                    tanggal_transaksi = datetime.today().date()
            except Exception:
                tanggal_transaksi = datetime.today().date()

            keranjang = request.session.get("keranjang", [])
            member_nama = request.POST.get("member_nama") or request.session.get("member_nama", "")
            ongkir = int(request.session.get("ongkir", 0))

            member = Member.objects.filter(nama__iexact=member_nama).first()
            member_id = member.id_member if member else None
            nama_member = member.nama if member else "Tanpa Member"

            try:
                transaksi_id = proses_penjualan({
                    "member_id": member_id,
                    "nama_member": nama_member,
                    "daftar_barang": keranjang,
                    "ongkos_kirim": ongkir,
                    "tanggal_transaksi": tanggal_transaksi
                })
                # reset session setelah simpan
                request.session["keranjang"] = []
                request.session["ongkir"] = 0
                request.session["member_nama"] = ""
                request.session["tanggal_transaksi"] = None
                messages.success(request, f"Transaksi #{transaksi_id} berhasil disimpan.", extra_tags="penjualan")
                return redirect("preview_nota", transaksi_id=transaksi_id)
            except ValueError as e:
                messages.error(request, str(e))
                return redirect("transaksi_penjualan")

        else:
            messages.error(request, "Aksi tidak dikenali.")
            return redirect("transaksi_penjualan")


LEBAR_BARIS = 42

def preview_nota_view(request, transaksi_id):
    transaksi = TransaksiPenjualan.objects.get(pk=transaksi_id)
    detail = DetailPenjualan.objects.filter(transaksi=transaksi)
    pengaturan = FormatNota.objects.first()
    items = []
    for d in detail:
        # skip baris isi paket agar tidak duplikat
        if "(isi paket)" in d.nama_produk.lower():
            continue
        
        data = {
            "nama_produk": d.nama_produk,
            "jumlah": d.jumlah,
            "harga_satuan": d.harga_satuan,
            "subtotal": d.subtotal,
            "diskon": getattr(d, "diskon", 0),
            "catatan": getattr(d, "catatan", "")
        }
        # deteksi paket dari nama_produk
        if d.nama_produk.startswith("Paket:"):
            paket_nama = d.nama_produk.replace("Paket:", "").strip()
            paket = Paket.objects.filter(nama_paket=paket_nama).first()
            if paket:
                data["is_paket"] = True
                data["isi_paket"] = [
                    {"nama_produk": pi.produk.nama_produk, "jumlah": pi.qty * d.jumlah}
                    for pi in paket.items.all()
                ]
            else:
                data["is_paket"] = False
        else:
            data["is_paket"] = False

        items.append(data)
        print("[DEBUG] Items after build:", items)


    nota_text = format_nota_thermal(
        transaksi_id=transaksi.id_transaksi,
        pembeli=transaksi.nama_member,
        items=items,
        total=transaksi.total_harga,
        status=transaksi.status,
        ongkir=transaksi.ongkos_kirim,
        tanggal=transaksi.tanggal,
        pengaturan=pengaturan,
        voucher=transaksi.voucher
    )
    print("DEBUG transaksi.nama_member:", transaksi.nama_member)
    print("DEBUG transaksi.ongkos_kirim:", transaksi.ongkos_kirim)
    flat_rows = generate_flat_rows(transaksi, detail)
    return render(request, "penjualan/preview_nota.html", {
        "nota_text": nota_text,
        "transaksi_id": transaksi.id_transaksi,
        "transaksi": transaksi,
        "flat_rows": flat_rows,
        "pengaturan": pengaturan
    })

def riwayat_penjualan_view(request):
    bulan_str = request.GET.get("bulan") # format "YYYY-MM"
    tab = request.GET.get("tab", "transaksi")
    subtab = request.GET.get("subtab", "")
    # Default ke bulan berjalan jika tidak ada input
    if not bulan_str:
        today = date.today()
        bulan_str = f"{today.year}-{today.month:02d}"

    year, month = map(int, bulan_str.split("-"))
    current_date = datetime(year, month, 1)

    # Hitung bulan sebelumnya dan berikutnya
    prev_date = current_date - relativedelta(months=1)
    next_date = current_date + relativedelta(months=1)

    # Ambil transaksi dan filter per bulan
    transaksi_list = (
        TransaksiPenjualan.objects
        .filter(tanggal__year=year, tanggal__month=month)
        .annotate(
            total_final=ExpressionWrapper(
                F("total_harga") - F("voucher"),
                output_field=DecimalField()
            ),
            total_asli=F("total_harga")
        )
        .order_by("-id_transaksi"))

    context = {
        "transaksi_list": transaksi_list,
        "bulan": bulan_str, # untuk set value di input type="month"
        "tab": tab,
        "subtab": subtab,
        "prev_bulan": prev_date.strftime("%Y-%m"),
        "next_bulan": next_date.strftime("%Y-%m")
    }
    return render(request, "penjualan/riwayat_penjualan.html", context)

# format nota nanti ambil dari modul Pengaturan, ini sementara
def format_nota_thermal(transaksi_id, pembeli, items, total, status="DRAFT", ongkir=0, tanggal=None, pengaturan=None, voucher=0):
    tanggal_str = (tanggal or datetime.now()).strftime("%d %B %Y")
    lines = []
    header_lines = [line.strip() for line in pengaturan.header.splitlines() if line.strip()] 
    footer_lines = [line.strip() for line in pengaturan.footer.splitlines() if line.strip()]
    # Header
    lines.append("=" * LEBAR_BARIS)
    for line in header_lines:
        lines.append(line.center(LEBAR_BARIS))
    lines.append("="* LEBAR_BARIS)
    print("DEBUG header raw:", repr(pengaturan.header))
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
    subtotal = sum(item["subtotal"] for item in items)  # hitung ulang dari items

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

def hapus_produk_view(request):
    if request.method == "POST":
        produk_id = request.POST.get("produk_id")
        keranjang = request.session.get("keranjang", [])
        keranjang = [item for item in keranjang if str(item["produk_id"]) != str(produk_id)]
        request.session["keranjang"] = keranjang
        request.session.modified = True
        messages.success(request, "Produk dihapus dari keranjang.")
    return redirect("transaksi_penjualan")

def reset_transaksi_view(request):
    request.session["keranjang"] = []
    request.session["member_nama"] = ""
    request.session["tanggal_transaksi"] = None
    request.session["ongkir"] = 0
    request.session.pop("ongkir", None)
    request.session.modified = True
    messages.success(request, "Transaksi telah direset.")
    return redirect("transaksi_penjualan")

def cetak_nota_view(request, transaksi_id):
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

# lanjut ke flat_nota_view
def generate_flat_rows(transaksi, detail_list):
    rows = []
    hpp_rows = []
    metode_bayar = transaksi.metode_bayar if transaksi.metode_bayar else ""

    for item in detail_list:
        # fallback nama_member
        nama_member = transaksi.nama_member if transaksi.nama_member else "Member dihapus"
        
        if item.produk:
            nama_produk = item.produk.nama_produk
            harga_beli = item.produk.harga_beli
        else:
            nama_produk = item.nama_produk
            harga_beli = item.harga_satuan

        gabungan = f"{nama_member} {item.jumlah} {nama_produk}"
        subtotal = int(item.subtotal)
        rows.append([gabungan, "", subtotal, "", metode_bayar])

        # Mirror HPP
        hpp_gabungan = f"{nama_member} {item.jumlah} {nama_produk} hpp"
        hpp_subtotal = int(harga_beli * item.jumlah)
        hpp_rows.append([hpp_gabungan, "", hpp_subtotal, "", metode_bayar])
    
    # Ongkir (produk ada angka, HPP kosong). Tambahkan hanya jika ada.
    if transaksi.ongkos_kirim and transaksi.ongkos_kirim > 0:
        ongkir_text = f"{transaksi.nama_member} 1 Ongkir"
        rows.append([ongkir_text, "", int(transaksi.ongkos_kirim), "", metode_bayar])

        ongkir_hpp_text = f"{transaksi.nama_member} 1 Ongkir hpp"
        hpp_rows.append([ongkir_hpp_text, "", "", "", metode_bayar])

    # SET TOTAL HARGA pada baris terakhir PRODUK/ONGKIR (sebelum voucher)
    if rows:
        rows[-1][3] = int(transaksi.total_harga)

    # Voucher: produk isi dua kolom kanan (subtotal & total), HPP full kosong
    if transaksi.voucher and transaksi.voucher > 0:
        nilai_voucher = int(transaksi.voucher)
        voucher_text = f"{transaksi.nama_member} Voucher"

        # Produk: dua kolom kanan terisi nilai voucher
        rows.append([voucher_text, "", nilai_voucher, nilai_voucher, metode_bayar])

        # HPP: baris voucher kosong
        hpp_rows.append([f"{voucher_text} hpp", "", "", "", metode_bayar])

    # Konversi ke dict untuk template
    produk_rows = []
    for r in rows:
        produk_rows.append({
            "text": r[0],
            "empty": r[1],
            "subtotal": r[2] if r[2] != "" and r[2] is not None else "",
            "total": r[3] if r[3] != "" and r[3] is not None else "",
            "metode": r[4]
        })
    
    hpp_only_rows = []
    for r in hpp_rows:
        hpp_only_rows.append({
            "text": r[0],
            "empty": r[1],
            "subtotal": r[2] if r[2] != "" and r[2] is not None else "",
            "total": r[3] if r[3] != "" and r[3] is not None else "",
            "metode": r[4]
        })

    return {
        "produk": produk_rows,
        "hpp": hpp_only_rows
    }


def download_nota_as_image(request, transaksi_id):
    transaksi = TransaksiPenjualan.objects.get(pk=transaksi_id)
    detail = DetailPenjualan.objects.filter(transaksi=transaksi)
    pengaturan = FormatNota.objects.first()
    items = []
    for d in detail:
        # skip baris isi paket agar tidak duplikat

        if "(isi paket)" in d.nama_produk.lower():
            continue
        data = {
            "nama_produk": d.nama_produk,
            "jumlah": d.jumlah,
            "harga_satuan": d.harga_satuan,
            "subtotal": d.subtotal,
            "diskon": getattr(d, "diskon", 0),
            "catatan": getattr(d, "catatan", "")
        }

        # deteksi paket

        if d.nama_produk.startswith("Paket:"):
            paket_nama = d.nama_produk.replace("Paket:", "").strip()
            paket = Paket.objects.filter(nama_paket=paket_nama).first()
            if paket:
                data["is_paket"] = True
                data["isi_paket"] = [
                    {"nama_produk": pi.produk.nama_produk, "jumlah": pi.qty * d.jumlah}
                    for pi in paket.items.all()
                ]
            else:
                data["is_paket"] = False
        else:
            data["is_paket"] = False
        items.append(data)

    nota_text = format_nota_thermal(
        transaksi_id=transaksi.id_transaksi,
        pembeli=transaksi.nama_member,
        items=items,
        total=transaksi.total_harga,
        status=transaksi.status,
        ongkir=transaksi.ongkos_kirim,
        tanggal=transaksi.tanggal,
        pengaturan=pengaturan,
        voucher=transaksi.voucher
    )

    # Generate Picture from text
    
    # path font di dalam project
    font_path = os.path.join(settings.BASE_DIR, "pos_pintar", "static", "fonts", "cour.ttf")

    # load font dengan fallback

    try:
        font = ImageFont.truetype(font_path, size=14)
    except OSError:
        font_path = ImageFont.load_default()

    lines = nota_text.split("\n")
    max_width = max([font.getbbox(line)[2] for line in lines]) + 40
    x = 20
    line_height = font.getbbox("A")[3] - font.getbbox("A")[1] + 6
    y = 20
    img_height = line_height * len(lines) + 40

    image = Image.new("RGB", (max_width, img_height + 80), color="white")
    draw = ImageDraw.Draw(image)

    for line in lines:
        draw.text((x, y), line, font=font, fill="black")
        y += line_height
    # Save to buffer

    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    buffer.seek(0)
    
    response = HttpResponse(buffer.getvalue(), content_type="image/png")
    response['Content-Disposition'] = f'attachment; filename="nota_{transaksi.id_transaksi}.png"'
    return response

def transaksi_luar_list_view(request):
        # Ambil parameter bulan dari query string (?bulan=YYYY-MM)
    bulan = request.GET.get("bulan")
    today = timezone.now().date()

    if bulan:
        # parsing bulan jadi date
        year, month = map(int, bulan.split("-"))
        start_date = date(year, month, 1)
        # akhir bulan = awal bulan berikutnya - 1 hari
        if month == 12:
            end_date = date(year + 1, 1, 1) - timedelta(days=1)
        else:
            end_date = date(year, month + 1, 1) - timedelta(days=1)
    else:
        # default bulan ini
        start_date = today.replace(day=1)
        if start_date.month == 12:
            end_date = date(start_date.year + 1, 1, 1) - timedelta(days=1)
        else:
            end_date = date(start_date.year, start_date.month + 1, 1) - timedelta(days=1)
        bulan = start_date.strftime("%Y-%m")

    # prev & next bulan untuk navigasi
    prev_month = (start_date - timedelta(days=1)).strftime("%Y-%m")
    next_month = (end_date + timedelta(days=1)).strftime("%Y-%m")

    # filter transaksi luar sesuai bulan
    transaksi_luar = (
        TransaksiLuarPenjualan.objects
        .select_related("member")
        .filter(tanggal__gte=start_date, tanggal__lte=end_date)
        .order_by("-tanggal")
    )
    # Agregasi total per tipe transaksi
    tipe_map = dict(TransaksiLuarPenjualan.TIPE_CHOICES)
    summary = (
        transaksi_luar.values("tipe_transaksi")
        .annotate(total_nominal=Sum("nominal"))
        .order_by("tipe_transaksi")
    )
    for s in summary:
        s["tipe_label"] = tipe_map.get(s["tipe_transaksi"], s["tipe_transaksi"])

    context = {
        "transaksi_luar": transaksi_luar,
        "summary": summary,
        "bulan": bulan,
        "prev_bulan": prev_month,
        "next_bulan": next_month,
    }
    return render(request, "penjualan/transaksi_luar_list.html", context)

def transaksi_luar_create_view(request):
    if request.method == "POST":
        member_nama = (request.POST.get("member_nama") or "").strip()
        member = Member.objects.filter(nama__iexact=member_nama).first()

        form = TransaksiLuarPenjualanForm(request.POST)
        if form.is_valid():
            transaksi = form.save(commit=False)
            transaksi.member = member  # pastikan relasi terisi
            transaksi.status = "SELESAI"
            transaksi.save()
            return redirect("transaksi_luar_penjualan")
    else:
        form = TransaksiLuarPenjualanForm()

    members = Member.objects.all()
    return render(request, "penjualan/transaksi_luar_form.html", {"form": form, "members": members})

def transaksi_luar_export_excel(request):
    bulan = request.GET.get("bulan")
    today = timezone.now().date()

    if bulan:
        year, month = map(int, bulan.split("-"))
        start_date = datetime.date(year, month, 1)
        if month == 12:
            end_date = datetime.date(year + 1, 1, 1) - datetime.timedelta(days=1)
        else:
            end_date = datetime.date(year, month + 1, 1) - datetime.timedelta(days=1)
    else:
        start_date = today.replace(day=1)
        if start_date.month == 12:
            end_date = datetime.date(start_date.year + 1, 1, 1) - datetime.timedelta(days=1)
        else:
            end_date = datetime.date(start_date.year, start_date.month + 1, 1) - datetime.timedelta(days=1)

    bulan_display = start_date.strftime("%B %Y")
    # filter transaksi bulan ini
    transaksi_luar = (
        TransaksiLuarPenjualan.objects
        .select_related("member")
        .filter(tanggal__date__gte=start_date, tanggal__date__lte=end_date)
        .order_by("tanggal")
    )

    summary = (
        transaksi_luar.values("tipe_transaksi")
        .annotate(total_nominal=Sum("nominal"))
        .order_by("tipe_transaksi")
    )

    # buat workbook
    wb = Workbook()

    # --- Sheet 1: Transaksi Luar Penjualan ---
    ws1 = wb.active
    ws1.title = "Transaksi Luar Penjualan"
    ws1.append([f"Transaksi Luar Penjualan Bulan {bulan_display}"])
    ws1.append([])
    ws1.append(["Tanggal", "Member", "Tipe", "Nominal", "Metode Bayar", "Laba", "Catatan"])

    for t in transaksi_luar:
        ws1.append([
            t.tanggal.strftime("%d-%m-%Y"),
            t.member.nama if t.member else "-",
            t.get_tipe_transaksi_display(),
            t.nominal,
            t.get_metode_bayar_display(),
            t.laba if t.laba else "",
            t.catatan or ""
        ])

    # --- Sheet 2: Ringkasan per Tipe ---
    ws2 = wb.create_sheet(title="Ringkasan per Tipe")
    ws2.append([f"Ringkasan per Tipe Bulan {bulan_display}"])
    ws2.append([])
    ws2.append(["Tipe Transaksi", "Total Nominal"])

    choices = dict(TransaksiLuarPenjualan._meta.get_field("tipe_transaksi").choices)

    for s in summary:
        ws2.append([
            choices.get(s["tipe_transaksi"], s["tipe_transaksi"]), s["total_nominal"]
        ])

    # response HTTP untuk download
    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    filename = f"transaksi_luar_{start_date.strftime('%Y_%m')}.xlsx"
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    wb.save(response)
    return response
