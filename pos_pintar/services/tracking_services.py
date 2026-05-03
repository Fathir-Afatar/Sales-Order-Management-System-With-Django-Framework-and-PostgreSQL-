from pos_pintar.models.transaksi import TrackingPesanan
from datetime import date, timedelta

def update_status(transaksi, status, user=None):
    tracking, _ = TrackingPesanan.objects.get_or_create(transaksi=transaksi)
    tracking.status = status
    tracking.updated_by = user
    tracking.save()
    return tracking

def get_tracking_for_kurir(target_date=None):
    if target_date is None:
        target_date = date.today()
    return TrackingPesanan.objects.filter(transaksi__tanggal=target_date, transaksi__status__in=["DRAFT", "SELESAI"])

def get_tracking_for_pelanggan(kode_transaksi):
    try:
        tracking = TrackingPesanan.objects.get(transaksi__id_transaksi=kode_transaksi)
        return {"nama": tracking.transaksi.nama_member, "status": tracking.status}
    except TrackingPesanan.DoesNotExist:
        return None
    