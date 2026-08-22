# Standard library
import calendar
from datetime import datetime, date, timedelta, time
from decimal import Decimal
import json

# Third-party
import openpyxl  # type: ignore
import pandas as pd

# Django
from django.contrib.auth.decorators import login_required
from django.db.models import Sum, F, Count, Q
from django.db.models.functions import TruncDate, TruncDay
from django.http import JsonResponse, HttpResponse, HttpResponseBadRequest
from django.shortcuts import render, get_object_or_404
from django.utils import timezone
from django.utils.timezone import now
from django.utils.safestring import mark_safe
from django.core.serializers.json import DjangoJSONEncoder

# Local application
from pos_pintar.services import laporan_services
from pos_pintar.helpers.graphic_helper import laporan_graphic_helper
from pos_pintar.helpers.excel_helper import laporan_excel_helper
from pos_pintar.models import (
    TransaksiPenjualan, DetailPenjualan, Member, Produk,
    DetailPembelian, Supplier, TransaksiPembelian
)
from pos_pintar.models.master import (Kelurahan, Supplier, 
                                      Member, ExpenseAccount, ExpenseCategory)
from pos_pintar.models.transaksi import TransaksiLuarPenjualan

"""
laporan_views.py
----------------
Entry points for the reporting module in POS Pintar.

Responsibilities:
- Handle HTTP requests and render HTML templates for reports.
- Provide endpoints for exporting datasets to Excel.
- Provide endpoints for graphic.
- Parse request parameters (dates, filters) and delegate to services and
    helpers.

Notes:
- This module does not contain business logic.
- All heavy data processing is delegated to laporan_services.
- All export data processing is delegated to laporan_excel_helper.
- All graphic data processing is delegated to laporan_graphic_helper.
"""

@login_required
def laporan_base_view(request):
    # bisa langsung render laporan_base.html kosong,
    # nanti konten section diisi sesuai navigasi sidebar
    return render(request, "laporan/laporan_base.html")

# -------------------------------
# Ringkasan
# -------------------------------
@login_required
def laporan_ringkasan_view(request):
    year_str = request.GET.get("year")
    today = timezone.now().date()
    year = int(year_str) if year_str else today.year

    # default: awal tahun sampai akhir tahun
    start_date = date(year, 1, 1)
    end_date = date(year, 12, 31)
    member_tipe = laporan_services.get_member_belanja_per_tipe(year)
    member_ranting = laporan_services.get_member_belanja_per_ranting(year)
    data = laporan_services.get_ringkasan_tahunan(year)

    charts = laporan_graphic_helper.build_ringkasan_charts(data, year)

    charts_member = laporan_graphic_helper.build_helper_member_charts_ringkasan(member_tipe, member_ranting, year)

    # tambahan grouping
    supplier = laporan_services.get_supplier_ringkasan(year)

    charts_supplier = laporan_graphic_helper.build_helper_supplier_ringkasan_chart(supplier)

    kategori_produk = laporan_services.get_produk_kategori_ringkasan(year)

    charts_kategori_produk = laporan_graphic_helper.build_helper_produk_kategori_chart(kategori_produk)

    pengeluaran_akun = laporan_services.get_pengeluaran_per_akun_tahunan(year)

    charts_pengeluaran_akun = laporan_graphic_helper.build_helper_pengeluaran_akun_chart(pengeluaran_akun)

    context = {
        "data": data,
        "year": year,
        "pengeluaran_akun": pengeluaran_akun,
        "chart_normal": json.dumps(charts["chart_normal"], cls=DjangoJSONEncoder),
        "chart_void": json.dumps(charts["chart_void"], cls=DjangoJSONEncoder),
        "chart_member_tipe": json.dumps(charts_member["chart_tipe"], cls=DjangoJSONEncoder),
        "chart_member_ranting": json.dumps(charts_member["chart_ranting"], cls=DjangoJSONEncoder),
        "chart_supplier": json.dumps(charts_supplier, cls=DjangoJSONEncoder),
        "chart_kategori_produk": json.dumps(charts_kategori_produk, cls=DjangoJSONEncoder),
        "chart_pengeluaran_akun": json.dumps(charts_pengeluaran_akun, cls=DjangoJSONEncoder),
    }
    return render(request, "laporan/ringkasan.html", context)

# -------------------------------
# Penjualan
# -------------------------------
@login_required
def laporan_penjualan_view(request):
    bulan = request.GET.get("bulan")
    start_date_str = request.GET.get("start_date")
    end_date_str = request.GET.get("end_date")

    today = timezone.now().date()

    today_label = timezone.now().day # Untuk label hari ini

    if start_date_str and end_date_str:
        try:
            start_date = datetime.strptime(start_date_str, "%Y-%m-%d").date()
            end_date = datetime.strptime(end_date_str, "%Y-%m-%d").date()
        except ValueError:
            start_date = today.replace(day=1)
            end_date = today
    else:
        start_date = today.replace(day=1)
        end_date = today
    periode_text = f"Periode {start_date.strftime('%d %b %Y')} - {end_date.strftime('%d %b %Y')}"

    qs = TransaksiPenjualan.objects.filter(tanggal__range=(
        start_date, end_date), status="SELESAI")

    # Ringkasan periode
    ringkasan_periode = laporan_services.get_penjualan_ringkasan_range(
        start_date, end_date)

    # Kalender bulanan
    year, month = start_date.year, start_date.month
    month_name = calendar.month_name[month]
    cal = calendar.monthcalendar(year, month)
    daily_data = {}
    for week in cal:
        for day in week:
            if day != 0:
                d = date(year, month, day)
                ringkasan_harian = laporan_services.get_penjualan_ringkasan_range(d, d)
                detail = laporan_services.get_penjualan_detail_per_member(d, d)
                daily_data[day] = {
                    "ringkasan": ringkasan_harian,
                    "detail": detail
                }

    # Penjualan harian
    daily_sales = qs.annotate(
        hari=TruncDate("tanggal")
    ).values("hari").annotate(
        total=Sum("total_harga"),
        jumlah=Count("id_transaksi")
    ).order_by("hari")

    charts = laporan_graphic_helper.build_penjualan_charts(
        qs, daily_sales, periode_text)

    context = {
        "today_label": today_label,
        "ringkasan": ringkasan_periode,
        "bulan": bulan,
        "start_date": start_date,
        "end_date": end_date,
        "periode_text": periode_text,
        "calendar": cal,
        "daily_data": daily_data,
        "year": year,
        "month": month,
        "month_name": month_name,
        "charts_penjualan": json.dumps(charts, cls=DjangoJSONEncoder)
    }
    return render(request, "laporan/penjualan.html", context)


# -------------------------------
# Pembelian
# -------------------------------
@login_required
def laporan_pembelian_view(request):
    # Ambil parameter (bisa None)
    start_date_str = request.GET.get("start_date")
    end_date_str = request.GET.get("end_date")

    # Default: bulan ini (awal bulan sampai hari ini) jika kosong
    today = date.today()
    today_label = timezone.now().day # Untuk label hari ini 
    default_start = today.replace(day=1)
    default_end = today

    # Parse string ke date, atau pakai default
    def parse_date(s, default):
        try:
            return datetime.strptime(s, "%Y-%m-%d").date() if s else default
        except ValueError:
            return default

    start_date_obj = parse_date(start_date_str, default_start)
    end_date_obj = parse_date(end_date_str, default_end)

    # String untuk service layer
    start_date = start_date_obj.strftime("%Y-%m-%d")
    end_date = end_date_obj.strftime("%Y-%m-%d")

    if not start_date or not end_date:
        today = date.today()
        start_date = today.replace(day=1).strftime("%Y-%m-%d")
        end_date = today.strftime("%Y-%m-%d")

    data_real = laporan_services.get_pembelian_ringkasan(start_date, end_date)
    data_void = laporan_services.get_pembelian_ringkasan_void(
        start_date, end_date)
    harian = laporan_services.get_pembelian_harian(start_date, end_date)
    mingguan = laporan_services.get_pembelian_mingguan(start_date, end_date)

    # Kalender bulanan
    year, month = start_date_obj.year, start_date_obj.month
    cal = calendar.monthcalendar(year, month)
    month_name = calendar.month_name[month]

    daily_data = {}
    for week in cal:
        for day in week:
            if day != 0:
                d = date(year, month, day)
                # ambil total pembelian untuk 1 hari
                ringkasan_harian = laporan_services.get_pembelian_ringkasan_detail(
                    d.strftime("%Y-%m-%d"),
                    d.strftime("%Y-%m-%d")
                )
                # karena fungsi return list per supplier, kita jumlahkan totalnya
                total_harian = sum(item["total"] or 0 for item in ringkasan_harian)
                daily_data[day] = {
                    "total": total_harian,
                    "detail": ringkasan_harian}

    periode_text = f"{start_date_obj.strftime('%d %B %Y')} s/d {end_date_obj.strftime('%d %B %Y')}"

    # Data harian
    labels_harian = [d["tanggal"].strftime("%d/%m") for d in harian]
    values_harian = [d["total"] for d in harian]

    # Data mingguan
    labels_mingguan = [f"Minggu {d['minggu']}" for d in mingguan]
    values_mingguan = [d["total"] for d in mingguan]

    charts = laporan_graphic_helper.build_pembelian_charts(
        labels_harian, values_harian, periode_text,
        labels_mingguan, values_mingguan)

    return render(
        request,
        "laporan/pembelian.html",
        {
            "data_real": data_real,
            "data_void": data_void,
            "today_label": today_label,
            "start_date": start_date,
            "end_date": end_date,
            "periode_text": periode_text,
            "calendar": cal,
            "daily_data": daily_data,
            "year": year,
            "month": month,
            "month_name": month_name,
            "charts_pembelian": json.dumps(charts, cls=DjangoJSONEncoder)
        }
    )

