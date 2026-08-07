# Standard library
import calendar
from datetime import datetime, date, timedelta
from dateutil.relativedelta import relativedelta

# Third-party
import openpyxl # type: ignore
from openpyxl.styles import Font # type: ignore

# Django
from django.shortcuts import render, redirect
from django.contrib import messages
from django.db.models import Sum, F, Q, Subquery, OuterRef
from django.http import HttpResponse, JsonResponse
from django.utils.translation import gettext_lazy as _
from django.contrib.auth.decorators import login_required

# Local application
from pos_pintar.services import stok_services
from pos_pintar.models import (TransaksiPembelian, TransaksiPenjualan,
                               LogStok, Produk)

@login_required
def kartu_stok_view(request):
    """
    Render the stock card view.

    This view allows users to display or export a stock card for a
    specific product, month, and year. It retrieves product stock
    movements (in, out, damaged, office use, returns, void) and
    calutaltes totals. On export, it generates an Excel file.

    Args:
        request (HttpRequest): The incoming HTTP request containing
            POST parameters 'bulan', 'tahun', and 'nama_barang'.
    
    Returns:
        HttpResponse: Rendered HTML page 'stok/kartu_stok.html' with
        stock card data and totals, or Excel file on export.
    """
    daftar_nama_barang = stok_services.get_daftar_nama_barang()
    tahun_sekarang = date.today().year
    daftar_tahun = list(range(tahun_sekarang - 3, tahun_sekarang + 4)) # fleksibel
    nama_bulan_map = {
        1: "Januari", 2: "Februari", 3: "Maret", 4: "April",
        5: "Mei", 6: "Juni", 7: "Juli", 8: "Agustus",
        9: "September", 10: "Oktober", 11: "November", 12: "Desember"
    }
    daftar_bulan = [(i, nama_bulan_map[i]) for i in range(1, 13)]

    kartu = []
    total_masuk = 0
    total_keluar = 0
    total_rusak = 0
    total_kantor = 0
    total_return= 0
    total_akhir = 0
    total_void = 0
    nama_barang = ""
    bulan = None
    tahun = None
    bulan_nama = ""

    if request.method == "POST":
        # tombol mana?
        is_export = "export_excel" in request.POST
        is_tampilkan = "tampilkan" in request.POST

        # ambil bulan/tahun dengan aman
        bulan_str = request.POST.get("bulan")
        tahun_str = request.POST.get("tahun")

        if not bulan_str or not tahun_str:
            messages.warning(request, _("Bulan dan tahun wajib diisi."))
        else:
            try:
                bulan = int(bulan_str)
                tahun = int(tahun_str)
                bulan_nama = nama_bulan_map.get(bulan, str(bulan))
            except ValueError:
                messages.warning(request, _("Format bulan/tahun tidak valid."))

            if is_export and bulan and tahun:
                return stok_services.export_kartu_stok_excel(bulan, tahun)

            if is_tampilkan and bulan and tahun:
                nama_barang = request.POST.get("nama_barang")
                if not nama_barang:
                    messages.warning(
                        request, _("Barang harus dipilih untuk menampilkan kartu stok."))
                else:
                    produk_id = stok_services.get_produk_id_by_nama(nama_barang)
                    if produk_id:
                        hasil = stok_services.generate_kartu_stok(produk_id, 
                                                                  bulan, tahun)
                        kartu = hasil["kartu"]
                        total_masuk = hasil["total_masuk"]
                        total_keluar = hasil["total_keluar"]
                        total_rusak = hasil["total_rusak"]
                        total_kantor = hasil["total_kantor"]
                        total_return = hasil["total_return"]
                        total_akhir = hasil["total_akhir"]
                        total_void = sum([row["void_val"] for row in kartu])
                    else:
                        messages.warning(request, _("Produk tidak ditemukan."))

    return render(request, "stok/kartu_stok.html", {
        "daftar_nama_barang": daftar_nama_barang,
        "daftar_bulan": daftar_bulan,
        "daftar_tahun": daftar_tahun,
        "kartu": kartu,
        "total_masuk": total_masuk,
        "total_keluar": total_keluar,
        "total_akhir": total_akhir,
        "total_rusak": total_rusak,
        "total_kantor": total_kantor,
        "total_return": total_return,
        "total_void": total_void,
        "nama_barang": nama_barang,
        "bulan": bulan,
        "tahun": tahun,
        "bulan_nama": bulan_nama
    })

