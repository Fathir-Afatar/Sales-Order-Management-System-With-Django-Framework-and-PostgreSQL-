# laporan_views.py
from django.shortcuts import render, get_object_or_404
from django.db.models import Sum, F, Count, Q
from django.db.models.functions import TruncDate, TruncDay
from django.utils import timezone
from django.utils.timezone import now
from django.utils.safestring import mark_safe
from pos_pintar.services import laporan_services
from datetime import datetime, date, timedelta, time
from pos_pintar.models.master import Kelurahan
from pos_pintar.models import TransaksiPenjualan, DetailPenjualan, Member, Produk, DetailPembelian, Supplier, TransaksiPembelian
from pos_pintar.models.master import Supplier, Member, ExpenseTransaction, ExpenseAccount, ExpenseCategory
from pos_pintar.models.transaksi import TransaksiLuarPenjualan
import json
from decimal import Decimal
import calendar
from django.http import JsonResponse
import openpyxl # type: ignore
from openpyxl.styles import Font, Alignment # type: ignore
from django.http import HttpResponse, HttpResponseBadRequest
import plotly.graph_objects as go
from plotly.offline import plot
from plotly.subplots import make_subplots
import plotly.express as px
import plotly.io as pio
import pandas as pd
from django.contrib.auth.decorators import login_required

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
    start_date_str = request.GET.get("start_date")
    end_date_str = request.GET.get("end_date")

    today = timezone.now().date()
    today_label = timezone.now().day # untuk label hari ini.

    if start_date_str and end_date_str:
        try:
            start_date = datetime.strptime(start_date_str, "%Y-%m-%d").date()
            end_date = datetime.strptime(end_date_str, "%Y-%m-%d").date()
        except ValueError:
            # fallback kalau parsing gagal
            start_date = today.replace(day=1)
            end_date = today
    else:
        # default: awal bulan sampai hari ini
        start_date = today.replace(day=1)
        end_date = today

    data = laporan_services.get_ringkasan(start_date, end_date)

    # Grafik pie chart untuk transaksi (kecuali void)

    fig_normal = px.pie(
        names=["Penjualan", "Pembelian", "Pengeluaran"],
        values=[data["total_penjualan"], data["total_pembelian"], data["total_pengeluaran"]],
        title="Ringkasan Transaksi",
        color=["Penjualan", "Pembelian", "Pengeluaran"],
        color_discrete_map={
            "Penjualan": "#4CAF50",
            "Pembelian": "#2196F3",
            "Pengeluaran": "#FF9800"
        }
    )
    chart_normal = pio.to_html(fig_normal, full_html=False)

    # Pie chart transaksi VOID
    fig_void = px.pie(
        names=["Penjualan VOID", "Pembelian VOID"],
        values=[data["total_penjualan_void"], data["total_pembelian_void"]],
        title="Transaksi Salah (VOID)",
        color=["Penjualan VOID", "Pembelian VOID"],
        color_discrete_map={
            "Penjualan VOID": "red",
            "Pembelian VOID": "purple"
        }
    )
    chart_void = pio.to_html(fig_void, full_html=False)

    # Kalender bulanan
    year, month = start_date.year, start_date.month
    month_name = calendar.month_name[month]
    cal = calendar.monthcalendar(year, month)
    daily_data = {}
    for week in cal:
        for day in week:
            if day != 0:
                d = date(year, month, day)
                ringkasan = laporan_services.get_ringkasan(d, d)
                daily_data[day] = ringkasan

    context = {
        "data": data,
        "start_date": start_date,
        "end_date": end_date,
        "today_label": today_label,
        "chart_normal": chart_normal,
        "chart_void": chart_void,
        "calendar": cal,
        "daily_data": daily_data,
        "year": year,
        "month": month,
        "month_name": month_name,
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

    qs = TransaksiPenjualan.objects.filter(tanggal__range=(start_date, end_date), status="SELESAI")

    # Ringkasan periode
    ringkasan_periode = laporan_services.get_penjualan_ringkasan_range(start_date, end_date)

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

    # Config umum untuk semua grafik
    plotly_config = {
        "displaylogo": False,  # hilangkan logo Plotly
        "modeBarButtonsToRemove": [
            "select2d", "lasso2d", "hoverCompareCartesian", "hoverClosestCartesian",
            "toggleSpikelines", "autoScale2d", "resetScale2d"
        ],
        "toImageButtonOptions": {
            "format": "png",       # format export
            "filename": "grafik_laporan",  # nama file default
            "height": 600,
            "width": 1000,
            "scale": 2             # resolusi lebih tajam
        }
    }

    chart_labels = [d["hari"].strftime("%Y-%m-%d") for d in daily_sales]
    chart_penjualan = [d["total"] for d in daily_sales]
    chart_jumlah = [d["jumlah"] for d in daily_sales]

    # Grafik 1: Trend Transaksi Harian
    fig_trend = go.Figure()
    fig_trend.add_trace(go.Scatter(
        x=chart_labels, y=chart_penjualan,
        mode="lines+markers", name="Total Penjualan",
    line=dict(shape="spline", smoothing=1.3, color="royalblue", width=2),
    marker=dict(color="darkblue")
    ))
    fig_trend.update_layout(
        yaxis=dict(tickformat=","),
        title=None,
        annotations=[
            dict(
                text="<b>Trend Transaksi Harian</b>",
                x=0.5, y=1.15, xref="paper", yref="paper",
                showarrow=False, font=dict(size=18, color="black")
            ),
            dict(
                text=periode_text,
                x=0.5, y=1.08, xref="paper", yref="paper",
                showarrow=False, font=dict(size=14, color="gray")
            )
        ],
        autosize=True,
        margin=dict(l=40, r=40, t=100, b=40), # tambah margin atas biar tidak mepet grid
        height=400,
        xaxis_title="Tanggal",
        yaxis_title="Total Penjualan (Rp)"
    )
    grafik_trend = plot(fig_trend, output_type="div", include_plotlyjs="cdn", config=plotly_config)

    # Grafik 2: Jumlah Transaksi Harian
    fig_jumlah = go.Figure()
    fig_jumlah.add_trace(go.Scatter(
        x=chart_labels, y=chart_jumlah,
        mode="lines+markers", name="Jumlah Transaksi",
        line=dict(shape="spline", smoothing=1.3, color="seagreen", width=2),
        marker=dict(color="darkgreen")
    ))
    fig_jumlah.update_layout(
        yaxis=dict(tickformat=","),
        title=None,
        annotations=[
            dict(
                text="<b>Jumlah Transaksi Harian</b>",
                x=0.5, y=1.15, xref="paper", yref="paper",
                showarrow=False, font=dict(size=18, color="black")
            ),
            dict(
                text=periode_text,
                x=0.5, y=1.08, xref="paper", yref="paper",
                showarrow=False, font=dict(size=14, color="gray")
            )
        ],
        autosize=True,
        margin=dict(l=40, r=40, t=100, b=40),
        height=400,
        xaxis_title="Tanggal",
        yaxis_title="Jumlah Transaksi"
    )
    grafik_jumlah = plot(fig_jumlah, output_type="div", include_plotlyjs=False, config=plotly_config)
    
    # Grafik 3, Jumlah Transaksi berdasarkan Tipe dan Ranting

    tipe_qs = qs.values("kode_member__tipe").annotate(jumlah=Count("id_transaksi"))
    chart_tipe_labels = [t["kode_member__tipe"] or "Non-Member" for t in tipe_qs]
    chart_tipe_data = [t["jumlah"] for t in tipe_qs]

    ranting_qs = qs.values("kode_member__ranting").annotate(jumlah=Count("id_transaksi"))
    chart_ranting_labels = [r["kode_member__ranting"] or "Tidak Ada" for r in ranting_qs]
    chart_ranting_data = [r["jumlah"] for r in ranting_qs]

    # buat pie chart
    fig_pie_duo = make_subplots(
        rows=1, cols=2,
        specs=[[{'type':'domain'}, {'type':'domain'}]],
        subplot_titles=("Tipe Member", "Ranting Member")
    )

    fig_pie_duo.add_trace(go.Pie(labels=chart_tipe_labels, values=chart_tipe_data, name="Tipe Member", textinfo="label+percent+value"), 1, 1)
    fig_pie_duo.add_trace(go.Pie(labels=chart_ranting_labels, values=chart_ranting_data, name="Ranting Member", textinfo="label+percent+value"), 1, 2)

    fig_pie_duo.update_layout(
        title=None,
        annotations=[
            dict(
                text="<b>Jumlah Transaksi Berdasarkan Tipe & Ranting Member</b>",
                x=0.5, y=1.18, xref="paper", yref="paper",
                showarrow=False, font=dict(size=18, color="black")
            ),
            dict(
                text=periode_text,
                x=0.5, y=1.10, xref="paper", yref="paper",
                showarrow=False, font=dict(size=14, color="gray")
            )
        ],
        autosize=True,
        margin=dict(l=40, r=40, t=120, b=40),
        height=400
    )

    grafik_pie_duo = plot(fig_pie_duo, output_type="div", include_plotlyjs=False, config=plotly_config)

    # Grafik 4 Jumlah transaksi berdasarkan Tipe dan Ranting

    tipe_qs_total = qs.values("kode_member__tipe").annotate(total=Sum("total_harga"))
    chart_tipe_labels_total = [t["kode_member__tipe"] or "Non-Member" for t in tipe_qs_total]
    chart_tipe_data_total = [t["total"] for t in tipe_qs_total]

    ranting_qs_total = qs.values("kode_member__ranting").annotate(total=Sum("total_harga"))
    chart_ranting_labels_total = [r["kode_member__ranting"] or "Tidak Ada" for r in ranting_qs_total]
    chart_ranting_data_total = [r["total"] for r in ranting_qs_total]

    fig_pie_duo_total = make_subplots(
        rows=1, cols=2,
        specs=[[{'type':'domain'}, {'type':'domain'}]],
        subplot_titles=("Tipe Member (Total Nilai)", "Ranting Member (Total Nilai)")
    )

    fig_pie_duo_total.add_trace(go.Pie(
        labels=chart_tipe_labels_total,
        values=chart_tipe_data_total,
        name="Tipe Member",
        textinfo="label+percent+value"
    ), 1, 1)

    fig_pie_duo_total.add_trace(go.Pie(
        labels=chart_ranting_labels_total,
        values=chart_ranting_data_total,
        name="Ranting Member",
        textinfo="label+percent+value"
    ), 1, 2)

    fig_pie_duo_total.update_layout(
        title=None,
        annotations=[
            dict(
                text="<b>Total Nilai Transaksi Berdasarkan Tipe & Ranting Member</b>",
                x=0.5, y=1.18, xref="paper", yref="paper",
                showarrow=False, font=dict(size=18, color="black")
            ),
            dict(
                text=periode_text,
                x=0.5, y=1.10, xref="paper", yref="paper",
                showarrow=False, font=dict(size=14, color="gray")
            )
        ],
        autosize=True,
        margin=dict(l=40, r=40, t=120, b=40),
        height=400
    )

    grafik_pie_duo_total = plot(fig_pie_duo_total, output_type="div", include_plotlyjs=False, config=plotly_config)

    # Grafik 5 Metode pembayaran
    metode_qs = qs.values("metode_bayar").annotate(total=Sum("total_harga"))
    chart_metode_labels = [m["metode_bayar"] or "Tidak Ada" for m in metode_qs]
    chart_metode_data = [m["total"] for m in metode_qs]

    fig_metode = go.Figure(data=[go.Pie(
        labels=chart_metode_labels,
        values=chart_metode_data,
        textinfo="label+percent+value",
        hole=0.3
    )])

    # Dorong chart ke bawah
    fig_metode.update_traces(
        textinfo="label+percent+value",
        rotation=90,
        domain=dict(y=[0,0.8])
    )

    fig_metode.update_layout(
        annotations=[
            dict(
                text="<b>Total Transaksi Berdasarkan Metode Pembayaran</b>",
                x=0.5, y=1.15, xref="paper", yref="paper",
                showarrow=False, font=dict(size=18, color="black")
            ),
            dict(
                text=periode_text,
                x=0.5, y=1.08, xref="paper", yref="paper",
                showarrow=False, font=dict(size=14, color="gray")
            )
        ],
        margin=dict(l=40, r=40, t=100, b=40),
        height=420
    )

    
    grafik_metode = plot(fig_metode, output_type="div", include_plotlyjs=False, config=plotly_config)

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
        "grafik_trend": grafik_trend,
        "grafik_jumlah": grafik_jumlah,
        "grafik_pie_duo": grafik_pie_duo,
        "grafik_pie_duo_total": grafik_pie_duo_total,
        "grafik_metode": grafik_metode,
    }
    return render(request, "laporan/penjualan.html", context)

