# Standard library
from datetime import timedelta

# Django
from django.shortcuts import render
from django.utils import timezone
from django.db.models import Sum, F, ExpressionWrapper, DecimalField
from django.utils.translation import gettext_lazy as _
from django.contrib.auth.decorators import login_required

# Local application
from pos_pintar.models import TransaksiPenjualan, DetailPenjualan

@login_required
def ringkasan_view(request):
    """
    Render the daily sales summary view.

    This view generates a summary of sales transactions for a specific
    date (default: today). It aggregates data per buyer and per product,
    calcultaes totals, and prepares navigation to previous and next dates.

    Process:
        - Retrieve transactions with stauts = "DRAFT" or "SELESAI".
        - Summarize per buyer (name, branch, purchased items, total nominal).
        - Merge multiple transactions by the same buyer.
        - Summarize per product (total quantity and nominal).
        - Calculate total daily sales and count of unique buyers.
    
    Args:
        request (HttpRequest): The incoming HTTP request containing
            GET parameter 'tanggal' (str, optional) in "YYYY-MM-DD" format.
        
    Returns:
        HttpResponse: Rendered HTML page 'ringkasan/ringkasan.html' with
        context including:
            - tanggal: Selected date.
            - pembeli: Unique buyers list.
            - pembeli_ringkasan: Aggregated buyer summaries.
            - barang: Product summaries.
            - jumlah_pembeli: Count of buyers.
            - jumlah_barang: Count of products.
            - prev_date, next_date: Navigation dates.
            - total_harian: Total daily sales nominal.
    """
    tanggal_str = request.GET.get("tanggal")
    if tanggal_str:
        try:
            tanggal = timezone.datetime.strptime(tanggal_str, "%Y-%m-%d").date()
        except ValueError:
            tanggal = timezone.now().date()
    else:
        tanggal = timezone.now().date()

    # filter pakai __date karena field DateTimeField
    transaksi = TransaksiPenjualan.objects.filter(
        tanggal__date=tanggal, status__in=["DRAFT", "SELESAI"])

    # ringkasan per pembeli
    pembeli_ringkasan = []
    for trx in transaksi:
        # identifikasi nama pembeli
        if trx.kode_member:
            nama = trx.kode_member.nama
            ranting = trx.kode_member.ranting
        elif trx.nama_member:
            nama = trx.nama_member
            ranting = "-"
        else:
            nama = "Umum"
            ranting ="-"
        
        # Ambil detail barang dari transaksi
        detail_barang = DetailPenjualan.objects.filter(
            transaksi=trx).values("nama_produk").annotate(
                total_qty=Sum("jumlah")
        )

        pembeli_ringkasan.append({
            "nama": nama,
            "ranting": ranting,
            "barang": list(detail_barang),
            "total_nominal": trx.total_harga
        })

    # Gabungkan per nama pembeli (jika ada transaksi lebih dari 1)
    ringkasan_dict = {}
    for p in pembeli_ringkasan:
        if p["nama"] not in ringkasan_dict:
            ringkasan_dict[p["nama"]] = {
                "nama": p["nama"],
                "ranting": p["ranting"],
                "barang": [],
                "total_nominal": 0
            }
        ringkasan_dict[p["nama"]]["barang"].extend(p["barang"])
        ringkasan_dict[p["nama"]]["total_nominal"] += p["total_nominal"]
    
    pembeli_ringkasan_final = ringkasan_dict.values()

    pembeli_list = []
    for trx in transaksi:
        if trx.kode_member:
            pembeli_list.append({
                "nama": trx.kode_member.nama,
                "tipe": trx.kode_member.tipe,
                "ranting": trx.kode_member.ranting
                })
        elif trx.nama_member:
            pembeli_list.append({
                "nama": trx.nama_member,
                "tipe": "-",
                "ranting": "-"
            })
        else:
            pembeli_list.append({
                "nama": "Umum",
                "tipe": "-",
                "ranting": "-"
            })

    pembeli_unik = {p["nama"]:p for p in pembeli_list}.values()
    jumlah_pembeli = len(pembeli_unik)

    barang_ringkasan = (
        DetailPenjualan.objects.filter(
            transaksi__tanggal__date=tanggal, 
            transaksi__status__in=["DRAFT", "SELESAI"])
        .values("nama_produk")
        .annotate(total_qty=Sum(
            "jumlah"), total_nominal=Sum(ExpressionWrapper(F(
                "jumlah") * F("harga_satuan"), output_field=DecimalField())))
        .order_by("nama_produk")
    )

    # total nominal penjualan dalam hari yang dipilih

    total_harian = transaksi.aggregate(total=Sum("total_harga"))["total"] or 0

    prev_date = tanggal - timedelta(days=1)
    next_date = tanggal + timedelta(days=1)

    context = {
        "tanggal": tanggal,
        "pembeli": pembeli_unik,
        "pembeli_ringkasan": pembeli_ringkasan_final,
        "barang": barang_ringkasan,
        "jumlah_pembeli": len(pembeli_ringkasan_final),
        "jumlah_barang": barang_ringkasan.count(),
        "prev_date": prev_date,
        "next_date": next_date,
        "total_harian": total_harian,
    }
    return render(request, "ringkasan/ringkasan.html", context)