from django.shortcuts import render, redirect
from django.contrib import messages
from datetime import date, datetime
from dateutil.relativedelta import relativedelta
from pos_pintar.services import pembelian_services
from pos_pintar.models import Produk, Supplier
from pos_pintar.models import TransaksiPembelian, Produk, Supplier
from django.db.models import Sum, Q
from django.utils.translation import gettext_lazy as _
from django.contrib.auth.decorators import login_required

@login_required
def pembelian_form(request):
    produk_list = Produk.objects.all()
    supplier_list = Supplier.objects.all()

    if request.method == "POST":
        supplier_id = request.POST.get("supplier_id")
        daftar_barang = []
        subtotal = 0.0

        for kode_produk in request.POST.getlist("kode_produk"):
            qty = int(request.POST.get(f"qty_{kode_produk}", 0))
            harga_beli = float(request.POST.get(f"harga_beli_{kode_produk}", 0))
            if qty > 0 and harga_beli > 0:
                total_item = qty * harga_beli
                subtotal += total_item
                produk = Produk.objects.filter(kode_produk=kode_produk).first()
                daftar_barang.append({
                    "kode_produk": kode_produk,
                    "nama_produk": produk.nama_produk if produk else "-",
                    "qty": qty,
                    "harga_beli": harga_beli,
                    "subtotal": total_item
                })
        # Ambil diskon persen dari form
        diskon_persen = float(request.POST.get("diskon_persen", 0))
        if diskon_persen < 0:
            diskon_persen = 0
        elif diskon_persen > 100:
            diskon_persen = 100
        nominal_diskon = subtotal * diskon_persen / 100
        total_akhir = subtotal - nominal_diskon

        supplier = Supplier.objects.filter(id_supplier=supplier_id).first()
        nama_supplier = (
            getattr(supplier, "nama_supplier", None)
            or getattr(supplier, "nama", None)
            or "-"
        )

        try:
            pembelian_services.tambah_pembelian(
                supplier_id,
                daftar_barang,
                subtotal=subtotal,
                diskon_persen=diskon_persen,
                nominal_diskon=nominal_diskon,
                total_akhir=total_akhir,
                nama_supplier=nama_supplier)
            messages.success(request, _("Pembelian berhasil disimpan."))
            return redirect("pembelian_list")
        except Exception as e:
            messages.error(request, _("Gagal menyimpan pembelian: %(error)s") % {"error": e})

    return render(request, "pembelian/form.html", {
        "produk_list": produk_list,
        "supplier_list": supplier_list
    })

def pembelian_simpan(request):
    if request.method == "POST":
        supplier_id = request.POST.get("supplier_id")
        produk_terpilih = []

        for kode_produk in request.POST.getlist("kode_produk"):
            qty = int(request.POST.get(f"qty_{kode_produk}", 0))
            harga_beli = float(request.POST.get(f"harga_beli_{kode_produk}", 0))
            if qty > 0 and harga_beli > 0:
                produk_terpilih.append({
                    "kode_produk": kode_produk,
                    "qty": qty,
                    "harga_beli": harga_beli
                })

        supplier = Supplier.objects.filter(id_supplier=supplier_id).first()
        nama_supplier = supplier.nama if supplier else "-"

        try:
            pembelian_services.tambah_pembelian(
                supplier_id,
                produk_terpilih,
                subtotal=sum(p["qty"] * p["harga_beli"] for p in produk_terpilih),
                diskon_persen=0,
                nominal_diskon=0,
                total_akhir=sum(p["qty"] * p["harga_beli"] for p in produk_terpilih),
                nama_supplier=nama_supplier   # <-- kirim ke service
            )
            messages.success(request, _("Pembelian berhasil disimpan."))

        except Exception as e:
            messages.error(request, _("Gagal menyimpan pembelian: %(error)s") % {"error": e})
        return redirect("pembelian_list")

MONTH_ID = ["Januari","Februari","Maret","April","Mei","Juni","Juli","Agustus","September","Oktober","November","Desember"]

@login_required
def pembelian_list(request):
    bulan_str = request.GET.get("bulan")
    if not bulan_str:
        today = date.today()
        bulan_str = f"{today.year}-{today.month:02d}"

    year, month = map(int, bulan_str.split("-"))
    current_date = datetime(year, month, 1)

    prev_date = current_date - relativedelta(months=1)
    next_date = current_date + relativedelta(months=1)

    histori = pembelian_services.get_histori_pembelian(bulan_str)

    # Hitung jumlah transaksi dan total pembelian kecuali VOID atau VOID_PEMBELIAN
    histori_valid = histori.exclude(status="VOID")
    jumlah_transaksi = histori_valid.count()
    total_pembelian = histori_valid.aggregate(total=Sum("total_harga"))["total"] or 0

    # Hitung jumlah transaksi khusus VOID atau VOID_PEMBELIAN
    histori_void = histori.filter(status="VOID")
    jumlah_transaksi_void = histori_void.count()
    total_pembelian_void = histori_void.aggregate(total=Sum("total_harga"))["total"] or 0


    context = {
        "pembelian_list": histori,
        "bulan": bulan_str,
        "prev_bulan": prev_date.strftime("%Y-%m"),
        "next_bulan": next_date.strftime("%Y-%m"),
        "prev_label": f"{MONTH_ID[prev_date.month-1]} {prev_date.year}",
        "next_label": f"{MONTH_ID[next_date.month-1]} {next_date.year}",
        "current_label": f"{MONTH_ID[current_date.month-1]} {current_date.year}",
        "jumlah_transaksi": jumlah_transaksi,
        "total_pembelian": total_pembelian,
        "jumlah_transaksi_void": jumlah_transaksi_void,
        "total_pembelian_void": total_pembelian_void,
    }
    return render(request, "pembelian/list.html", context)


def bersihkan_rupiah(rp_string):
    try:
        angka = rp_string.replace("Rp", "").replace(",", "").strip()
        return float(angka)
    except:
        return 0.0

@login_required
def pembelian_detail(request, pembelian_id):
    pembelian = TransaksiPembelian.objects.select_related("supplier").filter(id_pembelian=pembelian_id).first()
    detail = pembelian_services.get_detail_pembelian(pembelian_id)
    subtotal = pembelian.subtotal or 0
    diskon_persen = pembelian.diskon_persen or 0
    nominal_diskon = pembelian.nominal_diskon or 0
    total_harga = pembelian.total_harga or subtotal
    
    return render(request, "pembelian/detail.html", {
        "header": pembelian,
        "detail": detail,
        "subtotal": subtotal,
        "diskon_persen": diskon_persen,
        "nominal_diskon": nominal_diskon,
        "total_harga": total_harga
    })

@login_required
def pembelian_flat_nota(request, pembelian_id):
    pembelian = TransaksiPembelian.objects.get(id_pembelian=pembelian_id)
    rows = pembelian_services.generate_flat_nota_pembelian(pembelian_id)
    return render(request, "pembelian/flat_nota.html", {
        "header": pembelian,
        "rows": rows
    })
