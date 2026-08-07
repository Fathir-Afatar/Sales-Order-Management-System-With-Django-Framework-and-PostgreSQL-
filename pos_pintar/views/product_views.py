# Standard library
import calendar
from datetime import date
from calendar import monthrange

# Third-party
import pandas as pd
import openpyxl # type: ignore

# Django
from django.http import HttpResponse
from django.utils.timezone import now
from django.db.models import F, ExpressionWrapper, FloatField, IntegerField
from django.utils.translation import gettext_lazy as _
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages

# Local application
from pos_pintar.services import product_services
from pos_pintar.models.produk import Produk, PaketItem, Paket
from pos_pintar.models.log import LogHargaBeliHargaJual

@login_required
def produk_form(request, pk=None):
    """
    Render the product form view.

    This view allows adding or editing a product. It retrieves the product
    by ID if provided, validates numeric fields, and saves 
        via product_services.
    On success, redirects to the product list.

    Args:
        request (HttpRequest): The incoming HTTP request.
        pk (int, optional): Product ID for editing. If None, a new product
            is created.
        
    Returns:
        HttpResponse: Rendered HTML page 'produk/form.html' 
            with prodcut data,
        or redirect to 'produk_list' after save.
    """
    produk = product_services.get_produk_by_id(pk) if pk else None
    
    if pk and not produk:
        messages.error(request, _("Produk tidak ditemukan"))
        return redirect("produk_list")

    if request.method == "POST":
        kategori_produk = request.POST.get("kategori_produk").strip()
        try:
            data = {
                "nama_produk": request.POST.get("nama_produk").strip(),
                "kode_produk": request.POST.get("kode_produk").strip(),
                "kategori_produk": kategori_produk,
                "merk": request.POST.get("merk").strip(),
                "harga_beli": product_services.bersihkan_angka(
                    request.POST.get("harga_beli")),
                "harga_jual": product_services.bersihkan_angka(
                    request.POST.get("harga_jual")),
                "stok": product_services.safe_int(request.POST.get("stok")),
                "berat": product_services.safe_float(request.POST.get("berat")),
            }
        except ValueError as e:
            messages.error(request, _(
                "Pastikan semua angka valid. Detail: %(error)s") % {"error": e})
            return render(request, "produk/form.html", {"produk": produk})
        try:
            if pk:
                product_services.update_produk(pk, data)
                messages.success(
                    request, f"Produk '{data['nama_produk']}' berhasil diperbarui")
            else:
                product_services.tambah_produk(data)
                messages.success(
                    request, f"Produk '{data['nama_produk']}' berhasil ditambahkan.")
            return redirect("produk_list")
        except Exception as e:
            messages.error(
                request, _("Gagal menyimpan produk: %(error)s") % {"error": e})
    return render(request, "produk/form.html", {"produk": produk})

def produk_delete(request, pk):
    """
    Delete a product by ID.

    This view deletes a product using product_services. On success, shows
    a success message; on failure, shows an error message.

    Args:
        request (HttpRequest): The incoming HTTP request.
        pk (int): Product ID.
    
    Returns:
        HttpResponseRedirect: Redirect to 'produk_list'.
    """
    try:
        product_services.hapus_produk(pk)
        messages.success(request, _("Produk berhasil dihapus."))
    except Exception as e:
        messages.error(
            request, _("Gagal menghapus produk: %(error)s") % {"error": e})
    return redirect("produk_list")