def laporan_produk_detail_view(request):
    produk_nama = request.GET.get("produk")
    start_date_str = request.GET.get("start_date")
    end_date_str = request.GET.get("end_date")

    start_date = datetime.strptime(start_date_str, "%Y-%m-%d").date() if start_date_str else None
    end_date = datetime.strptime(end_date_str, "%Y-%m-%d").date() if end_date_str else None

    data = {}
    if produk_nama and start_date and end_date:
        qs = DetailPenjualan.objects.filter(
            transaksi__tanggal__range=(start_date, end_date),
            produk__nama_produk=produk_nama
        )

        pendapatan = qs.aggregate(Sum("subtotal"))["subtotal__sum"] or 0
        laba = sum([
            (d.harga_satuan - (d.produk.harga_beli if d.produk else 0)) * d.jumlah
            for d in qs
        ])
        total_unit = qs.aggregate(Sum("jumlah"))["jumlah__sum"] or 0

        data = {
            "produk": produk_nama,
            "pendapatan": pendapatan,
            "laba": laba,
            "unit": total_unit,
        }

    return JsonResponse(data)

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
    data_void = laporan_services.get_pembelian_ringkasan_void(start_date, end_date)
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

    # Config toolbar seragam
    plotly_config = {
        "displaylogo": False,
        "modeBarButtonsToRemove": [
            "select2d", "lasso2d", "hoverCompareCartesian", "hoverClosestCartesian",
            "toggleSpikelines", "autoScale2d", "resetScale2d"
        ],
        "toImageButtonOptions": {
            "format": "png",
            "filename": "grafik_pembelian",
            "height": 600,
            "width": 1000,
            "scale": 2
        }
    }

    # Grafik Total Pembelian Harian
    fig_harian = go.Figure()
    fig_harian.add_trace(go.Scatter(
        x=labels_harian, y=values_harian,
        mode="lines+markers", name="Total Pembelian",
        line=dict(shape="spline", smoothing=1.3, color="firebrick", width=2),
        marker=dict(color="darkred")
    ))
    fig_harian.update_layout(
        yaxis=dict(tickformat=","),
        title=None,
        annotations=[
            dict(text="<b>Total Pembelian Harian</b>", x=0.5, y=1.15, xref="paper", yref="paper",
                 showarrow=False, font=dict(size=18, color="black")),
            dict(text=periode_text, x=0.5, y=1.08, xref="paper", yref="paper",
                 showarrow=False, font=dict(size=14, color="gray"))
        ],
        margin=dict(l=40, r=40, t=100, b=40),
        height=400,
        xaxis_title="Tanggal",
        yaxis_title="Total Pembelian (Rp)"
    )
    grafik_harian = plot(fig_harian, output_type="div", include_plotlyjs="cdn", config=plotly_config)

    # Grafik Tren Mingguan
    fig_tren = go.Figure()
    fig_tren.add_trace(go.Scatter(
        x=labels_mingguan, y=values_mingguan,
        mode="lines+markers", name="Total Pembelian Mingguan",
        line=dict(shape="spline", smoothing=1.3, color="royalblue", width=2),
        marker=dict(color="darkblue")
    ))
    fig_tren.update_layout(
        yaxis=dict(tickformat=","),
        title=None,
        annotations=[
            dict(text="<b>Tren Pembelian Mingguan</b>", x=0.5, y=1.15, xref="paper", yref="paper",
                 showarrow=False, font=dict(size=18, color="black")),
            dict(text=periode_text, x=0.5, y=1.08, xref="paper", yref="paper",
                 showarrow=False, font=dict(size=14, color="gray"))
        ],
        margin=dict(l=40, r=40, t=100, b=40),
        height=400,
        xaxis_title="Periode",
        yaxis_title="Total Pembelian (Rp)"
    )
    grafik_tren = plot(fig_tren, output_type="div", include_plotlyjs=False, config=plotly_config)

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
            "grafik_harian": grafik_harian,
            "grafik_tren": grafik_tren,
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
    harian, start_date_obj, end_date_obj = laporan_services.get_pengeluaran_harian(start_date, end_date)
    periode_text = f"{start_date_obj.strftime('%d %B %Y')} s/d {end_date_obj.strftime('%d %B %Y')}"
    per_akun = laporan_services.get_pengeluaran_per_akun(start_date, end_date)
    per_akun_harian, _, _ = laporan_services.get_pengeluaran_harian_per_akun(start_date, end_date)
    total_pengeluaran = laporan_services.get_pengeluaran_total(start_date, end_date)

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

    for akun in per_akun:
        labels = [k["nama_kategori"] for k in akun["kategori"]]
        values = [k["total"] for k in akun["kategori"]]
        fig = go.Figure(data=[go.Pie(
            labels=labels,
            values=values,
            textinfo="label+percent",
            hoverinfo="label+value+percent",
            marker=dict(line=dict(color="#fff", width=2))
        )])
        fig.update_layout(
            title=dict(text="Komposisi Kategori", x=0.5),
            margin=dict(t=40, b=20)
        )
        akun["grafik"] = plot(fig, output_type="div", include_plotlyjs=False)

    # total per hari
    labels_harian = [d["date"].strftime("%d/%m") for d in harian]
    values_harian = [d["total"] for d in harian]

    # Config toolbar seragam
    plotly_config = {
        "displaylogo": False,
        "modeBarButtonsToRemove": [
            "select2d","lasso2d","hoverCompareCartesian","hoverClosestCartesian",
            "toggleSpikelines","autoScale2d","resetScale2d"
        ],
        "toImageButtonOptions": {
            "format":"png","filename":"grafik_pengeluaran","height":600,"width":1000,"scale":2
        }
    }

    # Grafik line pengeluaran harian
    fig_pengeluaran = go.Figure()
    fig_pengeluaran.add_trace(go.Scatter(
        x=labels_harian, y=values_harian,
        mode="lines+markers",
        name="Per Hari",
        line=dict(color="blue", width=2, shape="spline", smoothing=1.3),
        marker=dict(color="darkblue"),
        text=values_harian,
        textposition="top center"
    ))
    fig_pengeluaran.update_layout(
        title=None,
        annotations=[
            dict(text="<b>Total Pengeluaran Harian</b>", x=0.5, y=1.15, xref="paper", yref="paper",
                 showarrow=False, font=dict(size=18, color="black")),
            dict(text=periode_text, x=0.5, y=1.07, xref="paper", yref="paper",
                 showarrow=False, font=dict(size=14, color="gray"))
        ],
        margin=dict(l=40, r=40, t=100, b=40),
        height=400,
        xaxis_title="Tanggal",
        yaxis_title="Total Pengeluaran (Rp)",
        yaxis=dict(tickformat=",")
    )
    grafik_pengeluaran = plot(fig_pengeluaran, output_type="div", include_plotlyjs="cdn", config=plotly_config)

    # Grafik per akun
    fig_per_akun = go.Figure()
    akun_map = {}
    for row in per_akun_harian:
        akun = row["category__account__name"]
        tanggal = row["tanggal"].strftime("%d/%m")
        total = row["total"]
        akun_map.setdefault(akun, {"x": [], "y": []})
        akun_map[akun]["x"].append(tanggal)
        akun_map[akun]["y"].append(total)

    for akun, series in akun_map.items():
        fig_per_akun.add_trace(go.Scatter(
            x=series["x"], y=series["y"], mode="lines+markers", name=akun
        ))

    fig_per_akun.update_layout(
        title=dict(text=f"📈 Total Pengeluaran Per Akun<br><span style='font-size:14px; color:gray'>{periode_text}</span>", x=0.5),
        xaxis_title="Tanggal",
        yaxis_title="Total Pengeluaran (Rp)",
        yaxis=dict(tickformat=","),
        height=400
    )
    grafik_per_akun = plot(fig_per_akun, output_type="div", include_plotlyjs=False)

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
            "grafik_per_akun": grafik_per_akun,
            "start_date": start_date_obj.strftime("%Y-%m-%d"),
            "end_date": end_date_obj.strftime("%Y-%m-%d"),
            "periode_text": periode_text,
            "grafik_pengeluaran": grafik_pengeluaran,
        }
    )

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

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = f"Dataset Pengeluaran {year_int if year_int else ''}"

    # Header identitas
    headers_top = ["Akun", "Deskripsi", "Kategori"]
    for i, h in enumerate(headers_top, start=1):
        ws.merge_cells(start_row=1, start_column=i, end_row=2, end_column=i)
        ws.cell(row=1, column=i).value = h

    col_index = len(headers_top) + 1

    # Header bulan
    for _, label in months:
        ws.merge_cells(start_row=1, start_column=col_index, end_row=1, end_column=col_index)
        ws.cell(row=1, column=col_index).value = label
        ws.cell(row=2, column=col_index).value = "Amount"
        col_index += 1

    # Grand total
    ws.merge_cells(start_row=1, start_column=col_index, end_row=1, end_column=col_index)
    ws.cell(row=1, column=col_index).value = "Grand Total"
    ws.cell(row=2, column=col_index).value = "Amount"

    # === ISI DATASET ===
    row_index = 3
    for row in dataset:
        ws.cell(row=row_index, column=1).value = row["akun"]
        ws.cell(row=row_index, column=2).value = row["deskripsi"]
        ws.cell(row=row_index, column=3).value = row["kategori"]

        col_index = 4
        for bulan, _ in months:
            ws.cell(row=row_index, column=col_index).value = row["bulan"][bulan]["amount"]
            col_index += 1

        ws.cell(row=row_index, column=col_index).value = row["grand"]["amount"]
        row_index += 1

    # Response
    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    filename = f"dataset_pengeluaran_{year_int if year_int else ''}.xlsx"
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    wb.save(response)
    return response