# -------------------------------
# Pengeluaran
# -------------------------------
@login_required
def laporan_pengeluaran_view(request):
    start_date = request.GET.get("start_date")
    end_date = request.GET.get("end_date")

    today_label = timezone.now().day # Label untuk hari ini

    data = laporan_services.get_pengeluaran_ringkasan(start_date, end_date)
    harian, start_date_obj, end_date_obj = laporan_services.get_pengeluaran_harian(
        start_date, end_date)
    periode_text = f"{start_date_obj.strftime('%d %B %Y')} s/d {end_date_obj.strftime('%d %B %Y')}"
    per_akun = laporan_services.get_pengeluaran_per_akun(start_date, end_date)
    per_akun_harian, _, _ = laporan_services.get_pengeluaran_harian_per_akun(
        start_date, end_date)
    total_pengeluaran = laporan_services.get_pengeluaran_total(
        start_date, end_date)

    # Kalender bulanan
    year, month = start_date_obj.year, start_date_obj.month
    cal = calendar.monthcalendar(year, month)
    month_name = calendar.month_name[month]

    daily_data = {}
    for week in cal:
        for day in week:
            if day != 0:
                d = date(year, month, day)
                ringkasan_harian = laporan_services.get_pengeluaran_ringkasan(
                    d.strftime("%Y-%m-%d"),
                    d.strftime("%Y-%m-%d")
                )
                total_harian = sum(item["total"] for item in ringkasan_harian)
                daily_data[day] = {
                    "total": total_harian,
                    "detail": ringkasan_harian
                }

    per_akun = laporan_services.get_pengeluaran_per_akun(start_date, end_date)
    per_akun = laporan_graphic_helper.build_helper_pengeluaran_per_akun_charts(per_akun)

    # total per hari
    labels_harian = [d["date"].strftime("%d/%m") for d in harian]
    values_harian = [d["total"] for d in harian]

    charts = laporan_graphic_helper.build_helper_pengeluaran_harian_charts(
        labels_harian, values_harian, periode_text, per_akun_harian)

    return render(
        request,
        "laporan/pengeluaran.html",
        {
            "data": data,
            "today_label": today_label,
            "calendar": cal,
            "daily_data": daily_data,
            "total_pengeluaran": total_pengeluaran,
            "year": year,
            "month": month,
            "month_name": month_name,
            "per_akun": per_akun,
            "charts_pengeluaran": json.dumps(charts, cls=DjangoJSONEncoder),
            "start_date": start_date_obj.strftime("%Y-%m-%d"),
            "end_date": end_date_obj.strftime("%Y-%m-%d"),
            "periode_text": periode_text
        }
    )

def laporan_pengeluaran_export(request):
    start_date = request.GET.get("start_date")
    end_date = request.GET.get("end_date")

    data = laporan_services.get_pengeluaran_ringkasan(start_date, end_date)
    harian, start_date_obj, end_date_obj = laporan_services.get_pengeluaran_harian(
        start_date, end_date)

    # Judul periode
    judul = f"📈 Total Pengeluaran Periode {start_date_obj.strftime('%d %B %Y')} - {end_date_obj.strftime('%d %B %Y')}"

    return laporan_excel_helper.helper_export_pengeluaran_excel(
        judul, data, start_date_obj, end_date_obj)

# -------------------------------
# Gizi
# -------------------------------
@login_required
def laporan_gizi_view(request):
    """
    Deprecated: This function is no longer used.
    """
    ringkasan = laporan_services.get_gizi_ringkasan()
    produk_list = laporan_services.get_gizi_per_produk()
    return render(request, "laporan/gizi.html", {
        "data": ringkasan,
        "produk_list": produk_list
    })
# -------------------------------
# Sampah
# -------------------------------
@login_required
def laporan_sampah_view(request):
    """
    Deprecated: This function is no longer used.
    """
    start_date_str = request.GET.get("start_date")
    end_date_str = request.GET.get("end_date")

    today = timezone.now()

    if start_date_str and end_date_str:
        try:
            start_date = timezone.make_aware(datetime.strptime(
                start_date_str, "%Y-%m-%d"))
            end_date = timezone.make_aware(datetime.strptime(
                end_date_str, "%Y-%m-%d"))
        except ValueError:
            start_date = today.replace(day=1)
            end_date = today
    else:
        start_date = today.replace(day=1)
        end_date = today

    ringkasan_jenis = laporan_services.get_ringkasan_sampah_per_jenis(
        start_date, end_date)
    top_produk = laporan_services.get_top10_produk_sampah(start_date, end_date)
    top_member = laporan_services.get_top10_member_sampah(start_date, end_date)

    charts = laporan_graphic_helper.build_helper_sampah_charts(
        ringkasan_jenis, top_produk, top_member)

    return render(request, "laporan/sampah.html", {
        "charts_sampah": json.dumps(charts, cls=DjangoJSONEncoder),
        "ringkasan_jenis": ringkasan_jenis,
        "start_date": start_date,
        "end_date": end_date,
    })

# Export ke excel untuk laporan member
def export_transaksi_excel(request, start_date, end_date):
    """
    Deprecated: This function is no longer used.
    """
    # Konversi parameter URL ke date
    start_date = datetime.strptime(start_date, "%Y-%m-%d").date()
    end_date = datetime.strptime(end_date, "%Y-%m-%d").date()

    # Query transaksi sesuai periode
    qs = TransaksiPenjualan.objects.filter(tanggal__range=(start_date, end_date))

    # Buat workbook
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Laporan Transaksi"

    # Header kolom
    headers = ["ID Transaksi", "Kode Member", "Tanggal", "Total Harga"]
    ws.append(headers)

    # Isi data
    for t in qs:
        ws.append([
            t.id_transaksi,
            t.kode_member.kode_member if t.kode_member else "",
            t.tanggal,
            float(t.total_harga or 0),
        ])

    # Response sebagai file Excel
    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = 'attachment; filename="laporan_transaksi.xlsx"'
    wb.save(response)
    return response

# Member
@login_required
def laporan_member_view(request):
    bulan_str = request.GET.get("bulan")
    if bulan_str and "-" in bulan_str:
        tahun, bulan = map(int, bulan_str.split("-"))
    else:
        today = date.today()
        tahun, bulan = today.year, today.month

    # Hitung awal & akhir bulan
    start_date = date(tahun, bulan, 1)
    last_day = calendar.monthrange(tahun, bulan)[1]
    end_date = date(tahun, bulan, last_day)

    # Navigasi bulan sebelumnya & berikutnya
    prev_month = (start_date.replace(day=1) - timedelta(days=1)).replace(day=1)
    next_month = (end_date + timedelta(days=1)).replace(day=1)
    prev_bulan = prev_month.strftime("%Y-%m")
    next_bulan = next_month.strftime("%Y-%m")


    # Ringkasan bulanan
    ringkasan = laporan_services.get_ringkasan_member(start_date, end_date)

    # Data line chart harian
    data_tipe = laporan_services.get_linechart_tipe(start_date, end_date)
    data_ranting = laporan_services.get_linechart_ranting(start_date, end_date)
    periode_label = f"{start_date.strftime('%B %Y')}"

    charts = laporan_graphic_helper.build_helper_member_charts(
        data_tipe, periode_label, data_ranting, start_date, end_date)

    return render(request, "laporan/member.html", {
        "ringkasan": ringkasan,
        "charts_member": json.dumps(charts, cls=DjangoJSONEncoder),
        "bulan": f"{tahun}-{bulan:02d}",
        "prev_bulan": prev_bulan,
        "next_bulan": next_bulan,
    })

