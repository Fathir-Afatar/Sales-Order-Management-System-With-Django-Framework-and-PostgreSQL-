
from pos_pintar.models.master import Supplier
from pos_pintar.models.produk import Produk
from django.db import transaction
from pos_pintar.models.transaksi import DetailPembelian, TransaksiPembelian
from django.core.exceptions import ValidationError
from django.contrib import messages
from django.shortcuts import render, redirect
from django.utils.translation import gettext_lazy as _
from pos_pintar.services import pembelian_services
from django.contrib.auth.decorators import login_required

def ambil_supplier_nama(supplier_id):
    """
    Deprecated: This function is no longer used.
    """
    supplier = Supplier.objects.filter(id_supplier=supplier_id).first()
    return supplier.nama_supplier if supplier else "-"

def get_produk_nama(kode_produk):
    """
    Deprecated: This function is no longer used.
    """
    print("CARI:", kode_produk)
    if not kode_produk:
        return "-"
    produk = Produk.objects.filter(kode_produk__iexact=kode_produk.strip()).first()
    print("HASIL:", produk)
    return produk.nama_produk if produk else "-"

def hapus_pembelian(pembelian_id):
    """
    Deprecated: This function is no longer used.
    """
    try:
        with transaction.atomic():
            detail = DetailPembelian.objects.filter(pembelian_id=pembelian_id)
            for item in detail:
                produk = Produk.objects.filter(kode_produk=item.kode_produk).first()
                if produk:
                    produk.stok = (produk.stok or 0) - item.qty
                    produk.save()
                detail.delete()
                TransaksiPembelian.objects.filter(id_pembelian=pembelian_id).delete()
                return True
    except Exception as e:
        raise ValidationError(f"Gagal menghapus pembelian: {e}")

def pembelian_konfirmasi(request):
    """
    Deprecated: This function is no longer used.
    """
    if request.method == "POST":
        supplier_id = request.POST.get("supplier_id")
        produk_terpilih = []

        for kode_produk in request.POST.getlist("kode_produk"):
            qty = int(request.POST.get(f"qty_{kode_produk}", 0))
            harga_beli = float(request.POST.get(f"harga_beli_{kode_produk}", 0))
            if qty > 0 and harga_beli > 0:
                produk_terpilih.append({
                    "kode_produk": kode_produk,
                    "qty": qty,
                    "harga_beli": harga_beli
                })

        if not produk_terpilih:
            messages.warning(request, _("Tidak ada produk yang dipilih."))
            return redirect("pembelian_form")

        supplier = Supplier.objects.filter(id_supplier=supplier_id).first()
        total_harga = sum(p["qty"] * p["harga_beli"] for p in produk_terpilih)

        return render(request, "pembelian/konfirmasi.html", {
            "supplier": supplier,
            "produk_terpilih": produk_terpilih,
            "total_harga": total_harga
        })

def pembelian_koreksi(request, pembelian_id):
    """
    Deprecated: This function is no longer used.
    """
    pembelian = pembelian_services.get_pembelian_untuk_koreksi(pembelian_id)
    if not pembelian["detail"]:
        messages.warning(request, _("Detail transaksi tidak ditemukan."))
        return redirect("pembelian_list")

    if request.method == "POST":
        hasil_koreksi = []
        for item in pembelian["detail"]:
            kode = item["kode_produk"]
            qty = int(request.POST.get(f"qty_{kode}", 0))
            harga = float(request.POST.get(f"harga_beli_{kode}", 0))
            if qty > 0:
                hasil_koreksi.append({
                    "kode_produk": kode,
                    "qty": qty,
                    "harga_beli": harga
                })

        if not hasil_koreksi:
            messages.warning(request, _("Semua jumlah produk nol. Koreksi tidak disimpan."))
            return redirect("pembelian_koreksi", pembelian_id=pembelian_id)

        try:
            pembelian_services.update_pembelian(pembelian_id, hasil_koreksi)
            messages.success(request, _("Koreksi berhasil disimpan."))
            return redirect("pembelian_list")
        except Exception as e:
            messages.error(request, _("Gagal menyimpan koreksi: %(error)s") % {"error": e})

    return render(request, "pembelian/koreksi.html", {
        "pembelian_id": pembelian_id,
        "header": pembelian["header"],
        "detail": pembelian["detail"]
    })


@login_required
def pembelian_flat_nota(request, pembelian_id):
    """
    Deprecated: This function is no longer used.
    """
    pembelian = TransaksiPembelian.objects.get(id_pembelian=pembelian_id)
    rows = pembelian_services.generate_flat_nota_pembelian(pembelian_id)
    return render(request, "pembelian/flat_nota.html", {
        "header": pembelian,
        "rows": rows
    })