@login_required
def ringkasan_stok_view(request):
    """
    Render the stock summary view.

    This view retrieves the final stock of all products for a given
    date (default: today). It calculcates the total number of products
    and total stock, then renders them in 'stok/ringkasan_stok.html'.

    Args:
        request (HttpRequest): The incoming HTTP request containing
            GET parameter 'tanggal' (str, optional) in "YYYY-MM-DD" or
            "DD/MM/YYYY" format.
    
    Returns:
        HttpResponse: Rendered HTML page with stock summary data.
    """
    tanggal = request.GET.get("tanggal") or datetime.now().strftime("%Y-%m-%d")
    if "/"  in tanggal:
        try:
            tanggal_obj = datetime.strptime(tanggal, "%d/%m/%Y")
            tanggal = tanggal_obj.strftime("%Y-%m-%d")
        except ValueError:
            tanggal_obj = datetime.now()
    else:
        try:
            tanggal_obj = datetime.strptime(tanggal, "%Y-%m-%d")
        except ValueError:
            tanggal_obj = datetime.now()
    tanggal_label = tanggal_obj.strftime("%d %B %Y")

    ringkasan = stok_services.get_stok_akhir_semua_produk(tanggal)

    # Hitung overview
    jumlah_produk = len(ringkasan)
    total_stok_akhir = sum(item["stok"] for item in ringkasan)

    return render(request, "stok/ringkasan_stok.html", {
        "tanggal": tanggal,
        "tanggal_label": tanggal_label,
        "ringkasan": ringkasan,
        "jumlah_produk": jumlah_produk,
        "total_stok_akhir": total_stok_akhir,
    })

@login_required
def audit_log_harian_view(request, produk_id):
    """
    Render the daily audit log view for a product.

    This view retrieves daily stock logs for a specific product and
    date, ordered by timestamp. It also provides navigation to previous
    and next dates. If the product does not exist, a placeholder name
    is shown.

    Args:
        request (HttpRequest): The incoming HTTP request containing
            GET parameter 'tanggal' (str, optional) in "YYY-MM-DD".
        produk_id (int): Product ID

    Returns:
        HttpResponse: Rendered HTML page 'stok/log_harian.html' with
        product name, logs, and navigation dates.
    """
    tanggal_str = request.GET.get("tanggal") or datetime.now().strftime("%Y-%m-%d")
    try:
        tanggal_obj = datetime.strptime(tanggal_str.strip(), "%Y-%m-%d")
    except ValueError:
        tanggal_obj = datetime.now()
    logs = stok_services.cek_log_harian(
        produk_id, tanggal_obj.strftime("%Y-%m-%d")).order_by(
            "-tanggal", "-id_log")

    try:
        produk = Produk.objects.get(id_produk=produk_id)
        nama_produk = produk.nama_produk
    except Produk.DoesNotExist:
        nama_produk = _("(Produk tidak ditemukan)")

    # Tambahkan prev/next
    prev_date = (tanggal_obj - timedelta(days=1)).strftime("%Y-%m-%d")
    next_date = (tanggal_obj + timedelta(days=1)).strftime("%Y-%m-%d")

    return render(request, "stok/log_harian.html", {
        "produk_id": produk_id,
        "nama_produk": nama_produk,
        "tanggal": tanggal_obj,
        "logs": logs,
        "prev_date": prev_date,
        "next_date": next_date,
    })