@login_required
def laporan_member_table(request):
    bulan_str = request.GET.get("bulan")
    tahun_str = request.GET.get("tahun")
    export = request.GET.get("export")

    if bulan_str and "-" in bulan_str:
        # --- Mode Bulanan ---
        tahun, bulan = map(int, bulan_str.split("-"))
        start_date = date(tahun, bulan, 1)
        last_day = calendar.monthrange(tahun, bulan)[1]
        end_date = date(tahun, bulan, last_day)
        data = laporan_services.get_detail_member(start_date, end_date)

    elif tahun_str:
        # --- Mode Tahunan ---
        tahun = int(tahun_str)
        start_date = date(tahun, 1, 1)
        end_date = date(tahun, 12, 31)
        data = laporan_services.get_detail_member_tahunan(tahun)

    else:
        # --- Default: bulan berjalan ---
        today = date.today()
        tahun, bulan = today.year, today.month
        start_date = date(tahun, bulan, 1)
        last_day = calendar.monthrange(tahun, bulan)[1]
        end_date = date(tahun, bulan, last_day)
        data = laporan_services.get_detail_member(start_date, end_date)

    # Ambil data detail member
    data = laporan_services.get_detail_member(start_date, end_date)
    ringkasan_tipe = laporan_services.get_ringkasan_member_tipe(
        start_date, end_date)
    ringkasan_ranting = laporan_services.get_ringkasan_member_ranting(
        start_date, end_date)
    
    # pivot otomatis transaksi luar per tipe
    tipe_choices = dict(TransaksiLuarPenjualan.TIPE_CHOICES)

    # Buat dictionary per member_id

    start_dt = datetime.combine(start_date, time.min)
    
    end_dt = datetime.combine(end_date, time.max)

    qs = (TransaksiLuarPenjualan.objects
          .filter(tanggal__gte=start_dt, tanggal__lte=end_dt)
          .values("member__id_member", "tipe_transaksi")
          .annotate(total_nominal=Sum("nominal")))
    
    transaksi_luar_member = {}
    
    for row in qs:
        member_id = row["member__id_member"]
        tipe = row["tipe_transaksi"]
        total = row["total_nominal"] or 0
        if member_id not in transaksi_luar_member:
            transaksi_luar_member[member_id] = {}
        transaksi_luar_member[member_id][tipe] = total
    
    # gabungkan ke data member
    for m in data:
        m_id = m.get("id_member")

        for tipe_key, tipe_label in tipe_choices.items():
            m[f"total_{tipe_key}"] = transaksi_luar_member.get(m_id, {}).get(tipe_key, 0)
    # Hitung total ringkasan

    total_tipe_belanja = sum(r["total_belanja"] or 0 for r in ringkasan_tipe)
    total_tipe_kontribusi = sum(r["kontribusi"] or 0 for r in ringkasan_tipe)

    total_ranting_belanja = sum(r["total_belanja"] or 0 for r in ringkasan_ranting)
    total_ranting_kontribusi = sum(r["kontribusi"] or 0 for r in ringkasan_ranting)

    # Export ke Excel
    if export == "excel":
        df = pd.DataFrame(data)
        response = HttpResponse(content_type="application/vnd.ms-excel")
        filename = f"laporan_member_{start_date}_{end_date}.xlsx"
        response["Content-Disposition"] = f"attachment; filename={filename}"
        df.to_excel(response, index=False)
        return response

    return render(request, "laporan/member_table.html", {
        "data": data,
        "bulan": bulan_str,
        "ringkasan_tipe": ringkasan_tipe,
        "ringkasan_ranting": ringkasan_ranting,
        "tahun": tahun_str,
        "total_tipe_belanja": total_tipe_belanja,
        "total_tipe_kontribusi": total_tipe_kontribusi,
        "total_ranting_belanja": total_ranting_belanja,
        "total_ranting_kontribusi": total_ranting_kontribusi,
        "tipe_choices": tipe_choices,
    })

def export_member_excel_view(request):
    raw_bulan = request.GET.get("bulan")  # bisa "2025-12" atau "12"
    raw_tahun = request.GET.get("tahun")  # bisa "2025" atau "None" atau None

    if not raw_bulan:
        return HttpResponseBadRequest("Parameter 'bulan' wajib diisi.")

    # Parse bulan/tahun
    tahun = None
    bulan = None

    # Format "YYYY-MM"
    if "-" in raw_bulan:
        try:
            tahun_str, bulan_str = raw_bulan.split("-", 1)
            tahun = int(tahun_str)
            bulan = int(bulan_str)
        except ValueError:
            return HttpResponseBadRequest(
                "Format 'bulan' harus 'YYYY-MM' atau 'MM'.")
    else:
        # Format "MM" + optional tahun
        try:
            bulan = int(raw_bulan)
        except ValueError:
            return HttpResponseBadRequest(
                "Parameter 'bulan' harus angka atau 'YYYY-MM'.")

        # Parse tahun jika ada dan valid
        if raw_tahun and raw_tahun.lower() != "none":
            try:
                tahun = int(raw_tahun)
            except ValueError:
                return HttpResponseBadRequest(
                    "Parameter 'tahun' harus angka.")

    # Fallback ke sekarang kalau tahun masih None
    if tahun is None:
        today = date.today()
        tahun = today.year

    # Validasi rentang
    if not (1 <= bulan <= 12):
        return HttpResponseBadRequest(
            "Parameter 'bulan' harus antara 1 – 12.")

    # Hitung periode
    start_date = date(tahun, bulan, 1)
    if bulan == 12:
        end_date = date(tahun, 12, 31)
    else:
        end_date = date(tahun, bulan + 1, 1) - timedelta(days=1)

    # Label judul
    bulan_str = start_date.strftime("%B")
    tahun_str = str(tahun)

    # Ambil data table inti (fungsi kamu yang sudah ada)
    data = laporan_services.get_detail_member(start_date, end_date)

    return laporan_excel_helper.helper_export_member_excel(
        data, bulan_str, tahun_str, start_date, end_date)

@login_required
def laporan_member_detail(request, id_member):
    member = Member.objects.get(pk=id_member)

    # Ambil filter bulan (format YYYY-MM)
    bulan_filter = request.GET.get("bulan")
    if bulan_filter and "-" in bulan_filter:
        tahun, bulan = map(int, bulan_filter.split("-"))
    else:
        today = date.today()
        tahun, bulan = today.year, today.month
        bulan_filter = f"{tahun}-{bulan:02d}"

    # Range bulan aktif
    start_date = date(tahun, bulan, 1)
    last_day = calendar.monthrange(tahun, bulan)[1]
    end_date = date(tahun, bulan, last_day)

    # Navigasi bulan sebelumnya & berikutnya
    prev_month = (start_date - timedelta(days=1)).replace(day=1)
    next_month = (end_date + timedelta(days=1)).replace(day=1)
    prev_bulan = prev_month.strftime("%Y-%m")
    next_bulan = next_month.strftime("%Y-%m")

    # Filter transaksi hanya bulan aktif
    qs_transaksi = TransaksiPenjualan.objects.filter(
        kode_member=member,
        tanggal__date__gte=start_date,
        tanggal__date__lte=end_date,
        status="SELESAI"
    )

    # Ambil detail transaksi
    transaksi_list = (DetailPenjualan.objects
        .filter(transaksi__in=qs_transaksi)
        .values("transaksi__tanggal", "produk__nama_produk",
                "jumlah", "harga_satuan")
        .annotate(subtotal=F("harga_satuan") * F("jumlah"))
        .order_by("transaksi__tanggal"))
    
    # query untuk transaksi luar penjualan
    qs_transaksi_luar = (TransaksiLuarPenjualan.objects
        .filter(member=member, tanggal__gte=start_date, tanggal__lte=end_date)
        .values("tanggal", "tipe_transaksi", "nominal")
        .order_by("tanggal"))
    
    # ambil detail transaksi luar list
    tipe_choices = dict(TransaksiLuarPenjualan.TIPE_CHOICES)
    transaksi_luar_list = [
        {
            "transaksi__tanggal": row["tanggal"],
            "produk__nama_produk": f"Transaksi Luar = {tipe_choices.get(row['tipe_transaksi'], row['tipe_transaksi'])}",
            "jumlah": 1,
            "harga_satuan": Decimal(row["nominal"] or 0),
            "subtotal": Decimal(row["nominal"] or 0),
        }
        for row in qs_transaksi_luar
    ]
    transaksi_list = list(transaksi_list) + transaksi_luar_list

    # Hitung jumlah transaksi & total belanja
    jumlah_transaksi = qs_transaksi.count() + qs_transaksi_luar.count()
    total_transaksi = sum(
        (Decimal(t["subtotal"]) if t["subtotal"] is not None else Decimal('0'))
        for t in transaksi_list
    )
    total_qty = DetailPenjualan.objects.filter(
        transaksi__kode_member=member,
        transaksi__tanggal__date__gte=start_date,
        transaksi__tanggal__date__lte=end_date
    ).exclude(transaksi__status="VOID"
    ).aggregate(total_qty=Sum("jumlah"))["total_qty"]

    charts = laporan_graphic_helper.build_helper_member_detail_chart(
        qs_transaksi, start_date, end_date, pd, bulan_filter, mark_safe,
        tahun, bulan)

    context = {
        "member": member,
        "prev_bulan": prev_bulan,
        "next_bulan": next_bulan,
        "charts_member_detail": json.dumps({
            "labels": charts["labels"],
            "values": charts["values"],
            "periode_text": charts["periode_text"],
        }, cls=DjangoJSONEncoder),
        "cal": charts["cal"],
        "tanggal_dict": charts["tanggal_dict"],
        "tahun": tahun,
        "bulan": bulan,
        "transaksi_list": transaksi_list,
        "jumlah_transaksi": jumlah_transaksi,
        "total_transaksi": total_transaksi,
        "total_qty": total_qty,
        "bulan_filter": bulan_filter,
    }
    return render(request, "laporan/member_detail.html", context)

