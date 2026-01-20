
from pos_pintar.models.log import LogStok
from datetime import datetime
from calendar import monthrange
from pos_pintar.models.produk import Produk

def histori_stok(produk_id): #
    return LogStok.objects.filter(produk_id=produk_id).order_by("-tanggal")

def ambil_log_stok_bulanan(produk_id, bulan, tahun): #Ambil log stok per bulan #
    tanggal_awal = f"{tahun}-{bulan:02d}-01"
    tanggal_akhir = f"{tahun}-{bulan:02d}-{monthrange(tahun, bulan)[1]}"
    return LogStok.objects.filter(
        produk_id=produk_id,
        tanggal__range=(tanggal_awal, tanggal_akhir)
    ).order_by("tanggal").values("tanggal", "stok_awal", "stok_akhir", "jenis_perubahan")


def get_stok_terakhir(produk_id): #
    # Ambil stok terakhir dari log, berguna saat validasi penjualan atau pembelian
    log = LogStok.objects.filter(produk_id=produk_id).order_by("-tanggal").first()
    return log.stok_akhir if log else 0

def rekalkulasi_stok(produk_id):  #
    # untuk audit ulang stok berdasarkan log, bisa hitung ulang dari stok awal dan semua perubahan.
    log = LogStok.objects.filter(produk_id=produk_id).order_by("tanggal").last()
    return log.stok_akhir if log else 0

def hapus_log_stok(produk_id, tanggal = None): #
    # untuk debugging atau rollback manual
    if tanggal:
        return LogStok.objects.filter(produk_id=produk_id, tanggal=tanggal).delete()
    return LogStok.objects.filter(produk_id=produk_id).delete()