def laporan_pengeluaran_export(request):
    start_date = request.GET.get("start_date")
    end_date = request.GET.get("end_date")

    data = laporan_services.get_pengeluaran_ringkasan(start_date, end_date)
    harian, start_date_obj, end_date_obj = laporan_services.get_pengeluaran_harian(start_date, end_date)

    # Judul periode
    judul = f"📈 Total Pengeluaran Periode {start_date_obj.strftime('%d %B %Y')} - {end_date_obj.strftime('%d %B %Y')}"

    # Buat workbook
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Pengeluaran"

    # Tulis judul
    ws.merge_cells("A1:D1")
    cell = ws["A1"]
    cell.value = judul
    cell.font = Font(size=14, bold=True)
    cell.alignment = Alignment(horizontal="center")

    # Header tabel
    headers = ["Akun", "Deskripsi", "Kategori", "Catatan", "Total"]
    ws.append(headers)

    # Data
    for p in data:
        ws.append([
            p["category__account__name"],
            p["category__account__description"],
            p["category__name"],
            p.get("note", ""),
            p["total"]
        ])

    # Response
    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    filename = f"pengeluaran_{start_date_obj.strftime('%Y%m%d')}_{end_date_obj.strftime('%Y%m%d')}.xlsx"
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    wb.save(response)
    return response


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

    # --- Top 10 Barang ---
    top10 = laporan_services.get_top10_barang(start_date_obj, end_date_obj)
    labels_top10 = [d["produk__nama_produk"] for d in top10]
    data_masuk = [d["total_masuk"] for d in top10]
    data_keluar = [d["total_keluar"] for d in top10]

    periode_text = f"{start_date_obj.strftime('%d %B %Y')} s/d {end_date_obj.strftime('%d %B %Y')}"

    plotly_config = {
        "displaylogo": False,
        "modeBarButtonsToRemove": [
            "select2d","lasso2d","hoverCompareCartesian","hoverClosestCartesian",
            "toggleSpikelines","autoScale2d","resetScale2d"
        ],
        "toImageButtonOptions": {
            "format":"png","filename":"grafik_stok","height":600,"width":1000,"scale":2
        }
    }

    # Grafik Top 10 Barang (grouped bar)
    fig_top10 = go.Figure()
    # Bar Masuk
    fig_top10.add_trace(go.Bar(
        x=labels_top10, y=data_masuk,
        name="Masuk",
        marker=dict(color="cornflowerblue"),
        text=data_masuk,                # tampilkan nilai
        textposition="outside"          # posisi angka di luar batang
    ))

    # Bar Keluar
    fig_top10.add_trace(go.Bar(
        x=labels_top10, y=data_keluar,
        name="Keluar",
        marker=dict(color="crimson"),
        text=data_keluar,
        textposition="outside"
    ))

    fig_top10.update_layout(
        barmode="group",  # grouped bar
        title=None,
        annotations=[
            dict(text="<b>Top 10 Barang dengan Pergerakan Tertinggi</b>",
                x=0.5, y=1.15, xref="paper", yref="paper",
                showarrow=False, font=dict(size=18, color="black")),
            dict(text=periode_text,
                x=0.5, y=1.08, xref="paper", yref="paper",
                showarrow=False, font=dict(size=14, color="gray"))
        ],
        margin=dict(l=40, r=40, t=100, b=40),
        height=500,
        xaxis_title="Produk",
        yaxis_title="Jumlah",
        yaxis=dict(tickformat=",")  # angka dengan pemisah ribuan
    )

    grafik_top10 = plot(fig_top10, output_type="div", include_plotlyjs="cdn", config=plotly_config)

    # grafik top 10 rusak
    top10_rusak = laporan_services.get_top10_rusak(start_date_obj, end_date_obj)
    labels_rusak = [d["produk__nama_produk"] for d in top10_rusak]
    data_rusak = [d["total_rusak"] for d in top10_rusak]

    fig_rusak = go.Figure()
    fig_rusak.add_trace(go.Bar(
        x=labels_rusak, y=data_rusak,
        name="Rusak",
        marker=dict(color="darkslategrey"),
        text=data_rusak,
        textposition="outside"
    ))
    fig_rusak.update_layout(
        title="Top 10 Produk Rusak",
        margin=dict(l=40, r=40, t=100, b=40),
        height=500,
        xaxis_title="Produk",
        yaxis_title="Jumlah",
        yaxis=dict(tickformat=",")
    )
    grafik_rusak = plot(fig_rusak, output_type="div", include_plotlyjs="cdn", config=plotly_config)

    # grafik top 10 kantor

    top10_kantor = laporan_services.get_top10_kantor(start_date_obj, end_date_obj)
    labels_kantor = [d["produk__nama_produk"] for d in top10_kantor]
    data_kantor = [d["total_kantor"] for d in top10_kantor]

    fig_kantor = go.Figure()
    fig_kantor.add_trace(go.Bar(
        x=labels_kantor, y=data_kantor,
        name="Kantor",
        marker=dict(color="olivedrab"),
        text=data_kantor,
        textposition="outside"
    ))
    fig_kantor.update_layout(
        title="Top 10 Produk Kantor",
        margin=dict(l=40, r=40, t=100, b=40),
        height=500,
        xaxis_title="Produk",
        yaxis_title="Jumlah",
        yaxis=dict(tickformat=",")
    )
    grafik_kantor = plot(fig_kantor, output_type="div", include_plotlyjs="cdn", config=plotly_config)

    # grafik top 10 return
    top10_return = laporan_services.get_top10_return(start_date_obj, end_date_obj)
    labels_return = [d["produk__nama_produk"] for d in top10_return]
    data_return = [d["total_return"] for d in top10_return]

    fig_return = go.Figure()
    fig_return.add_trace(go.Bar(
        x=labels_return, y=data_return,
        name="Return",
        marker=dict(color="forestgreen"),
        text=data_return,
        textposition="outside"
    ))
    fig_return.update_layout(
        title="Top 10 Produk Return",
        margin=dict(l=40, r=40, t=100, b=40),
        height=500,
        xaxis_title="Produk",
        yaxis_title="Jumlah",
        yaxis=dict(tickformat=",")
    )
    grafik_return = plot(fig_return, output_type="div", include_plotlyjs="cdn", config=plotly_config)

    return render(
        request,
        "laporan/stok.html",
        {
            "grafik_top10": grafik_top10,
            "grafik_rusak": grafik_rusak,
            "grafik_kantor": grafik_kantor,
            "grafik_return": grafik_return,
            "start_date": start_date,
            "end_date": end_date,
            "periode_text": periode_text,
        }
    )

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

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = f"Dataset Stok {year_int}"

    # Header identitas
    ws.merge_cells(start_row=1, start_column=1, end_row=2, end_column=1)
    ws.cell(row=1, column=1).value = "Nama Produk"

    col_index = 2

    # Header bulan
    for _, label in months:
        ws.merge_cells(start_row=1, start_column=col_index, end_row=1, end_column=col_index+6)
        ws.cell(row=1, column=col_index).value = label

        ws.cell(row=2, column=col_index).value = "Awal"
        ws.cell(row=2, column=col_index+1).value = "Masuk"
        ws.cell(row=2, column=col_index+2).value = "Keluar"
        ws.cell(row=2, column=col_index+3).value = "Rusak"
        ws.cell(row=2, column=col_index+4).value = "Kantor"
        ws.cell(row=2, column=col_index+5).value = "Return"
        ws.cell(row=2, column=col_index+6).value = "Akhir"

        col_index += 7

    # === ISI DATASET ===
    row_index = 3
    for row in dataset:
        ws.cell(row=row_index, column=1).value = row["nama_produk"]

        col_index = 2
        for bulan, _ in months:
            bulan_data = row["bulan"][bulan]
            ws.cell(row=row_index, column=col_index).value = bulan_data["awal"]
            ws.cell(row=row_index, column=col_index+1).value = bulan_data["masuk"]
            ws.cell(row=row_index, column=col_index+2).value = bulan_data["keluar"]
            ws.cell(row=row_index, column=col_index+3).value = bulan_data["rusak"]
            ws.cell(row=row_index, column=col_index+4).value = bulan_data["kantor"]
            ws.cell(row=row_index, column=col_index+5).value = bulan_data["return"]         
            ws.cell(row=row_index, column=col_index+6).value = bulan_data["akhir"]
            col_index += 7

        row_index += 1

    # Response
    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    filename = f"dataset_stok_{year_int}.xlsx"
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    wb.save(response)
    return response