# Produk
@login_required
def laporan_produk_view(request):
    bulan_str = request.GET.get("bulan")
    if bulan_str and "-" in bulan_str:
        tahun, bulan = map(int, bulan_str.split("-"))
    else:
        today = date.today()
        tahun, bulan = today.year, today.month

    # Hitung awal & akhir bulan
    start_date = date(tahun, bulan, 1)
    last_day = calendar.monthrange(tahun, bulan)[1]
    end_date = date(tahun, bulan, last_day)

    # Navigasi bulan sebelumnya & berikutnya
    prev_month = (start_date.replace(day=1) - timedelta(days=1)).replace(day=1)
    next_month = (end_date + timedelta(days=1)).replace(day=1)
    prev_bulan = prev_month.strftime("%Y-%m")
    next_bulan = next_month.strftime("%Y-%m")

    # --- Ringkasan bulanan ---
    qs = DetailPenjualan.objects.filter(
        transaksi__tanggal__date__gte=start_date,
        transaksi__tanggal__date__lte=end_date,
        transaksi__status="SELESAI"
    )

    ringkasan = laporan_services.get_ringkasan_produk(start_date, end_date)
    data_jual = laporan_services.get_linechart_jual(start_date, end_date)
    data_qty = laporan_services.get_linechart_qty(start_date, end_date)

    charts = laporan_graphic_helper.build_helper_produk_charts(
        qs, data_qty, data_jual, start_date, end_date)

    return render(request, "laporan/produk.html", {
        "ringkasan": ringkasan,
        "charts_produk": json.dumps(charts, cls=DjangoJSONEncoder),
        "bulan": f"{tahun}-{bulan:02d}",
        "prev_bulan": prev_bulan,
        "next_bulan": next_bulan,
    })

@login_required
def laporan_produk_table(request):
    bulan_str = request.GET.get("bulan")
    tahun_str = request.GET.get("tahun")
    export = request.GET.get("export")

    # --- Mode Bulanan ---
    if bulan_str and "-" in bulan_str:
        tahun, bulan = map(int, bulan_str.split("-"))
        start_date = date(tahun, bulan, 1)
        last_day = calendar.monthrange(tahun, bulan)[1]
        end_date = date(tahun, bulan, last_day)
        # Navigasi bulan sebelumnya & berikutnya
        prev_month = (start_date.replace(day=1) - timedelta(days=1)).replace(day=1)
        next_month = (end_date + timedelta(days=1)).replace(day=1)
        prev_bulan = prev_month.strftime("%Y-%m")
        next_bulan = next_month.strftime("%Y-%m")

        data = laporan_services.get_detail_produk(start_date, end_date)

    # --- Mode Tahunan ---
    elif tahun_str:
        tahun = int(tahun_str)
        start_date = date(tahun, 1, 1)
        end_date = date(tahun, 12, 31)
        # Navigasi bulan sebelumnya & berikutnya
        prev_month = (start_date.replace(day=1) - timedelta(days=1)).replace(day=1)
        next_month = (end_date + timedelta(days=1)).replace(day=1)
        prev_bulan = prev_month.strftime("%Y-%m")
        next_bulan = next_month.strftime("%Y-%m")

        data = laporan_services.get_detail_produk_tahunan(tahun)

    # --- Default: bulan berjalan ---
    else:
        today = date.today()
        tahun, bulan = today.year, today.month
        start_date = date(tahun, bulan, 1)
        last_day = calendar.monthrange(tahun, bulan)[1]
        end_date = date(tahun, bulan, last_day)

        # Navigasi bulan sebelumnya & berikutnya
        prev_month = (start_date.replace(day=1) - timedelta(days=1)).replace(day=1)
        next_month = (end_date + timedelta(days=1)).replace(day=1)
        prev_bulan = prev_month.strftime("%Y-%m")
        next_bulan = next_month.strftime("%Y-%m")

        data = laporan_services.get_detail_produk(start_date, end_date)

    # --- Ringkasan per Kategori Produk ---
    ringkasan_kategori = laporan_services.get_ringkasan_produk_kategori(
        start_date, end_date)

    print(ringkasan_kategori)

    total_qty = sum(r["total_qty"] or 0 for r in ringkasan_kategori)
    total_beli = sum(r["total_beli"] or 0 for r in ringkasan_kategori)
    total_jual = sum(r["total_jual"] or 0 for r in ringkasan_kategori)
    total_laba = sum(r["total_laba"] or 0 for r in ringkasan_kategori)

    # --- Export ke Excel ---
    if export == "excel":
        df = pd.DataFrame(data)
        response = HttpResponse(content_type="application/vnd.ms-excel")
        filename = f"laporan_produk_{start_date}_{end_date}.xlsx"
        response["Content-Disposition"] = f"attachment; filename={filename}"
        df.to_excel(response, index=False)
        return response

    return render(request, "laporan/produk_table.html", {
        "data": data,
        "bulan": bulan_str,
        "tahun": tahun_str,
        "ringkasan_kategori": ringkasan_kategori,
        "total_qty": total_qty,
        "total_beli": total_beli,
        "total_jual": total_jual,
        "total_laba": total_laba,
        "prev_bulan": prev_bulan,
        "next_bulan": next_bulan,
    })