@login_required
def produk_import(request):
    """
    Import products from Excel or CSV file.

    This view supports two actions:
        - "preview": Load the uploaded file, validate required columns,
            and show a preview of the first 10 rows.
        - "import": Create product records from the previewd data stored
            in session, then clear the preview.
    
    Args:
        request (HttpRequest): The incoming HTTP request containing
            POST parameters and uploaded file.

    Returns:
        HttpResponse: Rendered HTML page 'produk/import.html' with preview,
        or redirect to 'produk_list' after import.
    """
    preview = None
    if request.method == "POST":
        action = request.POST.get("action")

        if action == "preview" and request.FILES.get("file_excel"):
            file = request.FILES["file_excel"]
            df = pd.read_excel(file) if file.name.endswith(".xlsx") else pd.read_csv(file)
            df.columns = [col.strip().replace(" ", "_") for col in df.columns]
            required = {"Nama", "Kode", "Kategori", "Merk", 
                        "Harga_Beli", "Harga_Jual", "Stok", "Berat"}
            if not required.issubset(df.columns):
                messages.error(request, _("Format kolom salah."))
                return redirect("produk_import")

            preview = df.head(10).to_dict(orient="records")
            request.session["produk_preview"] = df.to_dict(orient="records")
            return render(request, "produk/import.html", {"preview": preview})

        elif action == "import":
            data_rows = request.session.get("produk_preview", [])
            count = 0
            for idx, row in enumerate(data_rows):
                try:
                    data = {
                        "nama_produk": row["Nama"],
                        "kode_produk": row["Kode"],
                        "kategori_produk": str(row["Kategori"]).strip(),
                        "merk": row["Merk"],
                        "harga_beli": product_services.bersihkan_angka(
                            row["Harga_Beli"]),
                        "harga_jual": product_services.bersihkan_angka(
                            row["Harga_Jual"]),
                        "stok": int(row["Stok"]),
                        "berat": float(row["Berat"]),
                    }
                    product_services.tambah_produk(data)
                    count += 1
                except Exception as e:
                    print("[ERROR] Gagal tambah produk:", row.get("Nama"), "-", e)

            request.session.pop("produk_preview", None)
            messages.success(
                request, _("%(count)s produk berhasil diimport.") % {"count": count})
            return redirect("produk_list")

    return render(request, "produk/import.html")

@login_required
def produk_list(request):
    """
    Render the product list view.

    This view retrieves all products and applies optional filters by
    category and name. It calculates totals for stock, purchase value,
    sales values, margin, and weight, then renders them in the product list.

    Args:
        request (HttpRequest): The incoming HTTP request containing
            GET parameters:
            - "kategory" (str, optional): Filter by product category.
            - "nama" (str, optional): Filter by product name keyword.
    
    Returns:
        HttpResponse: Rendered HTML page 'produk/list.html' with product
        list, filters, and summary totals.
    """
    kategori = request.GET.get("kategori", "").strip().lower()
    keyword = request.GET.get("nama", "").strip().lower()

    produk_list = product_services.semua_produk()
    hasil = []

    for p in produk_list:
        nama_kategori = p.kategori_produk.lower() if p.kategori_produk else ""
        nama_produk = p.nama_produk.lower() if p.nama_produk else ""

        if kategori and kategori not in nama_kategori:
            continue
        if keyword and keyword not in nama_produk:
            continue
        hasil.append(p)
    jumlah_produk = len(hasil)
    total_stok = sum(p.stok for p in hasil)
    total_nilai_beli = sum(p.stok * p.harga_beli for p in hasil)
    total_nilai_jual = sum(p.stok * p.harga_jual for p in hasil)

    total_selisih = sum((p.harga_jual - p.harga_beli) * p.stok for p in hasil)
    total_berat = sum(p.berat for p in hasil if p.berat)

    return render(request, "produk/list.html", {
        "produk_list": hasil,
        "kategori_list": sorted(set(
            p.kategori_produk for p in produk_list if p.kategori_produk)),
        "filter_kategori": kategori,
        "filter_nama": keyword,
        "jumlah_produk": jumlah_produk,
        "total_stok": total_stok,
        "total_nilai_beli": total_nilai_beli,
        "total_nilai_jual": total_nilai_jual,
        "total_selisih": total_selisih,
        "total_berat": total_berat,
    })


