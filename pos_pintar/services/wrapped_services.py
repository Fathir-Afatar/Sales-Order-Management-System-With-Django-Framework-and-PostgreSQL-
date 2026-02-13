# wrapped_services.py
from django.db.models import Sum, Count
from pos_pintar.models import TransaksiPenjualan, DetailPenjualan, Member
from datetime import date, timedelta, datetime

def generate_wrapped(start_date=None, end_date=None):
    # Konversi string ke datetime jika ada input
    if start_date and end_date:
        start_date = datetime.strptime(start_date, "%Y-%m-%d").date()
        end_date = datetime.strptime(end_date, "%Y-%m-%d").date()
    else:
        # Default bulan ini
        today = date.today()
        start_date = (today.replace(day=28) + timedelta(days=4)).replace(day=1)
        # Cari akhir bulan
        next_month = (today.replace(day=28) + timedelta(days=4)).replace(day=1)
        end_date = next_month - timedelta(days=1)

    transaksi = TransaksiPenjualan.objects.filter(tanggal__date__range=[start_date, end_date])
    detail = DetailPenjualan.objects.filter(transaksi__in=transaksi)

    # 1. Secara umum
    total_transaksi = transaksi.count()
    total_qty = detail.aggregate(Sum("jumlah"))["jumlah__sum"] or 0
    total_belanja = transaksi.aggregate(Sum("total_harga"))["total_harga__sum"] or 0

    # 2. Dari tipe member
    by_tipe = transaksi.values("kode_member__tipe").annotate(
        jumlah=Count("id_transaksi"),
        belanja=Sum("total_harga")
    )

    # 3. Dari ranting
    by_ranting = transaksi.values("kode_member__ranting").annotate(
        jumlah=Count("id_transaksi"),
        belanja=Sum("total_harga")
    )

    # 4. Top 5 produk
    top_produk = detail.values("nama_produk").annotate(
        qty=Sum("jumlah")
    ).order_by("-qty")[:5]

    # 5. Metode bayar
    metode_bayar = transaksi.values("metode_bayar").annotate(
        jumlah=Count("id_transaksi"),
        total=Sum("total_harga")
    )

    return {
        "total_transaksi": total_transaksi,
        "total_qty": total_qty,
        "total_belanja": total_belanja,
        "by_tipe": by_tipe,
        "by_ranting": by_ranting,
        "top_produk": top_produk,
        "metode_bayar": metode_bayar,
        "periode": f"{start_date} - {end_date}"
    }