@login_required
def laporan_produk_detail(request, id_produk):
    produk = get_object_or_404(Produk, pk=id_produk)

    # Ambil filter bulan (format YYYY-MM)
    bulan_filter = request.GET.get("bulan")
    if bulan_filter and "-" in bulan_filter:
        tahun, bulan = map(int, bulan_filter.split("-"))
    else:
        today = date.today()
        tahun, bulan = today.year, today.month
        bulan_filter = f"{tahun}-{bulan:02d}"

    # Range bulan aktif
    start_date = date(tahun, bulan, 1)
    last_day = calendar.monthrange(tahun, bulan)[1]
    end_date = date(tahun, bulan, last_day)

    # Navigasi bulan sebelumnya & berikutnya
    prev_month = (start_date - timedelta(days=1)).replace(day=1)
    next_month = (end_date + timedelta(days=1)).replace(day=1)
    prev_bulan = prev_month.strftime("%Y-%m")
    next_bulan = next_month.strftime("%Y-%m")

    # Filter transaksi hanya bulan aktif dan selain void
    qs_transaksi = DetailPenjualan.objects.filter(
        produk=produk,
        transaksi__tanggal__date__gte=start_date,
        transaksi__tanggal__date__lte=end_date,
        transaksi__status="SELESAI"
    )

    # Ambil detail transaksi produk
    transaksi_list = (qs_transaksi
        .values("transaksi__tanggal", "jumlah", "harga_satuan")
        .annotate(total_jumlah=Sum("jumlah"), 
                  total_subtotal=Sum(F("harga_satuan") * F("jumlah")))
        .order_by("transaksi__tanggal"))

    # Hitung jumlah transaksi & total penjualan produk
    jumlah_transaksi = qs_transaksi.count()
    total_transaksi = transaksi_list.aggregate(total=Sum("subtotal"))["total"] or 0
    total_qty = transaksi_list.aggregate(total=Sum("jumlah"))["total"] or 0

    charts = laporan_graphic_helper.build_helper_produk_detail_charts(
        qs_transaksi, start_date, end_date, pd, bulan_filter, mark_safe,
        tahun, bulan)

    context = {
        "produk": produk,
        "prev_bulan": prev_bulan,
        "next_bulan": next_bulan,
        "charts_produk_detail": json.dumps({
            "labels": charts["labels"],
            "values": charts["values"],
            "periode_text": charts["periode_text"],
        }, cls=DjangoJSONEncoder),
        "cal": charts["cal"],
        "tanggal_dict": charts["tanggal_dict"],
        "tahun": tahun,
        "bulan": bulan,
        "transaksi_list": transaksi_list,
        "jumlah_transaksi": jumlah_transaksi,
        "total_transaksi": total_transaksi,
        "total_qty": total_qty,
        "bulan_filter": bulan_filter,
    }
    return render(request, "laporan/produk_detail.html", context)

# Laporan Supplier
@login_required
def laporan_supplier_view(request):
    bulan_str = request.GET.get("bulan")
    if bulan_str and "-" in bulan_str:
        tahun, bulan = map(int, bulan_str.split("-"))
    else:
        today = date.today()
        tahun, bulan = today.year, today.month

    start_date = date(tahun, bulan, 1)
    last_day = calendar.monthrange(tahun, bulan)[1]
    end_date = date(tahun, bulan, last_day)

    prev_month = (start_date - timedelta(days=1)).replace(day=1)
    next_month = (end_date + timedelta(days=1)).replace(day=1)
    prev_bulan = prev_month.strftime("%Y-%m")
    next_bulan = next_month.strftime("%Y-%m")

    # Ringkasan supplier
    ringkasan = laporan_services.get_ringkasan_supplier(start_date, end_date)

    # Grafik total pembelian
    df_total = laporan_services.get_linechart_supplier_total(start_date, end_date)

    data_qty = laporan_services.get_linechart_supplier_qty(start_date, end_date)

    charts = laporan_graphic_helper.build_helper_supplier_charts(
        df_total, start_date, data_qty)

    return render(request, "laporan/supplier.html", {
        "ringkasan": ringkasan,
        "charts_supplier": json.dumps(charts, cls=DjangoJSONEncoder),
        "bulan": f"{tahun}-{bulan:02d}",
        "prev_bulan": prev_bulan,
        "next_bulan": next_bulan,
    })

@login_required
def laporan_supplier_table(request):
    bulan_str = request.GET.get("bulan")
    tahun_str = request.GET.get("tahun")
    export = request.GET.get("export")

    # --- Mode Bulanan ---
    if bulan_str and "-" in bulan_str:
        tahun, bulan = map(int, bulan_str.split("-"))
        start_date = date(tahun, bulan, 1)
        last_day = calendar.monthrange(tahun, bulan)[1]
        end_date = date(tahun, bulan, last_day)

        # Navigasi bulan sebelumnya & berikutnya
        prev_month = (start_date.replace(day=1) - timedelta(days=1)).replace(day=1)
        next_month = (end_date + timedelta(days=1)).replace(day=1)
        prev_bulan = prev_month.strftime("%Y-%m")
        next_bulan = next_month.strftime("%Y-%m")

        data = laporan_services.get_detail_supplier(start_date, end_date)

    # --- Mode Tahunan ---
    elif tahun_str:
        tahun = int(tahun_str)
        start_date = date(tahun, 1, 1)
        end_date = date(tahun, 12, 31)

        prev_month = (start_date.replace(day=1) - timedelta(days=1)).replace(day=1)
        next_month = (end_date + timedelta(days=1)).replace(day=1)
        prev_bulan = prev_month.strftime("%Y-%m")
        next_bulan = next_month.strftime("%Y-%m")

        # kalau mau ada versi tahunan, bisa bikin service khusus
        data = laporan_services.get_detail_supplier(start_date, end_date)

    # --- Default: bulan berjalan ---
    else:
        today = date.today()
        tahun, bulan = today.year, today.month
        start_date = date(tahun, bulan, 1)
        last_day = calendar.monthrange(tahun, bulan)[1]
        end_date = date(tahun, bulan, last_day)

        prev_month = (start_date.replace(day=1) - timedelta(days=1)).replace(day=1)
        next_month = (end_date + timedelta(days=1)).replace(day=1)
        prev_bulan = prev_month.strftime("%Y-%m")
        next_bulan = next_month.strftime("%Y-%m")

        data = laporan_services.get_detail_supplier(start_date, end_date)

    # --- Hitung ringkasan total ---
    total_qty = sum(d["qty_terbeli"] or 0 for d in data)
    total_pembelian = sum(d["total_pembelian"] or 0 for d in data)
    total_transaksi_keseluruhan = TransaksiPembelian.objects.filter(
        tanggal__gte=start_date,
        tanggal__lte=end_date
    ).filter(Q(status="SUKSES") | Q(status__isnull=True) | Q(status="")).\
        exclude(status="VOID").count()

    total_produk_keseluruhan = (
        DetailPembelian.objects
        .filter(
            pembelian__tanggal__gte=start_date,
            pembelian__tanggal__lte=end_date
        )
        .filter(Q(pembelian__status="SUKSES") | Q(pembelian__status__isnull=True) |
                Q(pembelian__status=""))
        .exclude(pembelian__status="VOID")
        .exclude(nama_produk__isnull=True)
        .exclude(nama_produk="")
        .values("nama_produk")
        .distinct()
        .count()
    )

    # --- Export ke Excel ---
    if export == "excel":
        df = pd.DataFrame(data)
        response = HttpResponse(content_type="application/vnd.ms-excel")
        filename = f"laporan_supplier_{start_date}_{end_date}.xlsx"
        response["Content-Disposition"] = f"attachment; filename={filename}"
        df.to_excel(response, index=False)
        return response

    return render(request, "laporan/supplier_table.html", {
        "data": data,
        "bulan": bulan_str,
        "tahun": tahun_str,
        "total_qty": total_qty,
        "total_pembelian": total_pembelian,
        "total_transaksi_keseluruhan": total_transaksi_keseluruhan,
        "total_produk_keseluruhan" : total_produk_keseluruhan,
        "prev_bulan": prev_bulan,
        "next_bulan": next_bulan,
    })

@login_required
def laporan_supplier_detail(request, id_supplier):
    supplier = get_object_or_404(Supplier, pk=id_supplier)

    # Ambil filter bulan (format YYYY-MM)
    bulan_filter = request.GET.get("bulan")
    if bulan_filter and "-" in bulan_filter:
        tahun, bulan = map(int, bulan_filter.split("-"))
    else:
        today = date.today()
        tahun, bulan = today.year, today.month
        bulan_filter = f"{tahun}-{bulan:02d}"

    # Range bulan aktif
    start_date = date(tahun, bulan, 1)
    last_day = calendar.monthrange(tahun, bulan)[1]
    end_date = date(tahun, bulan, last_day)

    # Navigasi bulan sebelumnya & berikutnya
    prev_month = (start_date - timedelta(days=1)).replace(day=1)
    next_month = (end_date + timedelta(days=1)).replace(day=1)
    prev_bulan = prev_month.strftime("%Y-%m")
    next_bulan = next_month.strftime("%Y-%m")

    # Filter transaksi hanya bulan aktif
    qs_transaksi = DetailPembelian.objects.filter(
        pembelian__supplier=supplier,
        pembelian__tanggal__gte=start_date,
        pembelian__tanggal__lte=end_date
    ).filter(Q(pembelian__status="SUKSES") | Q(pembelian__status__isnull=True) 
             | Q(pembelian__status="")).exclude(pembelian__status="VOID")

    # Ambil detail transaksi supplier
    transaksi_list = (qs_transaksi
        .values("pembelian__tanggal", "nama_produk", "qty", "harga_beli")
        .annotate(subtotal=F("harga_beli") * F("qty"))
        .order_by("pembelian__tanggal"))

    # Hitung jumlah transaksi, total pembelian supplier, dan total qty
    jumlah_transaksi = qs_transaksi.values("pembelian_id").distinct().count()
    total_transaksi = transaksi_list.aggregate(total=Sum("total"))["total"] or 0
    total_qty = qs_transaksi.aggregate(total_qty=Sum("qty"))["total_qty"] or 0

    charts = laporan_graphic_helper.build_helper_supplier_detail_charts(
        qs_transaksi, start_date, end_date, pd, bulan_filter, mark_safe,
        tahun, bulan)

    context = {
        "supplier": supplier,
        "prev_bulan": prev_bulan,
        "next_bulan": next_bulan,
        "charts_supplier_detail": json.dumps({
            "labels": charts["labels"],
            "values": charts["values"],
            "periode_text": charts["periode_text"],
        }, cls=DjangoJSONEncoder),
        "cal": charts["cal"],
        "tanggal_dict": charts["tanggal_dict"],
        "tahun": tahun,
        "bulan": bulan,
        "transaksi_list": transaksi_list,
        "jumlah_transaksi": jumlah_transaksi,
        "total_transaksi": total_transaksi,
        "total_qty": total_qty,
        "bulan_filter": bulan_filter,
    }
    return render(request, "laporan/supplier_detail.html", context)