@login_required
def audit_log_bulanan_view(request, produk_id):
    """
    Render the monthly audit log view for a product.

    This view retrieves monthly stock logs for a specific product,
    ordered by date and log ID. It also prepares navigation to previous
    and next months, and displays product information.

    Args:
        request (HttpRequest): The incoming HTTP request containing
            GET parameter 'bulan' (str, optional) in "YYYY-MM" format.
        produk_id (int): Product ID.
    
    Returns:
        HttpResponse: Rendered HTML page 'stok/log_bulanan.html' with
        product name, logs, and navigation months.
    """
    # Ambil filter bulan (format YYYY-MM)
    bulan_filter = request.GET.get("bulan")
    if bulan_filter and "-" in bulan_filter:
        tahun, bulan = map(int, bulan_filter.split("-"))
    else:
        today = date.today()
        tahun, bulan = today.year, today.month
        bulan_filter = f"{tahun}-{bulan:02d}"

    logs = stok_services.cek_log_bulanan(
        produk_id, bulan_filter).order_by("-tanggal", "-id_log")

    try:
        produk = Produk.objects.get(id_produk=produk_id)
        nama_produk = produk.nama_produk
    except Produk.DoesNotExist:
        nama_produk = _("(Produk tidak ditemukan)")

    # Range bulan aktif
    start_date = date(tahun, bulan, 1)
    last_day = calendar.monthrange(tahun, bulan)[1]
    end_date = date(tahun, bulan, last_day)

    # Navigasi bulan sebelumnya & berikutnya
    prev_month = (start_date - timedelta(days=1)).replace(day=1)
    next_month = (end_date + timedelta(days=1)).replace(day=1)
    prev_bulan = prev_month.strftime("%Y-%m")
    next_bulan = next_month.strftime("%Y-%m")

    # ambil logs
    return render(request, "stok/log_bulanan.html", {
        "prev_bulan": prev_bulan,
        "next_bulan": next_bulan,
        "nama_produk": nama_produk,
        "logs": logs,
        "produk_id": produk_id,
        "bulan": bulan_filter,

    })

@login_required
def rekap_stok_view(request):
    """
    Render the stock recap view.

    This view summarizes stock movements for all products between
    a start and end date. It calculates totals for initial stock,
    incoming, outgoing, damaged, office use, returns, void, and final
    stock. Results are displayed in 'stok/rekap_stok.html'.

    Args:
        request (HttpRequest): The incoming HTTP request containing
            GET parameters 'tanggal_awal' and 'tanggal_akhir' (str, optional)
            in "YYYY-MM-DD" format.
    
    Returns:
        HttpResponse: Rendered HTML page with stock recap data and totals.
    """
    tanggal_awal_str = request.GET.get(
        "tanggal_awal") or datetime.now().strftime("%Y-%m-%d")
    tanggal_akhir_str = request.GET.get(
        "tanggal_akhir") or datetime.now().strftime("%Y-%m-%d")
    try:
        tanggal_obj_awal = datetime.strptime(
            tanggal_awal_str.strip(), "%Y-%m-%d").date()
        tanggal_obj_akhir = datetime.strptime(
            tanggal_akhir_str.strip(), "%Y-%m-%d").date()
    except ValueError:
        tanggal_obj_awal = tanggal_obj_akhir = datetime.now().date()
    
    # Ambil semua produk
    produk_list = Produk.objects.all().order_by("nama_produk")
    hasil = [hitung_rekap_stok(produk, tanggal_obj_awal, 
                               tanggal_obj_akhir) for produk in produk_list]

    # Ringkasan total
    jumlah_produk = len(hasil)
    total_awal = sum(item["stok_awal"] for item in hasil)
    total_masuk = sum(item["masuk"] for item in hasil)
    total_keluar = sum(item["keluar"] for item in hasil)
    total_akhir = sum(item["stok_akhir"] for item in hasil)
    total_rusak = sum(item["rusak"] for item in hasil)
    total_kantor = sum(item["kantor"] for item in hasil)
    total_return = sum(item["return_supplier"] for item in hasil)
    total_void = sum(item["void_total"] for item in hasil)

    tanggal_label = f"{tanggal_obj_awal.strftime('%d %B %Y')} - {
        tanggal_obj_akhir.strftime('%d %B %Y')}"

    return render(request, "stok/rekap_stok.html", {
        "tanggal_awal": tanggal_awal_str,
        "tanggal_akhir": tanggal_akhir_str,
        "tanggal_label": tanggal_label,
        "rekap": hasil,
        "jumlah_produk": jumlah_produk,
        "total_awal": total_awal,
        "total_masuk": total_masuk,
        "total_keluar": total_keluar,
        "total_akhir": total_akhir,
        "total_rusak": total_rusak,
        "total_kantor": total_kantor,
        "total_return": total_return,
        "total_void": total_void,
    })

