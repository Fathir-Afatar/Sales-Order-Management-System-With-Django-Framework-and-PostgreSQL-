from django.http import JsonResponse
from django.utils import timezone
from pos_pintar.models import TransaksiPenjualan, DetailPenjualan
from pos_pintar.models.pengaturan import PengaturanPrinter

def nota_json(request, transaksi_id):
    transaksi = TransaksiPenjualan.objects.get(pk=transaksi_id)
    items = []
    for d in DetailPenjualan.objects.filter(transaksi=transaksi):
        items.append({
            "nama_produk": d.nama_produk,
            "jumlah": d.jumlah,
            "harga_satuan": d.harga_satuan,
            "subtotal": d.subtotal,
            "diskon": d.diskon,
            "catatan": d.catatan,
        })
    pengaturan = PengaturanPrinter.objects.first()
    print("DEBUG pengaturan:", pengaturan)

    data = {
        "transaksi_id": transaksi.id_transaksi,
        "tanggal": timezone.localtime(transaksi.tanggal).strftime("%d %B %Y %H:%M"),
        "pembeli": transaksi.nama_member,
        "items": items,
        "subtotal": transaksi.total_harga,
        "ongkir": transaksi.ongkos_kirim or 0,
        "total": transaksi.total_harga + (transaksi.ongkos_kirim or 0),
        "status": transaksi.status or "DRAFT",
        "pengaturan": {
            "header": pengaturan.header if pengaturan else "POS Pintar",
            "footer": pengaturan.footer if pengaturan else "Terima kasih",
            "lebar_kertas": pengaturan.lebar_kertas if pengaturan else "80mm"
        }
    }
    return JsonResponse(data)