# -------------------------------
# Stok
# -------------------------------
@login_required
def laporan_stok_view(request):
    # Ambil parameter tanggal
    start_date_str = request.GET.get("start_date")
    end_date_str = request.GET.get("end_date")

    # Default: bulan ini
    today = date.today()
    default_start = today.replace(day=1)
    default_end = today

    def parse_date(s, default):
        try:
            return datetime.strptime(s, "%Y-%m-%d").date() if s else default
        except ValueError:
            return default

    start_date_obj = parse_date(start_date_str, default_start)
    end_date_obj = parse_date(end_date_str, default_end)

    start_date = start_date_obj.strftime("%Y-%m-%d")
    end_date = end_date_obj.strftime("%Y-%m-%d")

    periode_text = f"{start_date_obj.strftime('%d %B %Y')} s/d {end_date_obj.strftime('%d %B %Y')}"
    # --- Top 10 Barang ---
    top10 = laporan_services.get_top10_barang(start_date_obj, end_date_obj)

    # grafik top 10 rusak
    top10_rusak = laporan_services.get_top10_rusak(start_date_obj, end_date_obj)

    # grafik top 10 kantor
    top10_kantor = laporan_services.get_top10_kantor(start_date_obj, end_date_obj)

    # grafik top 10 return
    top10_return = laporan_services.get_top10_return(start_date_obj, end_date_obj)

    charts = laporan_graphic_helper.build_helper_stok_charts(top10, periode_text,
                                                             top10_rusak, top10_kantor,
                                                             top10_return)

    return render(
        request,
        "laporan/stok.html",
        {
            "charts_stok": json.dumps(charts, cls=DjangoJSONEncoder),
            "start_date": start_date,
            "end_date": end_date,
            "periode_text": periode_text,
        }
    )

@login_required
def dataset_index(request):
    return render(request, "laporan/dataset_index.html")


@login_required
def dataset_member(request):
    tipe = request.GET.get("tipe")
    ranting = request.GET.get("ranting")
    year_str = request.GET.get("year")
    month_str = request.GET.get("month")

    year_int = int(year_str) if year_str else timezone.now().year
    month_int = None

    if month_str and "-" in month_str:
        year_int, month_int = map(int, month_str.split("-"))

    # ambil distinc tipe & ranting dari database
    tipe_list = Member.objects.values_list("tipe", flat=True).distinct()
    ranting_list = Member.objects.values_list("ranting", flat=True).distinct()

    dataset, months = [], []
    if tipe or ranting or year_str or month_str:
        dataset, months = laporan_services.get_dataset_member(
            year=year_int,
            month=month_int,
            tipe=tipe,
            ranting=ranting)
        
    return render(request, "laporan/dataset_member.html", {
        "dataset": dataset,
        "months": months,
        "year":year_int,
        "tipe": tipe,
        "ranting": ranting,
        "month": month_int,
        "tipe_list": tipe_list,
        "ranting_list": ranting_list,
        "pilihan_tahun": range(timezone.now().year-3, timezone.now().year+4)
    })

def export_dataset_member_excel(request):

    tipe = request.GET.get("tipe")
    ranting = request.GET.get("ranting")
    year_str = request.GET.get("year")
    month_str = request.GET.get("month")

    # parsing
    year_int = int(year_str) if year_str else None
    month_int = None
    if month_str and month_str.lower() != "none":
        if "-" in month_str: # format YYY-MM
            year_int, month_int = map(int, month_str.split("-"))
        else:   # format angka bulan saja
            month_int = int(month_str)

    # --- hanya isi dataset kalau user memang pilih filter ---
    dataset, months = [], []
    if tipe or ranting or year_str or month_str:
        dataset, months = laporan_services.get_dataset_member(
            year=year_int,
            month=month_int,
            tipe=tipe,
            ranting=ranting
        )
    else:
        dataset, months = [], []
    return laporan_excel_helper.helper_export_dataset_member_excel(
        dataset, months, year_int, tipe, ranting)

@login_required
def dataset_member_kategori_produk(request):
    tipe = request.GET.get("tipe")
    ranting = request.GET.get("ranting")
    year_str = request.GET.get("year")

    year_int = int(year_str) if year_str else timezone.now().year

    dataset, kategori_list = [], []
    if tipe or ranting or year_str:
        dataset, kategori_list = laporan_services.get_dataset_member_kategori_produk(
            year=year_int,
            tipe=tipe,
            ranting=ranting)
        
    return render(request, "laporan/dataset_member_kategori.html", {
        "dataset": dataset,
        "kategori_list": kategori_list,
        "year": year_int,
        "tipe": tipe,
        "ranting": ranting,
        "tipe_list": Member.objects.values_list("tipe", flat=True).distinct(),
        "ranting_list": Member.objects.values_list("ranting", flat=True).distinct(),
        "pilihan_tahun": range(timezone.now().year-3, timezone.now().year+4)
    })

def export_dataset_member_kategori_produk_excel(request):
    tipe = request.GET.get("tipe")
    ranting = request.GET.get("ranting")
    year = int(request.GET.get("year", timezone.now().year))

    dataset, kategori_list = laporan_services.get_dataset_member_kategori_produk(
        year=year,
        tipe=tipe,
        ranting=ranting)

    return laporan_excel_helper.helper_export_dataset_member_kategori_produk_excel(
        year, kategori_list, dataset, tipe, ranting)

@login_required
def dataset_pengeluaran(request):
    account = request.GET.get("account")
    category = request.GET.get("category")
    year_str = request.GET.get("year")
    month_str = request.GET.get("month")

    year_int = int(year_str) if year_str else timezone.now().year
    month_int = None

    if month_str:
        if "-" in month_str:
            year_int, month_int = map(int, month_str.split("-"))
        else:
            month_int = int(month_str)

    dataset, months = [], []
    if account or category or year_str or month_str:
        dataset, months = laporan_services.get_dataset_pengeluaran(
            year=year_int,
            month=month_int,
            account=account,
            category=category)
        
    return render(request, "laporan/dataset_pengeluaran.html", {
        "dataset": dataset,
        "months": months,
        "year": year_int,
        "month": month_str,
        "account": account,
        "category": category,
        "account_list": ExpenseAccount.objects.all(),
        "category_list": ExpenseCategory.objects.values_list("name", flat=True).distinct(),
        "pilihan_tahun": range(timezone.now().year-3, timezone.now().year+4)
    })

def export_dataset_pengeluaran_excel(request):
    account = request.GET.get("account")
    category = request.GET.get("category")
    year_str = request.GET.get("year")
    month_str = request.GET.get("month")

    year_int = int(year_str) if year_str else timezone.now().year
    month_int = None
    if month_str and "-" in month_str:
        year_int, month_int = map(int, month_str.split("-"))
    elif month_str:
        month_int = int(month_str)
        
    dataset, months = laporan_services.get_dataset_pengeluaran(
        year=year_int,
        month=month_int,
        account=account,
        category=category)
    
    return laporan_excel_helper.helper_export_dataset_pengeluaran_excel(
        year_int, months, dataset)
    
