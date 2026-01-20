
from pos_pintar.models.master import Supplier
from pos_pintar.models.produk import Produk
from django.db import transaction
from pos_pintar.models.transaksi import DetailPembelian, TransaksiPembelian
from django.core.exceptions import ValidationError

def ambil_supplier_nama(supplier_id): #
    supplier = Supplier.objects.filter(id_supplier=supplier_id).first()
    return supplier.nama_supplier if supplier else "-"

def get_produk_nama(kode_produk): #
    print("CARI:", kode_produk)
    if not kode_produk:
        return "-"
    produk = Produk.objects.filter(kode_produk__iexact=kode_produk.strip()).first()
    print("HASIL:", produk)
    return produk.nama_produk if produk else "-"


def hapus_pembelian(pembelian_id): #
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