def hitung_rekap_stok(produk, tanggal_awal, tanggal_akhir, mode="kumulatif"):
    """
    Calculate stock recap for a product within a date range.

    This utility function computes stock movements for a product:
    - Initial stock before the period.
    - Incoming, outgoing, damaged, office use, returns.
    - Void transactions (sales, purchases, returns).
    - Final stock at the end of the period.

    Args:
        produk (Produk): Product object.
        tanggal_awal (date): Start date of the period.
        tanggal_akhir (date): End date of the period.
        mode (str, optional): Calculation mode (default: "kumulatif).

    Returns:
        dict: recap data including product name, stock movements,
        void totals, and final stock.
    """
    logs = LogStok.objects.filter(
        produk=produk,
        tanggal__gte=tanggal_awal,
        tanggal__lte=tanggal_akhir
    ).order_by("tanggal", "id_log")

    # stok awal sebelum periode
    stok_awal_log = LogStok.objects.filter(
        produk=produk,
        tanggal__lt=tanggal_awal
    ).order_by("tanggal", "id_log").last()

    stok_awal = stok_awal_log.stok_akhir if stok_awal_log else 0

    # transaksi dalam periode
    masuk = logs.filter(jenis_perubahan="MASUK") \
                .annotate(delta=F("stok_akhir") - F("stok_awal")) \
                .aggregate(total=Sum("delta"))["total"] or 0

    keluar = logs.filter(jenis_perubahan="KELUAR") \
                 .annotate(delta=F("stok_awal") - F("stok_akhir")) \
                 .aggregate(total=Sum("delta"))["total"] or 0

    rusak = logs.filter(jenis_perubahan="RUSAK") \
                .annotate(delta=F("stok_awal") - F("stok_akhir")) \
                .aggregate(total=Sum("delta"))["total"] or 0
    
    kantor = logs.filter(jenis_perubahan="KANTOR") \
                .annotate(delta=F("stok_awal") - F("stok_akhir")) \
                .aggregate(total=Sum("delta"))["total"] or 0
    
    return_supplier = logs.filter(jenis_perubahan="RETURN") \
                .annotate(delta=F("stok_awal") - F("stok_akhir")) \
                .aggregate(total=Sum("delta"))["total"] or 0

    void_penjualan = logs.filter(jenis_perubahan="VOID_PENJUALAN") \
        .aggregate(total=Sum("jumlah"))["total"] or 0

    void_pembelian = logs.filter(jenis_perubahan="VOID_PEMBELIAN") \
        .aggregate(total=Sum("jumlah"))["total"] or 0

    void_return = logs.filter(jenis_perubahan="VOID_RETURN") \
        .aggregate(total=Sum("jumlah"))["total"] or 0

    void_total = void_penjualan + void_pembelian + void_return

    # stok akhir ambil dari log terakhir dalam rentang
    if logs.exclude():
        stok_akhir = logs.last().stok_akhir
    else:
        stok_akhir = stok_awal

    return {
        "nama": produk.nama_produk,
        "stok_awal": stok_awal,
        "masuk": masuk,
        "keluar": keluar,
        "rusak": rusak,
        "kantor": kantor,
        "return_supplier": return_supplier,
        "void_total": void_total,
        "stok_akhir": stok_akhir,
    }

