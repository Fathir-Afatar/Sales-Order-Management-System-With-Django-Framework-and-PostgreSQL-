from django.shortcuts import render
from django.utils import timezone
from pos_pintar.models import TransaksiPenjualan, DetailPenjualan

def ringkasan_view(request):
    today = timezone.now().date()
    transaksi_hari_ini = TransaksiPenjualan.objects.filter(tanggal__date=today)

    ringkasan = []
    for trx in transaksi_hari_ini:
        detail_barang = DetailPenjualan.objects.filter(transaksi=trx)

        # ambil nama pembeli
        if trx.kode_member:
            nama_pembeli = trx.kode_member.nama
        elif trx.nama_member:
            nama_pembeli = trx.nama_member
        else:
            nama_pembeli = "Umum"

        # list barang + qty
        barang_list = [f"{d.nama_produk} ({d.jumlah} pcs)" for d in detail_barang]

        # total qty semua barang
        total_qty = sum(d.jumlah for d in detail_barang)

        ringkasan.append({
            "nama_pembeli": nama_pembeli,
            "barang": barang_list,
            "total_qty": total_qty,
        })

    return render(request, "ringkasan.html", {"ringkasan": ringkasan, "tanggal": today})