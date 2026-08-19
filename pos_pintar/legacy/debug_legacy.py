from pos_pintar.models.sistem import LogSistem
# Django
from django.utils import timezone
from django.db import connection

from pos_pintar.services import debug_services


def log_transaksi_berhasil(transaksi_id):
    """
    Deprecated: This function is no longer used.
    """
    debug_services.log_info(f"Transasksi #{transaksi_id} berhasil disimpan")

def log_transaksi_gagal(transaksi_id, error):
    """
    Deprecated: This function is no longer used.
    """
    debug_services.log_error(f"Transaksi #{transaksi_id} gagal: {error}")

def log_cetak_berhasil(transaksi_id):
    """
    Deprecated: This function is no longer used.
    """
    debug_services.log_info(f"Nota transaksi #{transaksi_id} berhasil dicetak ke printer")

def log_cetak_gagal(transaksi_id, error):
    """
    Deprecated: This function is no longer used.
    """
    debug_services.log_error(f"Cetak nota transaksi #{transaksi_id} gagal: {error}")

# catatan, tambah log di fungsi penting di semua Modul

def log_fungsi(nama_fungsi):
    """
    Deprecated: This function is no longer used.
    """
    from functools import wraps
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            debug_services.log_info(f"Fungsi {nama_fungsi} dipanggil")
            return func(*args, **kwargs)
        return wrapper
    return decorator