def export_rekap_excel(request):
    """
    Export stock recap to Excel.

    This view generates an Excel workbook summarizing stock changes
    for all products within a given date range. It calculates totals
    for intial sotck, incoming, outgoing, damaged, office use, returns,
    void_transaction, and final stock. Results are written into 
    a formatted excel file.

    Args:
        request (HttpRequest): The incoming HTTP request containing
         GET parameters 'tanggal_awal' and 'tanggal_akhir' (str, optional)
         in "YYYY-MM-DD" format.
    
    Returns:
        HttpResponse: Excel file response with stock recap data.
    """
    tanggal_awal = request.GET.get("tanggal_awal")
    tanggal_akhir = request.GET.get("tanggal_akhir")

    try:
        tanggal_obj_awal = datetime.strptime(
            tanggal_awal.strip(), "%Y-%m-%d").date()
        tanggal_obj_akhir = datetime.strptime(
            tanggal_akhir.strip(), "%Y-%m-%d").date()
    except:
        tanggal_obj_awal = tanggal_obj_akhir = datetime.now().date()

    produk_list = Produk.objects.all().order_by("nama_produk")
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Rekap Stok"
    
    judul = f"Rekap Perubahan Stok - Periode {
        tanggal_obj_awal.strftime('%d %B %Y')} - {
            tanggal_obj_akhir.strftime('%d %B %Y')}"
    ws.append([judul])
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=9)
    ws["A1"].font = Font(bold=True, size=12)

    # hitung ringkasan total
    hasil = []
    for produk in produk_list:
        logs = LogStok.objects.filter(produk=produk, tanggal__range=[
            tanggal_obj_awal, tanggal_obj_akhir]).order_by("tanggal", "id_log")

        first_log = logs.first()
        stok_awal = first_log.stok_awal if first_log else 0

        last_log = logs.last()
        stok_akhir = last_log.stok_akhir if last_log else stok_awal

        keluar = logs.filter(jenis_perubahan__iexact="KELUAR").aggregate(
            total=Sum(F("stok_awal") - F("stok_akhir"))
            )["total"] or 0

        masuk = logs.filter(jenis_perubahan__iexact="MASUK").aggregate(
            total=Sum(F("stok_akhir") - F("stok_awal"))
        )["total"] or 0

        rusak = logs.filter(jenis_perubahan__iexact="RUSAK").aggregate(
            total=Sum(F("stok_awal") - F("stok_akhir"))
        )["total"] or 0

        kantor = logs.filter(jenis_perubahan__iexact="KANTOR").aggregate(
            total=Sum(F("stok_awal") - F("stok_akhir"))
        )["total"] or 0

        return_supplier = logs.filter(jenis_perubahan__iexact="RETURN").aggregate(
            total=Sum("jumlah"))["total"] or 0

        void_penjualan = logs.filter(jenis_perubahan="VOID_PENJUALAN").aggregate(
            total=Sum("jumlah"))["total"] or 0

        void_pembelian = logs.filter(jenis_perubahan="VOID_PEMBELIAN").aggregate(
            total=Sum("jumlah"))["total"] or 0

        void_return = logs.filter(jenis_perubahan="VOID_RETURN").aggregate(
            total=Sum("jumlah"))["total"] or 0

        void_total = void_penjualan + void_pembelian + void_return

        hasil.append({
            "nama": produk.nama_produk, 
            "stok_awal": stok_awal, 
            "masuk": masuk, 
            "keluar": keluar,
            "rusak": rusak,
            "kantor": kantor,
            "return_supplier": return_supplier,
            "void_total": void_total,
            "stok_akhir": stok_akhir
        })

    # ringkasan total
    jumlah_produk = len(hasil)
    total_awal = sum(item["stok_awal"] for item in hasil)
    total_masuk = sum(item["masuk"] for item in hasil)
    total_keluar = sum(item["keluar"] for item in hasil)
    total_rusak = sum(item["rusak"] for item in hasil)
    total_kantor = sum(item["kantor"] for item in hasil)
    total_return = sum(item["return_supplier"] for item in hasil)
    total_void = sum(item["void_total"] for item in hasil)
    total_akhir = sum(item["stok_akhir"] for item in hasil)

    # tulis ringkasan di atas tabel
    ws.append([])
    ws.append([
        f"Total Product: {jumlah_produk}",
        f"Stok Awal: {total_awal}",
        f"Masuk: {total_masuk}",
        f"Keluar: {total_keluar}",
        f"Rusak: {total_rusak}",
        f"Kantor: {total_kantor}",
        f"Return: {total_return}",
        f"Void: {total_void}",
        f"Stok Akhir: {total_akhir}"
    ])
    for cell in ws[3]:
        cell.font = Font(bold=True)

    ws.append([])

    # tulis header tabel
    ws.append(["Nama Produk", "Stok Awal", "Masuk", "Keluar","Rusak", 
               "Kantor", "Return", "Void", "Stok Akhir"])
    for cell in ws[5]:
        cell.font = Font(bold=True)

    # isi tabel detail
    for item in hasil:
        ws.append([
            item["nama"], 
            item["stok_awal"], 
            item["masuk"], 
            item["keluar"], 
            item["rusak"],
            item["kantor"],
            item["return_supplier"],
            item["void_total"],
            item["stok_akhir"]])

    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    filename = f"Rekap Perubahan Stok - Periode {
        tanggal_obj_awal.strftime('%d %B %Y')} - {
            tanggal_obj_akhir.strftime('%d %B %Y')}.xlsx"
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    wb.save(response)
    return response