def export_products_excel(request):
    """
    Export all products to an Excel file.

    This view generates an Excel workbook containing product data
    (name, code, category, brand, purchase price, sale price, margin, 
    stock, and weight) and returns it as downloadable response.

    Args:
        request (HttpRequest): The incoming HTTP request.

    Returns:
        HttpResponse: Excel file response with product data.
    """
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Products"

    # Header Kolom 

    ws.append(["Nama", "Kode", "Kategori", "Merk", "Harga Beli", 
               "Harga Jual", "Selisih(Laba)","% Margin", "Stok", "Berat"])

    # Isi data dari database
    for produk in Produk.objects.all():
        ws.append([
            produk.nama_produk,
            produk.kode_produk,
            produk.kategori_produk,
            produk.merk,
            produk.harga_beli,
            produk.harga_jual,
            produk.selisih,
            produk.margin,
            produk.stok,
            produk.berat
        ])
    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response['Content-Disposition'] = 'attachment; filename=products.xlsx'
    wb.save(response)
    return response

@login_required
def paket_form(request, id_paket=None):
    """
    Render the package form view.

    This view allows adding or editing a product package (Paket).
    It saves package details and associated items. On success,
    redirects to the package list.

    Args:
        request (HttpRequest): The incoming HTTP request.
        id_paket (int, optinal): Package ID for editing. IF None,
            a new package is created.
    
    Returns:
        HttpResponse: Rendered HTML page 'produk/paket_form.html' with
        package and product list, or redirect to 'paket_list' after save.
    """
    if id_paket:
        paket = get_object_or_404(Paket, pk=id_paket)
    else:
        paket = Paket()

    if request.method == "POST":
        paket.nama_paket = request.POST.get("nama_paket")
        paket.kode_paket = request.POST.get("kode_paket")
        paket.mode_harga = request.POST.get("mode_harga")
        paket.harga_manual = request.POST.get("harga_manual") or None
        paket.markup_persen = request.POST.get("markup_persen") or 0
        paket.save()

        # hapus item lama kalau edit
        PaketItem.objects.filter(paket=paket).delete()

        # ambil produk dari form
        produk_ids = request.POST.getlist("produk_id")
        for pid in produk_ids:
            qty = request.POST.get(f"qty_{pid}")
            if pid and qty and qty.strip():
                PaketItem.objects.create(
                    paket=paket,
                    produk_id=pid,
                    qty=int(qty)
                )

        messages.success(request, _("Paket berhasil disimpan."))
        return redirect("paket_list")

    produk_list = product_services.semua_produk()
    return render(request, "produk/paket_form.html", 
                  {"paket": paket, 
                   "produk_list": produk_list})

@login_required
def paket_list(request):
    """
    Render the package list view.

    This view retrieves all Paket records and renders them in
    'produk/paket_list.html'.

    Args:
        request (HttpRequest): The incoming HTTP request.

    Returns:
        HttpResponse: Rendered HTML page with package list.
    """
    paket_list = Paket.objects.all()
    return render(request, "produk/paket_list.html", 
                  {"paket_list": paket_list})

def hapus_paket(request, id_paket):
    """
    Delete a package by ID

    This view deletes a Paket record and redirects to the package list.

    Args:
        request (HttpRequest): The incoming HTTP request.
        id_paket (int): Package ID.
    
    Returns:
        HttpResponseRedirect: Redirect to 'paket_list'.
    """
    paket = get_object_or_404(Paket, pk=id_paket)
    paket.delete()
    messages.success(request, f"Paket {paket.nama_paket} berhasil dihapus.")
    return redirect("paket_list")