@login_required
def dataset_supplier(request):
    supplier = request.GET.get("supplier")
    year_str = request.GET.get("year")
    month_str = request.GET.get("month")

    year_int = int(year_str) if year_str else timezone.now().year
    month_int = None
    if month_str and "-" in month_str:
        year_int, month_int = map(int, month_str.split("-"))
    elif month_str:
        month_int = int(month_str)

    dataset, months = [], []
    if supplier or year_str or month_str:
        dataset, months = laporan_services.get_dataset_supplier(
            year=year_int,
            month=month_int,
            supplier=supplier)
        
    return render(request, "laporan/dataset_supplier.html", {
        "dataset": dataset,
        "months": months,
        "month": month_str,
        "year": year_int,
        "supplier": supplier,
        "supplier_list": Supplier.objects.values_list("nama_supplier",
                                                      flat=True).distinct(),
        "pilihan_tahun": range(timezone.now().year-3, timezone.now().year+4)
    })

def export_dataset_supplier_excel(request):
    supplier = request.GET.get("supplier")
    year_str = request.GET.get("year")
    month_str = request.GET.get("month")

    year_int = int(year_str) if year_str else timezone.now().year
    month_int = None
    if month_str and "-" in month_str:
        year_int, month_int = map(int, month_str.split("-"))
    elif month_str:
        month_int = int(month_str)
    
    if supplier or year_str or month_str:
        dataset, months = laporan_services.get_dataset_supplier(
            year=year_int,
            month=month_int,
            supplier=supplier)
    
    return laporan_excel_helper.helper_export_dataset_supplier_excel(
        year_int, months, dataset)

@login_required
def dataset_produk_kategori(request):
    kategori = request.GET.get("kategori")
    year_str = request.GET.get("year")
    month_str = request.GET.get("month")
    
    year_int = int(year_str) if year_str else timezone.now().year
    month_int = None
    if month_str and "-" in month_str:
        year_int, month_int = map(int, month_str.split("-"))
    elif month_str:
        month_int = int(month_str)

    dataset, months, kategori_list = laporan_services.get_dataset_produk_kategori(
        year=year_int,
        month=month_int,
        kategori=kategori)

    if not (kategori or month_str or year_str):
        dataset = []
        months = []

    return render(request, "laporan/dataset_produk_kategori.html", {
        "dataset": dataset,
        "year": year_int,
        "months": months,
        "month": month_str,
        "kategori": kategori,
        "kategori_list": kategori_list,
        "pilihan_tahun": range(timezone.now().year-3, timezone.now().year+4)
    })

def export_dataset_produk_kategori_excel(request):
    kategori = request.GET.get("kategori")
    year_str = request.GET.get("year")
    month_str = request.GET.get("month")

    year_int = int(year_str) if year_str else timezone.now().year
    month_int = None
    if month_str and "-" in month_str:
        year_int, month_int = map(int, month_str.split("-"))
    elif month_str:
        month_int = int(month_str)

    dataset, months, kategori_list = laporan_services.get_dataset_produk_kategori(
        year=year_int,
        month=month_int,
        kategori=kategori)
    
    if not (kategori or month_str or year_str):
        dataset = []
        months = []
    return laporan_excel_helper.helper_export_dataset_produk_kategori_excel(
        year_int, months, dataset)

@login_required
def dataset_produk_nama(request):
    nama_produk = request.GET.get("nama_produk")
    year_str = request.GET.get("year")
    month_str = request.GET.get("month")

    year_int = int(year_str) if year_str else timezone.now().year
    month_int = None
    if month_str and "-" in month_str:
        year_int, month_int = map(int, month_str.split("-"))
    elif month_str:
        month_int = int(month_str)

    dataset, months, produk_list = laporan_services.get_dataset_produk_nama(
        year=year_int,
        month=month_int,
        nama_produk=nama_produk)
    
    if not (nama_produk or month_str or year_str):
        dataset = []
        months = []

    return render(request, "laporan/dataset_produk_nama.html", {
        "dataset": dataset,
        "months": months,
        "year": year_int,
        "month": month_str,
        "nama_produk": nama_produk,
        "produk_list": produk_list,
        "pilihan_tahun": range(timezone.now().year-3, timezone.now().year+4)
    })

def export_dataset_produk_nama_excel(request):
    nama_produk = request.GET.get("nama_produk")
    year_str = request.GET.get("year")
    month_str = request.GET.get("month")

    year_int = int(year_str) if year_str else timezone.now().year
    month_int = None
    if month_str and "-" in month_str:
        year_int, month_int = map(int, month_str.split("-"))
    elif month_str:
        month_int = int(month_str)

    dataset, months, produk_list = laporan_services.get_dataset_produk_nama(
        year=year_int,
        month=month_int,
        nama_produk=nama_produk)
    
    return laporan_excel_helper.helper_export_dataset_produk_nama_excel(
        year_int, months, dataset)

@login_required
def dataset_stok(request):
    nama_produk = request.GET.get("nama_produk")
    year_str = request.GET.get("year")
    month_str = request.GET.get("month")

    year_int = int(year_str) if year_str else timezone.now().year
    month_int = None
    if month_str and "-" in month_str:
        year_int, month_int = map(int, month_str.split("-"))
    elif month_str:
        month_int = int(month_str)

    dataset, months, produk_list = laporan_services.get_dataset_stok(
        year=year_int,
        month=month_int,
        nama_produk=nama_produk
    )

    if not (nama_produk or month_str or year_str):
        dataset = []
        months = []

    return render(request, "laporan/dataset_stok.html", {
        "dataset": dataset,
        "months": months,
        "year": year_int,
        "month": month_str,
        "nama_produk": nama_produk,
        "produk_list": produk_list,
        "pilihan_tahun": range(timezone.now().year-3, timezone.now().year+4)
    })


def export_dataset_stok_excel(request):
    nama_produk = request.GET.get("nama_produk")
    year_str = request.GET.get("year")
    month_str = request.GET.get("month")

    year_int = int(year_str) if year_str else timezone.now().year
    month_int = None
    if month_str and "-" in month_str:
        year_int, month_int = map(int, month_str.split("-"))
    elif month_str:
        month_int = int(month_str)

    dataset, months, produk_list = laporan_services.get_dataset_stok(
        year=year_int,
        month=month_int,
        nama_produk=nama_produk
    )
    return laporan_excel_helper.helper_export_dataset_stok_excel(
        year_int, months, dataset)

# CyberMap
def cybermap_data(request):
    """
    Deprecated: This function is no longer used.
    """
    # Ambil filter bulan (format YYYY-MM)
    bulan_filter = request.GET.get("bulan")
    if bulan_filter and "-" in bulan_filter:
        tahun, bulan = map(int, bulan_filter.split("-"))
    else:
        today = date.today()
        tahun, bulan = today.year, today.month
        bulan_filter = f"{tahun}-{bulan:02d}"

    # Range bulan aktif
    start_date = date(tahun, bulan, 1)
    last_day = calendar.monthrange(tahun, bulan)[1]
    end_date = date(tahun, bulan, last_day)

    # Navigasi bulan sebelumnya & berikutnya
    prev_month = (start_date - timedelta(days=1)).replace(day=1)
    next_month = (end_date + timedelta(days=1)).replace(day=1)
    prev_bulan = prev_month.strftime("%Y-%m")
    next_bulan = next_month.strftime("%Y-%m")

    # ambil koordinat kantor
    kantor = Kelurahan.objects.filter(nama="Kantor").first()
    if not kantor:
        return JsonResponse([], safe=False)

    transaksis = TransaksiPenjualan.objects.filter(
        tanggal__date__gte=start_date,
        tanggal__date__lte=end_date
    ).order_by("tanggal")

    data = []
    for t in transaksis:
        if t.kode_member and t.kode_member.kelurahan and \
            t.kode_member.kelurahan.latitude and t.kode_member.kelurahan.longitude:
            data.append({
                "nama": t.nama_member,
                "source_lat": kantor.latitude,
                "source_lon": kantor.longitude,
                "target_lat": t.kode_member.kelurahan.latitude,
                "target_lon": t.kode_member.kelurahan.longitude,
                "tanggal": t.tanggal.date().isoformat()
            })
    return JsonResponse({
        "bulan_filter": bulan_filter,
        "prev_bulan": prev_bulan,
        "next_bulan": next_bulan,
        "transaksi": data
    })