@login_required
def proses_stok_lain_list(request):
    """
    Render the list of other stock processes.

    This view retrieves stock logs for a given month, excluding
    standard purchase transactions. It includes changes such as
    returns, damaged items, office use, and manual stock entries.
    It also calculates totals for each type.

    Args:
        request (HttpRequest): The incoming HTTP request containing
            GET parameter 'bulan' (str, optional) in "YYYY-MM" format.
    
    Returns:
        HttpResponse: Rendered HTML page 'stok/proses_stok_lain_list.html'
        with stock process logs and summary totals.
    """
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

    # ambil semua log stok, urutkan terbaru
    log_list = LogStok.objects.select_related("produk") \
        .filter(
            tanggal__year=year, 
            tanggal__month=month
        ).filter(
            Q(jenis_perubahan="RETURN") |
            Q(jenis_perubahan="RUSAK") |
            Q(jenis_perubahan="KANTOR") |
            (Q(jenis_perubahan="MASUK") & ~Q(keterangan__iexact="Pembelian"))
        ).order_by("-tanggal", "-id_log")

    # Ringkasan
    total_produk = log_list.values("produk").distinct().count()
    total_masuk = log_list.filter(
        jenis_perubahan="MASUK").aggregate(Sum("jumlah"))["jumlah__sum"] or 0
    total_kantor = log_list.filter(
        jenis_perubahan="KANTOR").aggregate(Sum("jumlah"))["jumlah__sum"] or 0
    total_rusak= log_list.filter(
        jenis_perubahan="RUSAK").aggregate(Sum("jumlah"))["jumlah__sum"] or 0
    total_return = log_list.filter(
        jenis_perubahan="RETURN").aggregate(Sum("jumlah"))["jumlah__sum"] or 0

    return render(request, "stok/proses_stok_lain_list.html", {
        "log_list": log_list,
        "bulan": bulan_str, # untuk set value di input type="month"
        "tab": tab,
        "subtab": subtab,
        "prev_bulan": prev_date.strftime("%Y-%m"),
        "next_bulan": next_date.strftime("%Y-%m"),
        "total_produk": total_produk,
        "total_masuk": total_masuk,
        "total_kantor": total_kantor,
        "total_rusak": total_rusak,
        "total_return": total_return,
    })

@login_required
def proses_stok_lain_form(request):
    """
    Handle other stock adjustment forms (Inbound, 
    Damaged, Office Use, Returns).

    - GET: Renders the manual stock adjustment form page.
    - POST: Validates the product, calculates the new stock balance 
    based on 
      the adjustment type, updates the database, and triggers 
      the stock logging service.

    Args:
        request (HttpRequest): The standard Django HTTP request object.

    Returns:
        HttpResponse: Renders 'stok/proses_stok_lain_form.html' on GET, 
        or redirects to 'proses_stok_list' / 'proses_stok_lain' on POST.
    """
    if request.method == "POST":
        produk_id = request.POST.get("produk_id")
        jumlah = int(request.POST.get("jumlah", 0))
        jenis = request.POST.get("jenis")
        keterangan = request.POST.get("keterangan", "")

        # cari produk berdasarkan nama
        produk = Produk.objects.filter(pk=produk_id).first()
        if not produk:
            messages.error(request, "Produk tidak ditemukan")
            return redirect("proses_stok_lain")
        
        stok_awal = produk.stok or 0
        
        if jenis == "MASUK":
            stok_akhir = stok_awal + jumlah
        else: # RUSAK, KANTOR, RETURN
            stok_akhir = stok_awal - jumlah

        # update stok produk
        produk.stok = stok_akhir
        produk.save()

        # catat log stok pakai fungsi
        stok_services.catat_log_stok(
            produk_id=produk.id_produk,
            stok_awal=stok_awal,
            stok_akhir=stok_akhir,
            jenis_perubahan=jenis,
            jumlah=jumlah,
            keterangan=keterangan
        )
        # bisa simpan keterangan/jumlah, bisa extend ke fungsi catat_log_stok
        # atau langsung update log terakhir
        messages.success(request, _("Catatan stok berhasil ditambahkan."))
        return redirect("proses_stok_list")
    
    return render(request, "stok/proses_stok_lain_form.html")

