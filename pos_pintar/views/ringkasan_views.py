from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.db.models import Sum, F, ExpressionWrapper, DecimalField
from datetime import timedelta
from pos_pintar.models import TransaksiPenjualan, DetailPenjualan

def ringkasan_view(request):
    tanggal_str = request.GET.get("tanggal")
    if tanggal_str:
        try:
            tanggal = timezone.datetime.strptime(tanggal_str, "%Y-%m-%d").date()
        except ValueError:
            tanggal = timezone.now().date()
    else:
        tanggal = timezone.now().date()

    # filter pakai __date karena field DateTimeField
    transaksi = TransaksiPenjualan.objects.filter(tanggal__date=tanggal)

    pembeli_list = []
    for trx in transaksi:
        if trx.kode_member:
            nama_pembeli = trx.kode_member.nama
        elif trx.nama_member:
            nama_pembeli = trx.nama_member
        else:
            nama_pembeli = "Umum"
        pembeli_list.append(nama_pembeli)

    pembeli_unik = list(set(pembeli_list))

    barang_ringkasan = (
        DetailPenjualan.objects.filter(transaksi__tanggal__date=tanggal)
        .values("nama_produk")
        .annotate(total_qty=Sum("jumlah"),
                  total_nominal=Sum(ExpressionWrapper(F("jumlah") * F("subtotal"), output_field=DecimalField())))
        .order_by("nama_produk")
    )

    # total nominal penjualan dalam hari yang dipilih

    total_harian = transaksi.aggregate(total=Sum("total_harga"))["total"] or 0

    prev_date = tanggal - timedelta(days=1)
    next_date = tanggal + timedelta(days=1)

    context = {
        "tanggal": tanggal,
        "pembeli": pembeli_unik,
        "barang": barang_ringkasan,
        "prev_date": prev_date,
        "next_date": next_date,
        "total_harian": total_harian,
    }
    return render(request, "ringkasan/ringkasan.html", context)