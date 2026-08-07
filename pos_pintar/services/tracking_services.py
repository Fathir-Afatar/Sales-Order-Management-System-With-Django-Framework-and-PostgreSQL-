# Standard library
from datetime import date

# Local application
from pos_pintar.models.transaksi import TrackingPesanan


def update_status(transaksi, status, user=None):
    """
    Update tracking status for a transaction.

    This function creates or updates a TrackingPesanan record
    associated with the given transaction, sets, its status, and
    records the user who updated it.

    Args:
        transaksi (TransaksiPenjualan): Transaction object to track.
        status (str): New status value.
        user (User, optional): User who updated the status. Defaults to None.
    
    Returns:
        TrackingPesanan: The updated tracking object.
    """
    tracking, _ = TrackingPesanan.objects.get_or_create(transaksi=transaksi)
    tracking.status = status
    tracking.updated_by = user
    tracking.save()
    return tracking

def get_tracking_for_kurir(target_date=None):
    """
    Retrieve tracking records for couriers on a given date.

    This function filters TrackingPesanan records for transactions
    occuring on the target date with status "DRAFT" or "SELESAI".

    Args:
        target_date (date, optional): Target date. Defaults to today.
    
    Returns:
        QuerySet: TrackingPesanan objects matching the criteria.
    """
    if target_date is None:
        target_date = date.today()
    return TrackingPesanan.objects.filter(
        transaksi__tanggal=target_date, 
        transaksi__status__in=["DRAFT", "SELESAI"])

def get_tracking_for_pelanggan(kode_transaksi):
    """
    Retrieve tracking information for a customer by transaction code.

    This function returns the buyer's name and current status
    of the transaction. If no tracking record exists, it returns None.

    Args:
        kode_transaksi (int): Transaction ID.
    
    Returns:
        dict: Dictionary containing:
            - "nama" (str): Buyer name.
            - "status" (str): Current tracking status.
        None: If no tracking record is found.
    """
    try:
        tracking = TrackingPesanan.objects.get(
            transaksi__id_transaksi=kode_transaksi)
        return {"nama": tracking.transaksi.nama_member, 
                "status": tracking.status}
    except TrackingPesanan.DoesNotExist:
        return None
    