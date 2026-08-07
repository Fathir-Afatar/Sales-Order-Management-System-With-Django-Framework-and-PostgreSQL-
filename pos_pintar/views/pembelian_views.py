# Standard library
from datetime import date, datetime
from dateutil.relativedelta import relativedelta

# Django
from django.shortcuts import render, redirect
from django.contrib import messages
from django.db.models import Sum
from django.utils.translation import gettext_lazy as _
from django.contrib.auth.decorators import login_required

# Local application
from pos_pintar.services import pembelian_services
from pos_pintar.models import Produk, Supplier
from pos_pintar.models import TransaksiPembelian, Produk, Supplier

@login_required
def pembelian_form(request):
    """
    Render the purchase form view.

    This view allows users to create a new purchase transaction.
    It processes product selections, quantities, and purchase prices,
    applies discount percentage, calculates totals, and saves the
    purchase via pembelian_services. On success, it redirects to
    the purchase list.

    Args:
        request (HttpRequest): The incoming HTTP request containing
            GET or POST parameters.
    
    Returns:
        HttpResponse: Rendered HTML page 'pembelian/form.html' with
        product and supplier lists, or redirect after save.
    """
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
            messages.error(request, _(
                "Gagal menyimpan pembelian: %(error)s") % {"error": e})

    return render(request, "pembelian/form.html", {
        "produk_list": produk_list,
        "supplier_list": supplier_list
    })

def pembelian_simpan(request):
    """
    Save a purchase transaction.

    This view processes POST requests to save a purchase transaction
    with selected products, quantities, and purchase prices. It calculates
    subtotal and total, then saves purchase via pembelian_services.

    Args:
        request (HttpRequest): The incoming HTTP request containing
            POST parameters.
    
    Returns:
        HttpRespinseRedirect: Redirect to 'pembelian_list' after save.
    """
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
                nama_supplier=nama_supplier
            )
            messages.success(request, _("Pembelian berhasil disimpan."))

        except Exception as e:
            messages.error(request, _("Gagal menyimpan pembelian: %(error)s") % {"error": e})
        return redirect("pembelian_list")

MONTH_ID = ["Januari","Februari","Maret","April","Mei","Juni",
            "Juli","Agustus","September","Oktober","November","Desember"]

@login_required
def pembelian_list(request):
    """
    Render the purchase history list view.

    This view retrieves purchase transactions for a given month,
    calculates totals for valid and void transactions, and prepares
    navigation labels for previous and next months.

    Args:
        request (HttpRequest): The incoming HTTP request containing
            GET parameter 'bulan' (str, optional) in "YYYY-MM" format.

    Returns:
        HttpResponse: Rendered HTML page 'pembelian/list.html' with
        purchase history and summary data.
    """
    bulan_str = request.GET.get("bulan")
    if not bulan_str:
        today = date.today()
        bulan_str = f"{today.year}-{today.month:02d}"

    year, month = map(int, bulan_str.split("-"))
    current_date = datetime(year, month, 1)

    prev_date = current_date - relativedelta(months=1)
    next_date = current_date + relativedelta(months=1)

    histori = pembelian_services.get_histori_pembelian(bulan_str)

    histori_valid = histori.exclude(status="VOID")
    jumlah_transaksi = histori_valid.count()
    total_pembelian = histori_valid.aggregate(total=Sum(
        "total_harga"))["total"] or 0

    histori_void = histori.filter(status="VOID")
    jumlah_transaksi_void = histori_void.count()
    total_pembelian_void = histori_void.aggregate(
        total=Sum("total_harga"))["total"] or 0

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
    """
    Clean and convert a Rupiah string to float.

    This utility function removes "Rp" and commas from a string,
    then converts it to a float. Returns 0.0 if conversion fails.

    Args:
        rp_string (str): Rupiah string (e.g., "Rp 10,000").
    
    Returns:
        float: Numeric value of the Rupiah string.
    """
    try:
        angka = rp_string.replace("Rp", "").replace(",", "").strip()
        return float(angka)
    except:
        return 0.0

@login_required
def pembelian_detail(request, pembelian_id):
    """
    Render the purchase detail view.
    
    This view retrieves a specific purchase transaction and its details,
    calculates subtotal, discount, and total, then renders them in the
    'pembelian/detail.html' template.

    Args:
        request (HttpRequest): The incoming HTTP request.
        pembelian_id (int): Primary key of the purchase transaction.
    
    Returns:
        HttpResponse: Rendered HTML page with purchase details.
    """
    pembelian = TransaksiPembelian.objects.select_related(
        "supplier").filter(id_pembelian=pembelian_id).first()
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
    """
    Deprecated: This function is no longer used.
    """
    pembelian = TransaksiPembelian.objects.get(id_pembelian=pembelian_id)
    rows = pembelian_services.generate_flat_nota_pembelian(pembelian_id)
    return render(request, "pembelian/flat_nota.html", {
        "header": pembelian,
        "rows": rows
    })
