# laporan_views.py
from django.shortcuts import render
from django.db.models import Sum, F, Case, When, IntegerField, Count
from django.db.models.functions import TruncDate
from django.utils import timezone
from pos_pintar.services import laporan_services
from datetime import datetime, date, timedelta
from pos_pintar.models import TransaksiPenjualan, DetailPenjualan, Member, LogStok, Produk
import json
from django.http import JsonResponse
import openpyxl # type: ignore
from django.http import HttpResponse

def laporan_base_view(request):
    # bisa langsung render laporan_base.html kosong,
    # nanti konten section diisi sesuai navigasi sidebar
    return render(request, "laporan/laporan_base.html")

# -------------------------------
# Ringkasan
# -------------------------------
def laporan_ringkasan_view(request):
    start_date_str = request.GET.get("start_date")
    end_date_str = request.GET.get("end_date")

    today = timezone.now().date()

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

    context = {
        "data": data,
        "start_date": start_date,
        "end_date": end_date,
    }
    return render(request, "laporan/ringkasan.html", context)

# -------------------------------
# Penjualan
# -------------------------------
def laporan_penjualan_view(request):
    bulan = request.GET.get("bulan")
    start_date_str = request.GET.get("start_date")
    end_date_str = request.GET.get("end_date")

    today = timezone.now().date()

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

    qs = TransaksiPenjualan.objects.filter(tanggal__range=(start_date, end_date))

    # Ringkasan
    ringkasan = laporan_services.get_penjualan_ringkasan_range(start_date, end_date)

    # Penjualan harian
    daily_sales = qs.annotate(
        hari=TruncDate("tanggal")
    ).values("hari").annotate(
        total=Sum("total_harga"),
        jumlah=Count("id_transaksi")
    ).order_by("hari")

    details = DetailPenjualan.objects.filter(transaksi__tanggal__range=(start_date, end_date))
    laba_per_hari = {}
    for d in details:
        hari = d.transaksi.tanggal.date()
        laba = (d.harga_satuan - (d.produk.harga_beli if d.produk else 0)) * d.jumlah
        laba_per_hari[hari] = laba_per_hari.get(hari, 0) + laba
    for d in details[:5]:
        print(d.transaksi.id_transaksi, d.produk.nama_produk, d.harga_satuan, d.produk.harga_beli, d.jumlah)

    chart_laba = [
        {"x": d["hari"].strftime("%Y-%m-%d"), "y": laba_per_hari.get(d["hari"], 0)}
        for d in daily_sales
    ]

    chart_labels = [d["hari"].strftime("%Y-%m-%d") for d in daily_sales]

    chart_penjualan = [
        {"x": d["hari"].strftime("%Y-%m-%d"), "y": d["total"]}
        for d in daily_sales
    ]

    chart_jumlah = [d["jumlah"] for d in daily_sales]  # transaksi umum

    # Transaksi berdasarkan tipe member
    tipe_qs = qs.values("kode_member__tipe").annotate(jumlah=Count("id_transaksi"))
    chart_tipe_labels = [t["kode_member__tipe"] or "Non-Member" for t in tipe_qs]
    chart_tipe_data = [t["jumlah"] for t in tipe_qs]

    # Transaksi berdasarkan ranting member
    ranting_qs = qs.values("kode_member__ranting").annotate(jumlah=Count("id_transaksi"))
    chart_ranting_labels = [r["kode_member__ranting"] or "Tidak Ada" for r in ranting_qs]
    chart_ranting_data = [r["jumlah"] for r in ranting_qs]


    context = {
        "ringkasan": ringkasan,
        "bulan": bulan,
        "start_date": start_date,
        "end_date": end_date,
        "chart_labels": json.dumps(chart_labels),
        "chart_penjualan": json.dumps(chart_penjualan),
        "chart_laba": json.dumps(chart_laba),
        "chart_jumlah": json.dumps(chart_jumlah),
        "chart_tipe_labels": json.dumps(chart_tipe_labels),
        "chart_tipe_data": json.dumps(chart_tipe_data),
        "chart_ranting_labels": json.dumps(chart_ranting_labels),
        "chart_ranting_data": json.dumps(chart_ranting_data),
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
def laporan_pembelian_view(request):
    # Ambil parameter (bisa None)
    start_date_str = request.GET.get("start_date")
    end_date_str = request.GET.get("end_date")

    # Default: bulan ini (awal bulan sampai hari ini) jika kosong
    today = date.today()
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

    data = laporan_services.get_pembelian_ringkasan(start_date, end_date)
    top_total = laporan_services.get_top_supplier_total(start_date, end_date)
    top_frekuensi = laporan_services.get_top_suplier_frekuensi(start_date, end_date)
    harian = laporan_services.get_pembelian_harian(start_date, end_date)

    periode_text = f"{start_date_obj.strftime('%d %B %Y')} s/d {end_date_obj.strftime('%d %B %Y')}"

    # ubah list disini, di view
    labels_total = [d["supplier__nama_supplier"] for d in top_total]
    values_total = [d["total"] for d in top_total]
    labels_frek = [d["supplier__nama_supplier"] for d in top_frekuensi]
    values_frek = [d["frekuensi"] for d in top_frekuensi]

    labels_harian = [d["tanggal"].strftime("%d/%m") for d in harian]
    values_harian = [d["total"] for d in harian]

    return render(
        request,
        "laporan/pembelian.html",
        {
            "data": data,
            "start_date": start_date,
            "end_date": end_date,
            "periode_text": periode_text,
            "labels_harian": labels_harian,
            "values_harian": values_harian,
            "labels_total": labels_total,
            "values_total": values_total,
            "labels_frek": labels_frek,
            "values_frek": values_frek,
        }
    )

# -------------------------------
# Pengeluaran
# -------------------------------
def laporan_pengeluaran_view(request):
    start_date = request.GET.get("start_date")
    end_date = request.GET.get("end_date")

    data = laporan_services.get_pengeluaran_ringkasan(start_date, end_date)
    harian, start_date_obj, end_date_obj = laporan_services.get_pengeluaran_harian(start_date, end_date)
    periode_text = f"{start_date_obj.strftime('%d %B %Y')} s/d {end_date_obj.strftime('%d %B %Y')}"

    # total per hari
    labels_harian = [d["date"].strftime("%d/%m") for d in harian]
    values_harian = [d["total"] for d in harian]

    return render(
        request,
        "laporan/pengeluaran.html",
        {
            "data": data,
            "start_date": start_date_obj.strftime("%Y-%m-%d"),
            "end_date": end_date_obj.strftime("%Y-%m-%d"),
            "periode_text": periode_text,
            "labels_harian": labels_harian,
            "values_harian": values_harian,
        }
    )
# -------------------------------
# Stok
# -------------------------------
def laporan_stok_view(request):
    start_date = request.GET.get("start_date")
    end_date = request.GET.get("end_date")
    produk_id = request.GET.get("produk_id")

    # konversi tanggal jika ada
    start_date_obj = None
    end_date_obj = None
    if start_date and end_date:
        start_date_obj = datetime.strptime(start_date, "%Y-%m-%d").date()
        end_date_obj = datetime.strptime(end_date, "%Y-%m-%d").date()

    # --- Top 10 Barang ---
    top10 = laporan_services.get_top10_barang(start_date_obj, end_date_obj)
    labels_top10 = [d["produk__nama_produk"] for d in top10]
    data_masuk = [d["total_masuk"] for d in top10]
    data_keluar = [d["total_keluar"] for d in top10]


    return render(
        request,
        "laporan/stok.html",
        {
            "labels_top10": labels_top10,
            "data_masuk": data_masuk,
            "data_keluar": data_keluar,
            }
    )

# -------------------------------
# Gizi
# -------------------------------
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
def laporan_sampah_view(request):
    start_date_str = request.GET.get("start_date")
    end_date_str = request.GET.get("end_date")

    today = timezone.now().date()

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

    ringkasan_jenis = laporan_services.get_ringkasan_sampah_per_jenis(start_date, end_date)
    top_produk = laporan_services.get_top10_produk_sampah(start_date, end_date)
    top_member = laporan_services.get_top10_member_sampah(start_date, end_date)
    return render(request, "laporan/sampah.html", {
        "ringkasan_jenis": ringkasan_jenis,
        "top_produk": top_produk, 
        "top_member": top_member,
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

