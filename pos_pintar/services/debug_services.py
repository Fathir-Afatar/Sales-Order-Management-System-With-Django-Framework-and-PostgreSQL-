# Django
from django.utils import timezone
from django.db import connection

# Local application
from pos_pintar.models.sistem import LogSistem

def simpan_log(level, pesan, sumber=None):
    """
    Save a system log entry.

    This function creates a new record in LogSistem with the given level,
    message, and optional source. It automatically sets the 
    current timestamp.

    Args:
        level (str): The severity level of the log (e.g, 
        "INFO", "ERROR", "DEBUG").
        pesan (str): The log message to store.
        sumber (str, optional): The source of the log entry 
        (e.g, module name).
            Defaults to None.
    
    Returns:
        None
    """
    LogSistem.objects.create(
        waktu=timezone.now(),
        level = level,
        pesan=pesan,
        sumber=sumber
    )

def log_info(pesan, sumber=None):
    """
    Convenience wrapper to log an INFO message.

    Args:
        pesan (str): The log message.
        sumber (str, optional): Source of the log entry. Defaults to None.

    Returns:
        None
    """
    simpan_log("INFO", pesan, sumber)

def log_error(pesan, sumber=None):
    """
    Convenience wrapper to log an ERROR message.

    Args:
        pesan (str): The log message.
        sumber (str, optional): Source of the log entry. Defaults to None.

    Returns:
        None
    """
    simpan_log("ERROR", pesan, sumber)

def log_debug(pesan, sumber=None):
    """
    Convenience wrapper to log an DEBUG message.

    Args:
        pesan (str): The log message.
        sumber (str, optional): Source of the log entry. Defaults to None.

    Returns:
        None
    """
    simpan_log("DEBUG", pesan, sumber)

def cek_status_database():
    """
    Check database connection and status.

    This function attemps to connect to the database and retrieve 
    all tables from the public schema. If successful, it logs and INFO 
    message and returns metadata about the database connection. If an 
    error occurs, it logs the failure and returns an error dictionary.

    Returns:
        dict: A dictionary containing:
            - "status" (str): "OK" if connection suceeded, "ERROR" otherwise.
            - "jumlah_tabel" (int, optional): Number of tables found (if OK).
            - "engine" (str, optional): Database engine name.
            - "nama_database" (str, optional): Database name.
            - "user" (str, optional): Database user.
            - "host" (str, optional): Database host.
            - "port" (str, optional): Database port.
            - "error" (str, optional): Error message if status os "ERROR".
 
    """
    try:
        with connection.cursor() as cursor:
            # PostgreSQL: ambil semua tabel dari schema publik
            cursor.execute("""
                SELECT tablename FROM pg_catalog.pg_tables
                WHERE schemaname = 'public'
            """)
            tabel = cursor.fetchall()

        log_info("Database OK: {} tabel ditemukan".format(len(tabel)), 
                 sumber="debug")

        return {
            "status": "OK",
            "jumlah_tabel": len(tabel),
            "engine": connection.settings_dict.get("ENGINE"),
            "nama_database": connection.settings_dict.get("NAME"),
            "user": connection.settings_dict.get("USER"),
            "host": connection.settings_dict.get("HOST"),
            "port": connection.settings_dict.get("PORT"),
        }

    except Exception as e:
        log_info("Gagal koneksi ke database: {}".format(str(e)), 
                 sumber="debug")
        return {
            "status": "ERROR",
            "error": str(e)
        }

def ambil_log_terakhir(jumlah=50):
    """
    Deprecated: This function is no longer used.
    """
    return LogSistem.objects.order_by('-waktu')[:jumlah]


def log_transaksi_berhasil(transaksi_id):
    """
    Deprecated: This function is no longer used.
    """
    log_info(f"Transasksi #{transaksi_id} berhasil disimpan")

def log_transaksi_gagal(transaksi_id, error):
    """
    Deprecated: This function is no longer used.
    """
    log_error(f"Transaksi #{transaksi_id} gagal: {error}")

def log_cetak_berhasil(transaksi_id):
    """
    Deprecated: This function is no longer used.
    """
    log_info(f"Nota transaksi #{transaksi_id} berhasil dicetak ke printer")

def log_cetak_gagal(transaksi_id, error):
    """
    Deprecated: This function is no longer used.
    """
    log_error(f"Cetak nota transaksi #{transaksi_id} gagal: {error}")

# catatan, tambah log di fungsi penting di semua Modul

def log_fungsi(nama_fungsi):
    """
    Deprecated: This function is no longer used.
    """
    from functools import wraps
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            log_info(f"Fungsi {nama_fungsi} dipanggil")
            return func(*args, **kwargs)
        return wrapper
    return decorator

def cek_status_printer():
    """
    Deprecated: This function is no longer used.
    """
    from pos_pintar.services.pengaturan_services import ambil_printer_default
    import usb.core
    import usb.backend.libusb1
    try:
        printer = ambil_printer_default()
        log_info(f"[DEBUG] Printer default: {printer}")
        if not printer or not printer.vendor_id or not printer.product_id:
            return {"status": "TIDAK TERDETEKSI", 
                    "error": "Konfigurasi printer tidak lengkap"}
        
        vendor_id = int(printer.vendor_id, 16)
        product_id = int(printer.product_id, 16)

        # Gunakan backed liusb1 secara eksplisit
        backend = usb.backend.libusb1.get_backend()
        if backend is None:
            return {"status":"TIDAK TERDETEKSI", 
                    "error": "Backend libusb1 tidak tersedia"}
        # Coba deteksi printer tanpa membuka koneksi penuh
        dev = usb.core.find(idVendor=vendor_id, 
                            idProduct=product_id, backend=backend)
        log_info("Backend aktif: usb.backend.libusb1")
        if dev is None:
            return {"status": "TIDAK TERDETEKSI", 
                    "error": "Printer tidak ditemukan "}
        return {
            "status": "TERDETEKSI",
            "vendor_id": printer.vendor_id,
            "product_id": printer.product_id
        }
    except Exception as e:
        return {
            "status": "TIDAK TERDETEKSI",
            "error": str(e)
        }