@login_required
def cybermap_view(request):
    """
    Deprecated: This function is no longer used.
    """
    bulan_filter = request.GET.get("bulan")
    if bulan_filter and "-" in bulan_filter:
        tahun, bulan = map(int, bulan_filter.split("-"))
    else:
        today = date.today()
        tahun, bulan = today.year, today.month
        bulan_filter = f"{tahun}-{bulan:02d}"

    # Range bulan aktif
    start_date = date(tahun, bulan, 1)
    last_day = calendar.monthrange(tahun, bulan)[1]
    end_date = date(tahun, bulan, last_day)

    # Navigasi bulan sebelumnya & berikutnya
    prev_month = (start_date - timedelta(days=1)).replace(day=1)
    next_month = (end_date + timedelta(days=1)).replace(day=1)
    prev_bulan = prev_month.strftime("%Y-%m")
    next_bulan = next_month.strftime("%Y-%m")
    bulan_nama = f"{calendar.month_name[bulan]} {tahun}"

    context = {
        "bulan_filter": bulan_filter,
        "bulan_nama": bulan_nama,
        "prev_bulan": prev_bulan,
        "next_bulan": next_bulan,
    }
    return render(request, "laporan/cybermap.html", context)

@login_required
def barchart_dashboard(request):
    """
    Deprecated: This function is no longer used.
    """
    context = {
        'produk_penjualan': laporan_services.top5_produk_penjualan(),
        'produk_kategori': laporan_services.top5_produk_kategori(),
        'member_tipe': laporan_services.top5_member_tipe(),
        'member_ranting': laporan_services.top5_member_ranting(),
        'supplier_pembelian': laporan_services.top5_supplier_pembelian(),
    }
    return render(request, 'laporan/barchart.html', context)

def laporan_api(request, jenis):
    year = int(request.GET.get("year", timezone.now().year))

    if jenis == "ringkasan":
        data = laporan_services.get_ringkasan_tahunan(year)
        charts = laporan_graphic_helper.build_ringkasan_charts(data, year)

        member_tipe = laporan_services.get_member_belanja_per_tipe(year)
        member_ranting = laporan_services.get_member_belanja_per_ranting(year)
        charts_member = laporan_graphic_helper.build_helper_member_charts_ringkasan(member_tipe, member_ranting, year)

        supplier = laporan_services.get_supplier_ringkasan(year)
        charts_supplier = laporan_graphic_helper.build_helper_supplier_ringkasan_chart(supplier)

        kategori_produk = laporan_services.get_produk_kategori_ringkasan(year)
        charts_kategori_produk = laporan_graphic_helper.build_helper_produk_kategori_chart(kategori_produk)

        pengeluaran_akun = laporan_services.get_pengeluaran_per_akun_tahunan(year)
        charts_pengeluaran_akun = laporan_graphic_helper.build_helper_pengeluaran_akun_chart(pengeluaran_akun)

        result = charts, charts_member, charts_supplier, charts_kategori_produk, charts_pengeluaran_akun

    elif jenis == "penjualan":
        today = timezone.now().date()
        start_date_str = request.GET.get("start_date")
        end_date_str = request.GET.get("end_date")
        if start_date_str and end_date_str:
            try:
                start_date = datetime.strptime(start_date_str, "%Y-%m-%d").date()
                end_date = datetime.strptime(end_date_str, "%Y-%m-%d").date()
            except ValueError:
                start_date = today.replace(day=1)
                end_date = today
        else:
            start_date = today.replace(day=1)
            end_date = today
        periode_text = f"Periode {start_date.strftime('%d %b %Y')} - {end_date.strftime('%d %b %Y')}"

        qs = TransaksiPenjualan.objects.filter(tanggal__range=(
            start_date, end_date), status="SELESAI")
        daily_sales = qs.annotate(hari=TruncDate("tanggal")).values("hari").annotate(
            total=Sum("total_harga"),jumlah=Count("id_transaksi")).order_by("hari")

        charts = laporan_graphic_helper.build_penjualan_charts(
            qs, daily_sales, periode_text)

        result = charts

    elif jenis == "pembelian":
        start_date_str = request.GET.get("start_date")
        end_date_str = request.GET.get("end_date")

        today = date.today()
        default_start = today.replace(day=1)
        default_end = today

        start_date_obj = parse_date(start_date_str, default_start)
        end_date_obj = parse_date(end_date_str, default_end)

        start_date = start_date_obj.strftime("%Y-%m-%d")
        end_date = end_date_obj.strftime("%Y-%m-%d")

        if not start_date or not end_date:
            today = date.today()
            start_date = today.replace(day=1).strftime("%Y-%m-%d")

        harian = laporan_services.get_pembelian_harian(start_date, end_date)
        mingguan = laporan_services.get_pembelian_mingguan(start_date, end_date)

        # Kalender bulanan
        year, month = start_date_obj.year, start_date_obj.month
        periode_text = f"{start_date_obj.strftime('%d %B %Y')} s/d {end_date_obj.strftime('%d %B %Y')}"

        # Data harian
        labels_harian = [d["tanggal"].strftime("%d/%m") for d in harian]
        values_harian = [d["total"] for d in harian]

        # Data mingguan
        labels_mingguan = [f"Minggu {d['minggu']}" for d in mingguan]
        values_mingguan = [d["total"] for d in mingguan]

        charts = laporan_graphic_helper.build_pembelian_charts(
            labels_harian, values_harian, periode_text,
            labels_mingguan, values_mingguan)

        result = charts

    elif jenis == "pengeluaran":
        periode_text = f"{start_date_obj.strftime('%d %B %Y')} s/d {end_date_obj.strftime('%d %B %Y')}"

        per_akun_harian, _, _ = laporan_services.get_pengeluaran_harian_per_akun(
            start_date, end_date)
        per_akun = laporan_services.get_pengeluaran_per_akun(start_date, end_date)
        per_akun = laporan_graphic_helper.build_helper_pengeluaran_per_akun_charts(per_akun)

        # total per hari
        labels_harian = [d["date"].strftime("%d/%m") for d in harian]
        values_harian = [d["total"] for d in harian]

        charts = laporan_graphic_helper.build_helper_pengeluaran_harian_charts(
            labels_harian, values_harian, periode_text, per_akun_harian)

        result = charts

    elif jenis == "member":
        data_tipe = laporan_services.get_linechart_tipe(start_date, end_date)
        data_ranting = laporan_services.get_linechart_ranting(start_date, end_date)
        periode_label = f"{start_date.strftime('%B %Y')}"

        charts = laporan_graphic_helper.build_helper_member_charts(
            data_tipe, periode_label, data_ranting, start_date, end_date)

        result = charts
    
    elif jenis == "produk":
        qs = DetailPenjualan.objects.filter(
            transaksi__tanggal__date__gte=start_date,
            transaksi__tanggal__date__lte=end_date,
            transaksi__status="SELESAI"
        )

        data_jual = laporan_services.get_linechart_jual(start_date, end_date)
        data_qty = laporan_services.get_linechart_qty(start_date, end_date)

        charts = laporan_graphic_helper.build_helper_produk_charts(
            qs, data_qty, data_jual, start_date, end_date)

        result = charts
    
    elif jenis == "supplier":
        df_total = laporan_services.get_linechart_supplier_total(start_date, end_date)

        data_qty = laporan_services.get_linechart_supplier_qty(start_date, end_date)

        charts = laporan_graphic_helper.build_helper_supplier_charts(
            df_total, start_date, data_qty)

        result = charts

    elif jenis == "stok":
        top10 = laporan_services.get_top10_barang(start_date_obj, end_date_obj)

        top10_rusak = laporan_services.get_top10_rusak(start_date_obj, end_date_obj)

        top10_kantor = laporan_services.get_top10_kantor(start_date_obj, end_date_obj)

        top10_return = laporan_services.get_top10_return(start_date_obj, end_date_obj)

        charts = laporan_graphic_helper.build_helper_stok_charts(top10, periode_text,
                                                                top10_rusak, top10_kantor,
                                                                top10_return)

        result = charts

    elif jenis == "sampah":
        ringkasan_jenis = laporan_services.get_ringkasan_sampah_per_jenis(
            start_date, end_date)
        top_produk = laporan_services.get_top10_produk_sampah(start_date, end_date)
        top_member = laporan_services.get_top10_member_sampah(start_date, end_date)

        charts = laporan_graphic_helper.build_helper_sampah_charts(
            ringkasan_jenis, top_produk, top_member)

        result = charts

    response = JsonResponse(result, safe=False)
    response["Cache-Control"] = "public, max-age=300, s-maxage=300"
    return response

# Parse string ke date, atau pakai default
def parse_date(s, default):
    try:
        return datetime.strptime(s, "%Y-%m-%d").date() if s else default
    except ValueError:
        return default