def cari_produk_api(request):
    """
    Search products API.

    This API endpoint returns JSON list of products matching a
    search term. It limits results to 10 products and includes
    produck ID and name.

    Args:
        request (HttpRequest): The incoming HTTP request containing
            GET parameter 'term' (str, optional).
    
    Returns:
        JsonResponse: List of matching products with ID and label.
    """
    term = request.GET.get("term", "")
    produk_list = Produk.objects.filter(nama_produk__icontains=term)[:10]
    results = [{"id": p.id_produk, 
                "label": p.nama_produk, 
                "values": p.nama_produk} 
                for p in produk_list]
    return JsonResponse(results, safe=False)

@login_required
def void_list_view(request):
    """
    Render the void transactions list view.

    This view retrieves void transactions for a given month,
    including sales, purchases, and returns. It calculates counts
    for each type and prepares navigation for previous and next months.

    Args:
        request (HttpRequest): The incoming HTTP request containing
            GET parameter 'bulan' (str, optional) in "YYYY-MM" format.
    
    Returns:
        HttpResponse: Rendered HTML page 'stok/void_list.html' with
        void transactions and summary counts.
    """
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

    penjualan_void = (TransaksiPenjualan.objects
        .filter(status="VOID", tanggal__year=year, tanggal__month=month)
        .values("id_transaksi", "tanggal", "status")
    )

    pembelian_void = TransaksiPembelian.objects.filter(
        status="VOID", tanggal__year=year, tanggal__month=month
        ).annotate(
            alasan=Subquery(
                LogStok.objects.filter(
                    produk__kode_produk=OuterRef(
                        "detailpembelian__kode_produk"),
                    jenis_perubahan="VOID_PEMBELIAN",
                    keterangan__isnull=False
                ).values("keterangan")[:1]
            )
        )
    return_void = LogStok.objects.filter(status="VOID", 
                                         jenis_perubahan="RETURN", 
                                         tanggal__year=year,
                                         tanggal__month=month)

    # Hitung jumlah void
    count_penjualan = penjualan_void.count()
    count_pembelian = pembelian_void.count()
    count_return = return_void.count()

    context = {
        "tab": tab,
        "bulan": bulan_str,
        "subtab": subtab,
        "prev_bulan": prev_date.strftime("%Y-%m"),
        "next_bulan": next_date.strftime("%Y-%m"),
        "penjualan_void": penjualan_void,
        "pembelian_void": pembelian_void,
        "return_void": return_void,
        "count_penjualan": count_penjualan,
        "count_pembelian": count_pembelian,
        "count_return": count_return,
    }
    return render(request, "stok/void_list.html", context)

@login_required
def void_form_view(request):
    """
    Render the void transaction form view.

    This view handles voiding of transactions (sales, purchases, returns).
    It updates the transaction status to "VOID" and calls stok_services
    to rollback stock changes with an optional reason. On success,
    redirects to the void list.

    Args:
        request (HttpRequest): The incoming HTTP request containing
            POST parameters 'jenis', 'transaksi_id', and 'alasan'.
    
    Returns:
        HttpResponse: Rendered HTML page 'stok/void_form.html' or redirect
        to 'void_list' after voiding.
    """
    if request.method == "POST":
        jenis = request.POST.get("jenis")
        transaksi_id = request.POST.get("transaksi_id")
        alasan = request.POST.get("alasan", "")

        if jenis == "penjualan":
            trx = TransaksiPenjualan.objects.get(id_transaksi=transaksi_id)
            trx.status = "VOID"
            trx.save()
            stok_services.rollback_stok_penjualan(trx, alasan)

        elif jenis == "pembelian":
            trx = TransaksiPembelian.objects.get(id_pembelian=transaksi_id)
            trx.status = "VOID"
            trx.save()
            stok_services.rollback_stok_pembelian(trx, alasan)

        elif jenis == "return":
            log = LogStok.objects.get(id_log=transaksi_id)
            log.status = "VOID"
            log.save()
            stok_services.rollback_stok_return(log, alasan)

        messages.success(
            request, f"{jenis.title()} #{transaksi_id} berhasil di‑Void.")
        return redirect("void_list")

    return render(request, "stok/void_form.html")

