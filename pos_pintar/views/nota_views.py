from django.http import JsonResponse
from django.utils import timezone
from pos_pintar.models import TransaksiPenjualan, DetailPenjualan
from pos_pintar.models.produk import Paket
from pos_pintar.models.pengaturan import FormatNota

def nota_json(request, transaksi_id):
    transaksi = TransaksiPenjualan.objects.get(pk=transaksi_id)
    items = []
    for d in DetailPenjualan.objects.filter(transaksi=transaksi):
        item = {
            "nama_produk": d.nama_produk,
            "jumlah": d.jumlah,
            "harga_satuan": d.harga_satuan,
            "subtotal": d.subtotal,
            "diskon": d.diskon,
            "catatan": d.catatan,
            "is_paket": False,
        }

        # kalau produk adalah paket
        if d.nama_produk.startswith("Paket:"):
            item["is_paket"] = True
            try:
                paket = Paket.objects.get(nama_paket=d.nama_produk.replace("Paket: ", ""))
                item["isi_paket"] = [
                    {"nama_produk": p.produk.nama_produk, "jumlah": p.qty}
                    for p in paket.items.all()
                ]
            except Paket.DoesNotExist:
                item["isi_paket"] = []

        items.append(item)

    pengaturan = FormatNota.objects.first()

    # hitung ulang subtotal dari items 

    subtotal = sum(item["subtotal"] for item in items)
    ongkir = transaksi.ongkos_kirim or 0
    voucher = transaksi.voucher or 0

    # kondisi gabungan (sama dengan format_nota_thermal)

    if ongkir and voucher:
        total = (subtotal + ongkir) - voucher
    elif ongkir:
        total = subtotal + ongkir
    elif voucher:
        total = subtotal - voucher
    else:
        total = subtotal

    data = {
        "transaksi_id": transaksi.id_transaksi,
        "tanggal": timezone.localtime(transaksi.tanggal).strftime("%d %B %Y %H:%M"),
        "pembeli": transaksi.nama_member,
        "items": items,
        "subtotal": subtotal,
        "status": transaksi.status or "DRAFT",
        "pengaturan": {
            "header": pengaturan.header if pengaturan else "POS Pintar",
            "footer": pengaturan.footer if pengaturan else "Terima kasih",
            "lebar_kertas": pengaturan.lebar_kertas if pengaturan else "80mm"
        },
        "total": total
    }

    # hanya tambahkan ongkir kalau ada
    if ongkir > 0:
        data["ongkir"] = ongkir

    # hanya tambahkan voucher kalau ada
    if voucher > 0:
        data["voucher"] = voucher

    data["total"] = total

    return JsonResponse(data)