@login_required
def log_harga_view(request):
    """
    Render the price log view.

    This view retrieves price change logs (purchase/sale prices) for
    products in a given month and year. It prepares navigation for
    previous and next months and renders them in 'produk/log_harga.html'.

    Args:
        request (HttpRequest): The incoming HTTP request containing
            GET parameters 'bulan' and 'tahun'.
    
    Returns:
        HttpResponse: Rendered HTML page with price logs and navigation.
    """
    today = now().date()
    bulan = int(request.GET.get("bulan") or today.month)
    tahun = int(request.GET.get("tahun") or today.year)

    logs = LogHargaBeliHargaJual.objects.filter(
        tanggal__year=tahun, tanggal__month=bulan).order_by("-id", "-tanggal")

    latest_log_id = logs.first().id if logs.exists() else None

    produk_map = {p.kode_produk: p.nama_produk for p in Produk.objects.all()}

    prev_month = bulan -1 if bulan > 1 else 12
    prev_year = tahun if bulan > 1 else tahun - 1
    next_month = bulan + 1 if bulan < 12 else 1
    next_year = tahun if bulan < 12 else tahun + 1
    bulan_list = [(i, calendar.month_name[i]) for i in range(1, 13)]
    bulan_nama = calendar.month_name[bulan]

    return render(request, "produk/log_harga.html", {
        "logs": logs,
        "bulan": bulan,
        "tahun": tahun,
        "latest_log_id": latest_log_id,
        "produk_map": produk_map,
        "tahun": tahun,
        "prev_month": prev_month,
        "prev_year": prev_year,
        "next_month": next_month,
        "next_year": next_year,
        "bulan_list": bulan_list,
        "bulan_nama": bulan_nama,
    })

@login_required
def kartu_harga_view(request):
    """
    Render the price and card view for a product.

    This view retrieves price change logs for a specific product in a
    given month and year. It calculates margin percentage and difference
    values, organizes logs by date, and renders them in
    'produk/kartu_harga.html'.

    Args:
        requts (HttpRequest): The incoming HTTP request containg
            GET parameters 'bulan', 'tahun', and 'produk_id'.
    
    Returns:
        HttpResponse: Rendered HTML page with product list, selected
        product, and daily price logs.
    """
    today = now().date()
    bulan = int(request.GET.get("bulan") or today.month)
    tahun = int(request.GET.get("tahun") or today.year)
    produk_id = request.GET.get("produk_id")

    produk_list = Produk.objects.all().order_by("nama_produk")

    produk = None
    if produk_id and produk_id.strip():
        try:
            produk = Produk.objects.get(id_produk=int(produk_id))
        except (ValueError, Produk.DoesNotExist):
            produk = None


    bulan_nama = [
        "Januari","Februari","Maret","April","Mei","Juni",
        "Juli","Agustus","September","Oktober","November","Desember"
    ][bulan-1]

    logs = []
    log_map = {}
    if produk:
        # annotate margin_persen_calc (float)
        logs = (
            LogHargaBeliHargaJual.objects
            .filter(produk=produk, tanggal__year=tahun, tanggal__month=bulan)
            .annotate(
                margin_persen_calc=ExpressionWrapper(
                    (F("harga_jual") - F("harga_beli")) * 100.0 / F("harga_beli"),
                    output_field=FloatField()
                ),
                selisih_value=ExpressionWrapper(
                    F("harga_jual") - F("harga_beli"),
                    output_field=IntegerField()
                )
            )
            .order_by("tanggal", "id")
        )

        for log in logs:
            log_map.setdefault(log.tanggal, []).append(log)

    days_in_month = calendar.monthrange(tahun, bulan)[1]
    tanggal_list = [date(tahun, bulan, d) for d in range(1, days_in_month+1)]
    rows = [{"tanggal": tgl, 
             "logs": log_map.get(tgl, [])} for tgl in tanggal_list]

    return render(request, "produk/kartu_harga.html", {
        "produk_list": produk_list,
        "produk": produk,
        "rows": rows,
        "bulan": bulan,
        "tahun": tahun,
        "bulan_nama": bulan_nama,
        "bulan_list": [(i, [
            "Januari","Februari","Maret","April","Mei","Juni",
            "Juli","Agustus","September","Oktober","November","Desember"
        ][i-1]) for i in range(1, 13)],
        "today": today,
    })

@login_required
def produk_detail(request, pk):
    """
    Render the product detail view.

    This view retrieves a specific product by primary key and renders
    the 'produk/detail.html' template with product information.

    Args:
        request (HttpRequest): The incoming HTTP request.
        pk (int): Product ID.
    
    Returns:
        HttpResponse: Rendered HTML page with product details.
    """
    produk = get_object_or_404(Produk, pk=pk)

    return render(request, "produk/detail.html", {"produk": produk})