# -------------------------------
# Gizi
# -------------------------------
@login_required
def laporan_gizi_view(request):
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
    start_date_str = request.GET.get("start_date")
    end_date_str = request.GET.get("end_date")

    today = timezone.now()

    if start_date_str and end_date_str:
        try:
            start_date = timezone.make_aware(datetime.strptime(start_date_str, "%Y-%m-%d"))
            end_date = timezone.make_aware(datetime.strptime(end_date_str, "%Y-%m-%d"))
        except ValueError:
            start_date = today.replace(day=1)
            end_date = today
    else:
        start_date = today.replace(day=1)
        end_date = today

    ringkasan_jenis = laporan_services.get_ringkasan_sampah_per_jenis(start_date, end_date)
    top_produk = laporan_services.get_top10_produk_sampah(start_date, end_date)
    top_member = laporan_services.get_top10_member_sampah(start_date, end_date)

    # Pie chart ringkasan jenis
    if ringkasan_jenis:
        labels_jenis = [item["jenis_sampah"].title() for item in ringkasan_jenis]
        values_jenis = [item["total_volume"] for item in ringkasan_jenis]
        fig_ringkasan = go.Figure(data=[go.Pie(
            labels=labels_jenis,
            values=values_jenis,
            textinfo="label+percent+value",
            hoverinfo="label+value+percent",
            marker=dict(colors=[
                'rgba(255, 99, 132, 0.7)',
                'rgba(54, 162, 235, 0.7)',
                'rgba(255, 205, 86, 0.7)',
                'rgba(75, 192, 192, 0.7)',
                'rgba(153, 102, 255, 0.7)'
            ])
        )])
        fig_ringkasan.update_layout(
            title=dict(text="Komposisi Sampah per Jenis", x=0.5, font=dict(size=16, color="black")),
            legend=dict(orientation="h", y=-0.2),
            margin=dict(t=60, b=40)
        )
        grafik_ringkasan = plot(fig_ringkasan, output_type="div", include_plotlyjs="cdn")
    else:
        grafik_ringkasan = None

    # Bar chart produk
    colors = [
        'rgba(255, 99, 132, 0.7)',
        'rgba(54, 162, 235, 0.7)',
        'rgba(255, 205, 86, 0.7)',
        'rgba(75, 192, 192, 0.7)',
        'rgba(153, 102, 255, 0.7)',
        'rgba(255, 159, 64, 0.7)',
        'rgba(199, 199, 199, 0.7)',
        'rgba(255, 99, 71, 0.7)',
        'rgba(0, 128, 0, 0.7)',
        'rgba(0, 0, 128, 0.7)',
    ]

    fig_produk = go.Figure()

    produk_names = [p["nama_produk"] for p in top_produk]
    produk_volumes = [p["volume_sampah"] for p in top_produk]

    fig_produk.add_trace(go.Bar(
        x=produk_names,
        y=produk_volumes,
        text=produk_volumes,
        textposition="outside",
        marker=dict(color=[
            'rgba(255, 99, 132, 0.7)',
            'rgba(54, 162, 235, 0.7)',
            'rgba(255, 205, 86, 0.7)',
            'rgba(75, 192, 192, 0.7)',
            'rgba(153, 102, 255, 0.7)',
            'rgba(255, 159, 64, 0.7)',
            'rgba(199, 199, 199, 0.7)',
            'rgba(255, 99, 71, 0.7)',
            'rgba(0, 128, 0, 0.7)',
            'rgba(0, 0, 128, 0.7)',
        ][:len(produk_names)])
    ))

    fig_produk.update_layout(
        title=dict(text="Top 10 Produk Penyumbang Sampah", x=0.5, font=dict(size=16)),
        xaxis_title="Produk",
        yaxis_title="Volume Sampah",
        yaxis=dict(tickformat=","),
        margin=dict(t=60, b=40),
        height=500
    )

    grafik_produk = plot(fig_produk, output_type="div", include_plotlyjs=False)

    # Bar chart member
    fig_member = go.Figure()

    member_names = [m["nama_member"] for m in top_member]
    member_volumes = [m["total_sampah"] for m in top_member]

    fig_member.add_trace(go.Bar(
        x=member_names,
        y=member_volumes,
        text=member_volumes,
        textposition="outside",
        marker=dict(color="gold")
    ))

    fig_member.update_layout(
        title=dict(text="Top 10 Member Penyumbang Sampah", x=0.5, font=dict(size=16)),
        xaxis_title="Member",
        yaxis_title="Total Sampah",
        yaxis=dict(tickformat=","),
        margin=dict(t=60, b=40),
        height=500
    )
    grafik_member = plot(fig_member, output_type="div", include_plotlyjs=False)

    return render(request, "laporan/sampah.html", {
        "grafik_ringkasan": grafik_ringkasan,
        "ringkasan_jenis": ringkasan_jenis,
        "grafik_produk": grafik_produk,
        "grafik_member": grafik_member,
        "start_date": start_date,
        "end_date": end_date,
    })

