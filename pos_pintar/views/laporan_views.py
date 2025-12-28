# laporan_views.py
from django.shortcuts import render
from django.db.models import Sum, F, Case, When, IntegerField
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
            # fallback kalau parsing gagal
            start_date = today.replace(day=1)
            end_date = today
    else:
        # default: awal bulan sampai hari ini
        start_date = today.replace(day=1)
        end_date = today

    ringkasan = []
    produk = []
    member = []
    chart_member_labels = []
    chart_member_belanja = []
    chart_member_labels_frekuensi = []
    chart_member_frekuensi = []
    chart_member_labels_kontribusi = []
    chart_member_kontribusi = []
    chart_labels = []
    chart_penjualan = []
    chart_laba = []
    chart_produk_labels = []
    chart_produk_pendapatan = []
    chart_produk_laba = []
    chart_produk_unit_labels =[]
    chart_produk_unit = []

    qs = TransaksiPenjualan.objects.filter(tanggal__range=(start_date, end_date))

    ringkasan = laporan_services.get_penjualan_ringkasan_range(start_date, end_date)
    produk = laporan_services.get_penjualan_produk_range(start_date, end_date)
    member = laporan_services.get_penjualan_member_range(start_date, end_date)

    if start_date and end_date:
        qs = TransaksiPenjualan.objects.filter(tanggal__range=(start_date, end_date))

        ringkasan = laporan_services.get_penjualan_ringkasan_range(start_date, end_date)
        produk = laporan_services.get_penjualan_produk_range(start_date, end_date)
        member = laporan_services.get_penjualan_member_range(start_date, end_date)

        # ambil top 10 berdasarkan total_belanja untuk member
        top_member = sorted(member, key=lambda m: m["total_belanja"], reverse=True)[:10]
        chart_member_labels = [m["member__nama"] for m in top_member]
        chart_member_belanja = [m["total_belanja"] for m in top_member]        

        # Top 10 berdasarkan frekuensi
        top_member_frekuensi = sorted(member, key=lambda m: m["frekuensi"], reverse=True)[:10]
        chart_member_labels_frekuensi = [m["member__nama"] for m in top_member_frekuensi]
        chart_member_frekuensi = [m["frekuensi"] for m in top_member_frekuensi]

        # Top 10 berdasarkan kontribusi (laba)
        top_member_kontribusi = sorted(member, key=lambda m: m["kontribusi"], reverse=True)[:10]
        chart_member_labels_kontribusi = [m["member__nama"] for m in top_member_kontribusi]
        chart_member_kontribusi = [m["kontribusi"] for m in top_member_kontribusi]

        # Penjualan harian
        daily_sales = qs.values("tanggal").annotate(total=Sum("total_harga")).order_by("tanggal")
        
        # Laba harian (ambil dari DetailPenjualan)
        details = DetailPenjualan.objects.filter(transaksi__tanggal__range=(start_date, end_date))
        laba_per_hari = {}
        for d in details:
            laba = (d.harga_satuan - (d.produk.harga_beli if d.produk else 0)) * d.jumlah
            tgl = d.transaksi.tanggal.strftime("%d-%m")
            laba_per_hari[tgl] = laba_per_hari.get(tgl, 0) + laba

        chart_labels = [d["tanggal"].strftime("%d-%m") for d in daily_sales]
        chart_penjualan = [d["total"] for d in daily_sales]
        chart_laba = [laba_per_hari.get(label, 0) for label in chart_labels]

        # Top 10 produk pendapatan + laba
        produk_qs = DetailPenjualan.objects.filter(transaksi__tanggal__range=(start_date, end_date)) \
            .values("produk__nama_produk") \
            .annotate(
                pendapatan=Sum("subtotal"),
                laba=Sum((F("harga_satuan") - F("produk__harga_beli")) * F("jumlah"))
            ).order_by("-pendapatan")[:10]

        chart_produk_labels = [p["produk__nama_produk"] for p in produk_qs]
        chart_produk_pendapatan = [p["pendapatan"] for p in produk_qs]
        chart_produk_laba = [p["laba"] for p in produk_qs]

        # Top 10 produk berdasarkan unit
        produk_unit_qs = DetailPenjualan.objects.filter(transaksi__tanggal__range=(start_date, end_date)) \
            .values("produk__nama_produk") \
            .annotate(total_unit=Sum("jumlah")) \
            .order_by("-total_unit")[:10]

        chart_produk_unit_labels = [p["produk__nama_produk"] for p in produk_unit_qs]
        chart_produk_unit = [p["total_unit"] for p in produk_unit_qs]

    context = {
        "ringkasan": ringkasan,
        "produk": produk,
        "member": member,
        "chart_member_labels": json.dumps(chart_member_labels),
        "chart_member_belanja": json.dumps(chart_member_belanja),
        "chart_member_labels_frekuensi": json.dumps(chart_member_labels_frekuensi),
        "chart_member_frekuensi": json.dumps(chart_member_frekuensi),
        "chart_member_labels_kontribusi": json.dumps(chart_member_labels_kontribusi),
        "chart_member_kontribusi": json.dumps(chart_member_kontribusi),
        "bulan": bulan,
        "start_date": start_date,
        "end_date": end_date,
        "chart_labels": json.dumps(chart_labels),
        "chart_data": json.dumps(chart_penjualan),
        "chart_laba": json.dumps(chart_laba),
        "chart_produk_labels": json.dumps(chart_produk_labels),
        "chart_produk_pendapatan": json.dumps(chart_produk_pendapatan),
        "chart_produk_laba": json.dumps(chart_produk_laba),
        "chart_produk_unit_labels": json.dumps(chart_produk_unit_labels),
        "chart_produk_unit": json.dumps(chart_produk_unit),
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