@login_required
def preview_transaksi_view(request):
    """
    Render the preview view for a transaction before voiding.

    This view retrieves transaction details based on type (sales,
    purchases, or returns) and displays them in 'stok/preview_void.html'.
    It helps users confirm the transaction before voiding.

    Args:
        request (HttpRequest): The incoming HTTP request containing
            GET parameters 'jenis' and 'transaksi_id'.
    
    Returns:
        HttpResponse: Rendered HTML page with transaction or log details.
    """
    jenis = request.GET.get("jenis")
    transaksi_id = int(request.GET.get("transaksi_id"))

    context = {}
    if jenis == "penjualan":
        trx = TransaksiPenjualan.objects.get(id_transaksi=transaksi_id)
        context["transaksi"] = trx
        context["detail"] = trx.detailpenjualan_set.all()

    elif jenis == "pembelian":
        trx = TransaksiPembelian.objects.get(id_pembelian=transaksi_id)
        context["transaksi"] = trx
        context["detail"] = trx.detailpembelian_set.all()

    elif jenis == "return":
        log = LogStok.objects.get(id_log=transaksi_id)
        context["log"] = log

    return render(request, "stok/preview_void.html", context)

@login_required
def riwayat_stok_list(request):
    """
    Render the stock history list view.

    This view retrieves stock logs for a given month, ordered by date
    and log ID. It supports filtering by change type (e.g., VOID,
    MASUK, KELUAR). It also calculates cummary totals for products 
    and changes.
    
    Args:
        request (HttpRequest): The incoming HTTP request containing
            GET parameters:
                - 'filter' (str, optional): Filter type (VOID or 
                specific change).
                - 'bulan' (str, optional): Month in "YYYY-MM" format.
    
    Returns:
        HttpResponse: Rendered HTML page 'stok/riwayat_stok.html' with
        stock history logs, filters, and summary totals.
    """
    filter_type = request.GET.get("filter")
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

    # ambil semua log stok, urutkan terbaru
    log_list_riwayat = LogStok.objects.select_related("produk") \
        .filter(
            tanggal__year=year, 
            tanggal__month=month
        ).order_by("-tanggal", "-id_log")

    logs = log_list_riwayat

    if filter_type:
        if filter_type == "VOID":
            logs = log_list_riwayat.filter(jenis_perubahan__in=[
                "VOID_PENJUALAN", "VOID_PEMBELIAN", "VOID_RETURN"])
        else:
            logs = log_list_riwayat.filter(jenis_perubahan=filter_type)

    #Fallback jumlah kalau kosong
    for log in logs:
        if not log.jumlah or log.jumlah == 0:
            log.jumla = abs((log.stok_akhir or 0) - (log.stok_awal or 0))

    # Ringkasan
    total_produk = log_list_riwayat.values("produk").distinct().count()
    jumlah_perubahan = log_list_riwayat.values("id_log").distinct().count()

    return render(request, "stok/riwayat_stok.html", {
        "logs": logs,
        "filter": filter_type,
        "log_list_riwayat": log_list_riwayat,
        "bulan": bulan_str, # untuk set value di input type="month"
        "tab": tab,
        "subtab": subtab,
        "prev_bulan": prev_date.strftime("%Y-%m"),
        "next_bulan": next_date.strftime("%Y-%m"),
        "total_produk": total_produk,
        "jumlah_perubahan": jumlah_perubahan,
    })