# Export ke excel untuk laporan member
def export_transaksi_excel(request, start_date, end_date):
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

    # --- Line Chart per Tipe ---
    fig_tipe = go.Figure()
    tipe_list = set(d["kode_member__tipe"] for d in data_tipe)
    for tipe in tipe_list:
        data = [d for d in data_tipe if d["kode_member__tipe"] == tipe]
        fig_tipe.add_trace(go.Scatter(
            x=[d["tgl"].strftime("%Y-%m-%d") for d in data],  # ✅ konversi ke string tanggal
            y=[d["jumlah_transaksi"] for d in data],
            mode="lines+markers",
            line_shape="spline",
            name=f"Tipe {tipe}"
        ))

    fig_tipe.update_layout(
        title=dict(
            text=f"📈 Jumlah Transaksi per Tipe Member ({periode_label})",  # ✅ f-string
            x=0.5  # ✅ center judul
        ),
        xaxis_title="Tanggal",
        yaxis_title="Jumlah Transaksi (Rp)"
    )

    grafik_tipe = plot(fig_tipe, output_type="div", include_plotlyjs=False)

    # --- Line Chart per Ranting ---
    fig_ranting = go.Figure()
    ranting_list = set(d["kode_member__ranting"] for d in data_ranting)
    for ranting in ranting_list:
        data = [d for d in data_ranting if d["kode_member__ranting"] == ranting]
        fig_ranting.add_trace(go.Scatter(
            x=[d["tgl"].strftime("%Y-%m-%d") for d in data],  # ✅ konversi ke string tanggal
            y=[d["jumlah_transaksi"] for d in data],
            mode="lines+markers",
            line_shape="spline",
            name=f"Ranting {ranting}"
        ))
    fig_ranting.update_layout(
        title=dict(
            text=f"📊 Jumlah Transaksi per Ranting Member ({periode_label})",
            x=0.5  # center judul
        ),
        xaxis_title="Tanggal",
        yaxis_title="Jumlah Transaksi (Rp)"
    )
    grafik_ranting = plot(fig_ranting, output_type="div", include_plotlyjs=False)

    return render(request, "laporan/member.html", {
        "ringkasan": ringkasan,
        "grafik_tipe": grafik_tipe,
        "grafik_ranting": grafik_ranting,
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
    ringkasan_tipe = laporan_services.get_ringkasan_member_tipe(start_date, end_date)
    ringkasan_ranting = laporan_services.get_ringkasan_member_ranting(start_date, end_date)
    
    # pivot otomatis transaksi luar per tipe
    tipe_choices = dict(TransaksiLuarPenjualan.TIPE_CHOICES) # dict {"serviceac": "Service AC"} dll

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
    print("DEBUG qs:", list(qs))

    for m in data:
        m_id = m.get("id_member")
        print("DEBUG data keys:", m.keys())
        print("DEBUG id_member:", m_id)
        print("DEBUG transaksi luar:", transaksi_luar_member.get(m_id))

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

    # workbook tetap dibuat, tapi kalau dataset kosong → file kosong
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = f"Dataset Member {year_int if year_int else ''}"

    # header identitas
    headers_top = ["Kode", "Nama", "Influencer", "Tipe", "Ranting"]
    for i, h in enumerate(headers_top, start=1):
        ws.merge_cells(start_row=1, start_column=i, end_row=2, end_column=i)
        ws.cell(row=1, column=i).value = h

    # header bulan sesuai filter
    col_index = len(headers_top) + 1
    for _, label in months:
        ws.merge_cells(start_row=1, start_column=col_index, end_row=1, end_column=col_index+3)
        ws.cell(row=1, column=col_index).value = label
        ws.cell(row=2, column=col_index).value = "Qty"
        ws.cell(row=2, column=col_index+1).value = "Belanja"
        ws.cell(row=2, column=col_index+2).value = "Kontribusi"
        ws.cell(row=2, column=col_index+3).value = "Luar"
        col_index += 4

    # grand total
    ws.merge_cells(start_row=1, start_column=col_index, end_row=1, end_column=col_index+3)
    ws.cell(row=1, column=col_index).value = "Grand Total"
    ws.cell(row=2, column=col_index).value = "Qty"
    ws.cell(row=2, column=col_index+1).value = "Belanja"
    ws.cell(row=2, column=col_index+2).value = "Kontribusi"
    ws.cell(row=2, column=col_index+3).value = "Luar"

    # isi dataset kalau ada
    row_index = 3
    for row in dataset:
        ws.cell(row=row_index, column=1).value = row["kode_member"]
        ws.cell(row=row_index, column=2).value = row["nama"]
        ws.cell(row=row_index, column=3).value = row["influencer"]
        ws.cell(row=row_index, column=4).value = row["tipe"]
        ws.cell(row=row_index, column=5).value = row["ranting"]

        col_index = 6
        for bulan, _ in months:
            bulan_data = row["bulan"][bulan]
            ws.cell(row=row_index, column=col_index).value = bulan_data["qty"]
            ws.cell(row=row_index, column=col_index+1).value = bulan_data["belanja"]
            ws.cell(row=row_index, column=col_index+2).value = bulan_data["kontribusi"]
            ws.cell(row=row_index, column=col_index+3).value = bulan_data["luar"]
            col_index += 4

        ws.cell(row=row_index, column=col_index).value = row["grand"]["qty"]
        ws.cell(row=row_index, column=col_index+1).value = row["grand"]["belanja"]
        ws.cell(row=row_index, column=col_index+2).value = row["grand"]["kontribusi"]
        ws.cell(row=row_index, column=col_index+3).value = row["grand"]["luar"]

        row_index += 1

    # response
    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    filename = f"dataset_member_{year_int if year_int else 'filtered'}.xlsx"
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    wb.save(response)
    return response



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

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = f"Dataset Member Kategori Produk {year}"

    # Header identitas
    headers_top = ["Kode", "Nama", "Influencer", "Tipe", "Ranting"]
    for i, h in enumerate(headers_top, start=1):
        ws.merge_cells(start_row=1, start_column=i, end_row=2, end_column=i)
        ws.cell(row=1, column=i).value = h

    col_index = len(headers_top) + 1

    # Header kategori produk
    for kat in kategori_list:
        ws.merge_cells(start_row=1, start_column=col_index, end_row=1, end_column=col_index+2)
        ws.cell(row=1, column=col_index).value = kat

        ws.cell(row=2, column=col_index).value = "Qty"
        ws.cell(row=2, column=col_index+1).value = "Belanja"
        ws.cell(row=2, column=col_index+2).value = "Kontribusi"

        col_index += 3

    # Grand total
    ws.merge_cells(start_row=1, start_column=col_index, end_row=1, end_column=col_index+2)
    ws.cell(row=1, column=col_index).value = "Grand Total"
    ws.cell(row=2, column=col_index).value = "Qty"
    ws.cell(row=2, column=col_index+1).value = "Belanja"
    ws.cell(row=2, column=col_index+2).value = "Kontribusi"

    # === ISI DATASET ===
    row_index = 3
    for row in dataset:
        # identitas member
        ws.cell(row=row_index, column=1).value = row["kode_member"]
        ws.cell(row=row_index, column=2).value = row["nama"]
        ws.cell(row=row_index, column=3).value = row["influencer"]
        ws.cell(row=row_index, column=4).value = row["tipe"]
        ws.cell(row=row_index, column=5).value = row["ranting"]

        col_index = 6
        for kat in kategori_list:
            kat_data = row["kategori"][kat]
            ws.cell(row=row_index, column=col_index).value = kat_data["qty"]
            ws.cell(row=row_index, column=col_index+1).value = kat_data["belanja"]
            ws.cell(row=row_index, column=col_index+2).value = kat_data["kontribusi"]
            col_index += 3

        # grand total
        ws.cell(row=row_index, column=col_index).value = row["grand"]["qty"]
        ws.cell(row=row_index, column=col_index+1).value = row["grand"]["belanja"]
        ws.cell(row=row_index, column=col_index+2).value = row["grand"]["kontribusi"]

        row_index += 1

    # Response
    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    filename = f"dataset_member_kategori_produk_{year}.xlsx"
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    wb.save(response)
    return response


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
            return HttpResponseBadRequest("Format 'bulan' harus 'YYYY-MM' atau 'MM'.")
    else:
        # Format "MM" + optional tahun
        try:
            bulan = int(raw_bulan)
        except ValueError:
            return HttpResponseBadRequest("Parameter 'bulan' harus angka atau 'YYYY-MM'.")

        # Parse tahun jika ada dan valid
        if raw_tahun and raw_tahun.lower() != "none":
            try:
                tahun = int(raw_tahun)
            except ValueError:
                return HttpResponseBadRequest("Parameter 'tahun' harus angka.")

    # Fallback ke sekarang kalau tahun masih None
    if tahun is None:
        today = date.today()
        tahun = today.year

    # Validasi rentang
    if not (1 <= bulan <= 12):
        return HttpResponseBadRequest("Parameter 'bulan' harus antara 1–12.")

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

    # Generate excel (helper kamu)
    return export_member_excel(data, bulan_str, tahun_str, start_date, end_date)

def export_member_excel(data, bulan_str, tahun_str, start_date, end_date):
    df = pd.DataFrame(data)

    response = HttpResponse(content_type="application/vnd.ms-excel")
    filename = f"laporan_member_{start_date}_{end_date}.xlsx"
    response["Content-Disposition"] = f"attachment; filename={filename}"

    with pd.ExcelWriter(response, engine="openpyxl") as writer:
        df.to_excel(writer, sheet_name="Laporan", index=False, startrow=2)
        ws = writer.sheets["Laporan"]

        judul = f"Laporan Penjualan Member {bulan_str} {tahun_str}"
        end_col = max(1, len(df.columns))  # aman meski df kosong
        ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=end_col)

        cell = ws.cell(row=1, column=1)
        cell.value = judul
        cell.font = cell.font.copy(bold=True, size=14)
        cell.alignment = cell.alignment.copy(horizontal="center")

    return response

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
        .values("transaksi__tanggal", "produk__nama_produk", "jumlah", "harga_satuan")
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

    # --- Line chart transaksi per hari ---
    transaksi_per_hari = (qs_transaksi
        .annotate(hari=TruncDay("tanggal"))
        .values("hari")
        .annotate(total=Sum("total_harga"))
        .order_by("hari"))

    all_days = pd.date_range(start=start_date, end=end_date, freq="D")
    df_all = pd.DataFrame({"hari": all_days, "total": 0})

    df_chart = pd.DataFrame(list(transaksi_per_hari))
    if not df_chart.empty and "hari" in df_chart.columns:
        df_chart["hari"] = pd.to_datetime(df_chart["hari"]).dt.tz_localize(None)
    else:
        df_chart = pd.DataFrame(columns=["hari", "total"])

    df_chart = pd.concat([df_all, df_chart]).groupby("hari", as_index=False).sum()

    if not df_chart.empty:
        fig = px.line(
            df_chart,
            x="hari",
            y="total",
            markers=True,
            title=f"Jumlah Transaksi per Hari ({bulan_filter})",
            line_shape="spline"
        )
        grafik_html = mark_safe(fig.to_html(full_html=False))
    else:
        grafik_html = "<p>Tidak ada transaksi di bulan ini.</p>"

    # --- Heatmap kalender ---
    tanggal_transaksi = [t.date() for t in qs_transaksi.values_list("tanggal", flat=True)]
    tanggal_set = {t.strftime("%Y-%m-%d") for t in tanggal_transaksi}
    cal = calendar.monthcalendar(tahun, bulan)
    tanggal_dict = {t.day: True for t in tanggal_transaksi}

    context = {
        "member": member,
        "prev_bulan": prev_bulan,
        "next_bulan": next_bulan,
        "grafik_html": grafik_html,
        "tanggal_set": tanggal_set,
        "cal": cal,
        "tanggal_dict": tanggal_dict,
        "tahun": tahun,
        "bulan": bulan,
        "transaksi_list": transaksi_list,
        "jumlah_transaksi": jumlah_transaksi,
        "total_transaksi": total_transaksi,
        "total_qty": total_qty,
        "bulan_filter": bulan_filter,
    }
    return render(request, "laporan/member_detail.html", context)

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


    # --- Line Chart: Total Penjualan (Harga Jual) per Hari ---

    fig_jual = go.Figure()
    fig_jual.add_trace(go.Scatter(
        x=[d["transaksi__tanggal__date"].strftime("%Y-%m-%d") for d in data_jual],
        y=[d["total"] for d in data_jual],
        mode="lines+markers",
        line_shape="spline",
        name="Total Penjualan (Harga Jual)"
    ))
    fig_jual.update_layout(
        title=dict(text=f"📈 Total Penjualan Produk ({start_date.strftime('%B %Y')})", x=0.5),
        xaxis_title="Tanggal",
        yaxis_title="Total Penjualan (Rp)"
    )
    grafik_jual = plot(fig_jual, output_type="div", include_plotlyjs=False)

    # --- Line Chart: Qty Produk Terjual per Hari ---
    data_qty = (qs.values("transaksi__tanggal__date")
                  .annotate(total=Sum("jumlah"))
                  .order_by("transaksi__tanggal__date"))

    fig_qty = go.Figure()
    fig_qty.add_trace(go.Scatter(
        x=[d["transaksi__tanggal__date"].strftime("%Y-%m-%d") for d in data_qty],
        y=[d["total"] for d in data_qty],
        mode="lines+markers",
        line_shape="spline",
        name="Qty Produk Terjual"
    ))
    fig_qty.update_layout(
        title=dict(text=f"📊 Qty Produk Terjual ({start_date.strftime('%B %Y')})", x=0.5),
        xaxis_title="Tanggal",
        yaxis_title="Jumlah Produk"
    )
    grafik_qty = plot(fig_qty, output_type="div", include_plotlyjs=False)

    return render(request, "laporan/produk.html", {
        "ringkasan": ringkasan,
        "grafik_jual": grafik_jual,
        "grafik_qty": grafik_qty,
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
    ringkasan_kategori = laporan_services.get_ringkasan_produk_kategori(start_date, end_date)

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
        .annotate(total_jumlah=Sum("jumlah"), total_subtotal=Sum(F("harga_satuan") * F("jumlah")))
        .order_by("transaksi__tanggal"))

    # Hitung jumlah transaksi & total penjualan produk
    jumlah_transaksi = qs_transaksi.count()
    total_transaksi = transaksi_list.aggregate(total=Sum("subtotal"))["total"] or 0
    total_qty = transaksi_list.aggregate(total=Sum("jumlah"))["total"] or 0

    # --- Line chart jumlah transaksi per hari ---
    transaksi_per_hari = (qs_transaksi
        .annotate(hari=TruncDay("transaksi__tanggal"))
        .values("hari")
        .annotate(total=Sum("subtotal"))
        .order_by("hari"))

    all_days = pd.date_range(start=start_date, end=end_date, freq="D")
    df_all = pd.DataFrame({"hari": all_days, "total": 0})

    df_chart = pd.DataFrame(list(transaksi_per_hari))
    if not df_chart.empty and "hari" in df_chart.columns:
        df_chart["hari"] = pd.to_datetime(df_chart["hari"]).dt.tz_localize(None)
    else:
        df_chart = pd.DataFrame(columns=["hari", "total"])

    df_chart = pd.concat([df_all, df_chart]).groupby("hari", as_index=False).sum()

    if not df_chart.empty:
        fig = px.line(
            df_chart,
            x="hari",
            y="total",
            markers=True,
            title=f"Jumlah Transaksi Produk per Hari ({bulan_filter})",
            line_shape="spline"
        )
        grafik_html = mark_safe(fig.to_html(full_html=False))
    else:
        grafik_html = "<p>Tidak ada transaksi di bulan ini.</p>"

    # --- Heatmap kalender ---
    tanggal_transaksi = [t.date() for t in qs_transaksi.values_list("transaksi__tanggal", flat=True)]
    tanggal_set = {t.strftime("%Y-%m-%d") for t in tanggal_transaksi}
    cal = calendar.monthcalendar(tahun, bulan)
    tanggal_dict = {t.day: True for t in tanggal_transaksi}

    context = {
        "produk": produk,
        "prev_bulan": prev_bulan,
        "next_bulan": next_bulan,
        "grafik_html": grafik_html,
        "tanggal_set": tanggal_set,
        "cal": cal,
        "tanggal_dict": tanggal_dict,
        "tahun": tahun,
        "bulan": bulan,
        "transaksi_list": transaksi_list,
        "jumlah_transaksi": jumlah_transaksi,
        "total_transaksi": total_transaksi,
        "total_qty": total_qty,
        "bulan_filter": bulan_filter,
    }
    return render(request, "laporan/produk_detail.html", context)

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

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = f"Dataset Produk Kategori {year_int}"

    # Header identitas
    ws.merge_cells(start_row=1, start_column=1, end_row=2, end_column=1)
    ws.cell(row=1, column=1).value = "Kategori Produk"

    col_index = 2

    # Header bulan
    for _, label in months:
        ws.merge_cells(start_row=1, start_column=col_index, end_row=1, end_column=col_index+2)
        ws.cell(row=1, column=col_index).value = label

        ws.cell(row=2, column=col_index).value = "Qty"
        ws.cell(row=2, column=col_index+1).value = "Jumlah"
        ws.cell(row=2, column=col_index+2).value = "Laba"

        col_index += 3

    # Grand total
    ws.merge_cells(start_row=1, start_column=col_index, end_row=1, end_column=col_index+2)
    ws.cell(row=1, column=col_index).value = "Grand Total"
    ws.cell(row=2, column=col_index).value = "Qty"
    ws.cell(row=2, column=col_index+1).value = "Jumlah"
    ws.cell(row=2, column=col_index+2).value = "Laba"

    # === ISI DATASET ===
    row_index = 3
    for row in dataset:
        ws.cell(row=row_index, column=1).value = row["kategori"]

        col_index = 2
        for bulan, _ in months:
            bulan_data = row["bulan"][bulan]
            ws.cell(row=row_index, column=col_index).value = bulan_data["qty"]
            ws.cell(row=row_index, column=col_index+1).value = bulan_data["jumlah"]
            ws.cell(row=row_index, column=col_index+2).value = bulan_data["laba"]
            col_index += 3

        ws.cell(row=row_index, column=col_index).value = row["grand"]["qty"]
        ws.cell(row=row_index, column=col_index+1).value = row["grand"]["jumlah"]
        ws.cell(row=row_index, column=col_index+2).value = row["grand"]["laba"]

        row_index += 1

    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    filename = f"dataset_produk_kategori_{year_int}.xlsx"
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    wb.save(response)
    return response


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

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = f"Dataset Produk Nama {year_int}"

    # Header identitas
    ws.merge_cells(start_row=1, start_column=1, end_row=2, end_column=1)
    ws.cell(row=1, column=1).value = "Nama Produk"

    col_index = 2

    # Header bulan
    for _, label in months:
        ws.merge_cells(start_row=1, start_column=col_index, end_row=1, end_column=col_index+2)
        ws.cell(row=1, column=col_index).value = label

        ws.cell(row=2, column=col_index).value = "Qty"
        ws.cell(row=2, column=col_index+1).value = "Jumlah"
        ws.cell(row=2, column=col_index+2).value = "Laba"

        col_index += 3

    # Grand total
    ws.merge_cells(start_row=1, start_column=col_index, end_row=1, end_column=col_index+2)
    ws.cell(row=1, column=col_index).value = "Grand Total"
    ws.cell(row=2, column=col_index).value = "Qty"
    ws.cell(row=2, column=col_index+1).value = "Jumlah"
    ws.cell(row=2, column=col_index+2).value = "Laba"

    # === ISI DATASET ===
    row_index = 3
    for row in dataset:
        ws.cell(row=row_index, column=1).value = row["nama_produk"]

        col_index = 2
        for bulan, _ in months:
            bulan_data = row["bulan"][bulan]
            ws.cell(row=row_index, column=col_index).value = bulan_data["qty"]
            ws.cell(row=row_index, column=col_index+1).value = bulan_data["jumlah"]
            ws.cell(row=row_index, column=col_index+2).value = bulan_data["laba"]
            col_index += 3

        ws.cell(row=row_index, column=col_index).value = row["grand"]["qty"]
        ws.cell(row=row_index, column=col_index+1).value = row["grand"]["jumlah"]
        ws.cell(row=row_index, column=col_index+2).value = row["grand"]["laba"]

        row_index += 1

    # Response
    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    filename = f"dataset_produk_nama_{year_int}.xlsx"
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    wb.save(response)
    return response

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

    fig_total = go.Figure()
    fig_total.add_trace(go.Scatter(
        x=[d["hari"].strftime("%Y-%m-%d") for d in df_total if d["hari"]],
        y=[d["total"] for d in df_total],
        mode="lines+markers",
        line_shape="spline",
        name="Total Pembelian"
    ))
    fig_total.update_layout(
        title=dict(text=f"📈 Pembelian Berdasarkan Total Transaksi ({start_date.strftime('%B %Y')})", x=0.5),
        xaxis_title="Tanggal",
        yaxis_title="Total Pembelian (Rp)"
    )
    grafik_total_html = plot(fig_total, output_type="div", include_plotlyjs=False)

    # Grafik qty terbeli
    data_qty = laporan_services.get_linechart_supplier_qty(start_date, end_date)  # list of dict
    fig_qty = go.Figure()
    fig_qty.add_trace(go.Scatter(
        x=[d["hari"].strftime("%Y-%m-%d") for d in data_qty if d.get("hari")],
        y=[d["qty"] or 0 for d in data_qty],
        mode="lines+markers",
        line_shape="spline",
        name="Qty Terbeli"
    ))
    fig_qty.update_layout(
        title=dict(text=f"📊 Pembelian Berdasarkan Qty ({start_date.strftime('%B %Y')})", x=0.5),
        xaxis_title="Tanggal",
        yaxis_title="Qty"
    )
    grafik_qty_html = plot(fig_qty, output_type="div", include_plotlyjs=False)

    return render(request, "laporan/supplier.html", {
        "ringkasan": ringkasan,
        "grafik_total_html": grafik_total_html,
        "grafik_qty_html": grafik_qty_html,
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
    ).filter(Q(status="SUKSES") | Q(status__isnull=True) | Q(status="")).exclude(status="VOID").count()

    total_produk_keseluruhan = (
        DetailPembelian.objects
        .filter(
            pembelian__tanggal__gte=start_date,
            pembelian__tanggal__lte=end_date
        )
        .filter(Q(pembelian__status="SUKSES") | Q(pembelian__status__isnull=True) | Q(pembelian__status=""))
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
    ).filter(Q(pembelian__status="SUKSES") | Q(pembelian__status__isnull=True) | Q(pembelian__status="")).exclude(pembelian__status="VOID")

    # Ambil detail transaksi supplier
    transaksi_list = (qs_transaksi
        .values("pembelian__tanggal", "nama_produk", "qty", "harga_beli")
        .annotate(subtotal=F("harga_beli") * F("qty"))
        .order_by("pembelian__tanggal"))

    # Hitung jumlah transaksi, total pembelian supplier, dan total qty
    jumlah_transaksi = qs_transaksi.values("pembelian_id").distinct().count()
    total_transaksi = transaksi_list.aggregate(total=Sum("total"))["total"] or 0
    total_qty = qs_transaksi.aggregate(total_qty=Sum("qty"))["total_qty"] or 0

    # --- Line chart total pembelian per hari ---
    transaksi_per_hari = (qs_transaksi
        .annotate(hari=TruncDay("pembelian__tanggal"))
        .values("hari")
        .annotate(total=Sum("total"))
        .order_by("hari"))

    all_days = pd.date_range(start=start_date, end=end_date, freq="D")
    df_all = pd.DataFrame({"hari": all_days, "total": 0})

    df_chart = pd.DataFrame(list(transaksi_per_hari))
    if not df_chart.empty and "hari" in df_chart.columns:
        df_chart["hari"] = pd.to_datetime(df_chart["hari"]).dt.tz_localize(None)
    else:
        df_chart = pd.DataFrame(columns=["hari", "total"])

    df_chart = pd.concat([df_all, df_chart]).groupby("hari", as_index=False).sum()

    if not df_chart.empty:
        fig = px.line(
            df_chart,
            x="hari",
            y="total",
            markers=True,
            title=f"Total Pembelian Supplier per Hari ({bulan_filter})",
            line_shape="spline"
        )
        grafik_html = mark_safe(fig.to_html(full_html=False))
    else:
        grafik_html = "<p>Tidak ada transaksi di bulan ini.</p>"

    # --- Heatmap kalender ---
    tanggal_transaksi = list(qs_transaksi.values_list("pembelian__tanggal", flat=True))
    tanggal_set = {t.strftime("%Y-%m-%d") for t in tanggal_transaksi}
    cal = calendar.monthcalendar(tahun, bulan)
    tanggal_dict = {t.day: True for t in tanggal_transaksi}

    context = {
        "supplier": supplier,
        "prev_bulan": prev_bulan,
        "next_bulan": next_bulan,
        "grafik_html": grafik_html,
        "tanggal_set": tanggal_set,
        "cal": cal,
        "tanggal_dict": tanggal_dict,
        "tahun": tahun,
        "bulan": bulan,
        "transaksi_list": transaksi_list,
        "jumlah_transaksi": jumlah_transaksi,
        "total_transaksi": total_transaksi,
        "total_qty": total_qty,
        "bulan_filter": bulan_filter,
    }
    return render(request, "laporan/supplier_detail.html", context)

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
        "supplier_list": Supplier.objects.values_list("nama_supplier", flat=True).distinct(),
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

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = f"Dataset Supplier {year_int}"

    # Header identitas
    headers_top = ["Nama Supplier", "Alamat", "No HP"]
    for i, h in enumerate(headers_top, start=1):
        ws.merge_cells(start_row=1, start_column=i, end_row=2, end_column=i)
        ws.cell(row=1, column=i).value = h

    col_index = len(headers_top) + 1

    # Header bulan
    for _, label in months:
        ws.merge_cells(start_row=1, start_column=col_index, end_row=1, end_column=col_index+1)
        ws.cell(row=1, column=col_index).value = label

        ws.cell(row=2, column=col_index).value = "Qty"
        ws.cell(row=2, column=col_index+1).value = "Jumlah"

        col_index += 2

    # Grand total
    ws.merge_cells(start_row=1, start_column=col_index, end_row=1, end_column=col_index+1)
    ws.cell(row=1, column=col_index).value = "Grand Total"
    ws.cell(row=2, column=col_index).value = "Qty"
    ws.cell(row=2, column=col_index+1).value = "Jumlah"

    # === ISI DATASET ===
    row_index = 3
    for row in dataset:
        ws.cell(row=row_index, column=1).value = row["nama_supplier"]
        ws.cell(row=row_index, column=2).value = row["alamat"]
        ws.cell(row=row_index, column=3).value = row["no_hp"]

        col_index = 4
        for bulan, _ in months:
            bulan_data = row["bulan"][bulan]
            ws.cell(row=row_index, column=col_index).value = bulan_data["qty"]
            ws.cell(row=row_index, column=col_index+1).value = bulan_data["jumlah"]
            col_index += 2

        ws.cell(row=row_index, column=col_index).value = row["grand"]["qty"]
        ws.cell(row=row_index, column=col_index+1).value = row["grand"]["jumlah"]

        row_index += 1

    # Response
    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    filename = f"dataset_supplier_{year_int}.xlsx"
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    wb.save(response)
    return response

@login_required
def dataset_index(request):
    return render(request, "laporan/dataset_index.html")

# CyberMap
def cybermap_data(request):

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
        if t.kode_member and t.kode_member.kelurahan and t.kode_member.kelurahan.latitude and t.kode_member.kelurahan.longitude:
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
    context = {
        'produk_penjualan': laporan_services.top5_produk_penjualan(),
        'produk_kategori': laporan_services.top5_produk_kategori(),
        'member_tipe': laporan_services.top5_member_tipe(),
        'member_ranting': laporan_services.top5_member_ranting(),
        'supplier_pembelian': laporan_services.top5_supplier_pembelian(),
    }
    return render(request, 'laporan/barchart.html', context)