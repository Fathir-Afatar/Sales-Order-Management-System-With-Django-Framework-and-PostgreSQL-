# Standard library
from calendar import monthrange
from datetime import datetime, date

# Third-party
import pandas as pd
from openpyxl.styles import Font, Alignment # type:ignore
from openpyxl.utils import get_column_letter # type: ignore

# Django
from django.http import HttpResponse

# Local application
from pos_pintar.models.log import LogStok
from pos_pintar.models.produk import Produk

def catat_log_stok(produk_id, stok_awal, stok_akhir, jenis_perubahan, 
                   jumlah=0, keterangan=None, transaksi=None, pembelian=None, 
                   penuh=0, kosong=0, mode=None): #
    """
    Record and create a history log for any product stock movements.

    This service function tracks changes in product inventory by saving 
    snapshot values of stock before and after a specific transaction or 
    manual adjustment.

    Args:
        produk_id (int): The primary key ID of the related Product.
        stok_awal (int): The initial stock quantity before change.
        stok_akhir (int): The final stock quantity after change.
        jenis_perubahan (str): Type of stock movement (e.g., 'MASUK', 'RUSAK').
        jumlah (int, optional): The amount of stock being changed. 
            Defaults to 0.
        keterangan (str, optional): Additional remarks or notes. 
            Defaults to None.
        transaksi (TransaksiPenjualan, optional): Reference to a Sales 
            Transaction object. Defaults to None.
        pembelian (TransaksiPembelian, optional): Reference to a Purchase 
            Transaction object. Defaults to None.
        penuh (int, optional): Placeholder for full packaging stock logic. 
            Defaults to 0.
        kosong (int, optional): Placeholder for empty packaging stock logic. 
            Defaults to 0.
        mode (str, optional): Execution mode or flag. Defaults to None.

    Returns:
        None
    """
    if stok_awal is None: stok_awal = 0
    if stok_akhir is None: stok_akhir = 0
    LogStok.objects.create(
        produk_id=produk_id,
        tanggal=datetime.now(),
        stok_awal=stok_awal,
        stok_akhir=stok_akhir,
        jumlah=jumlah,
        keterangan=keterangan,
        jenis_perubahan=jenis_perubahan.strip().upper(),
        transaksi=transaksi,
        pembelian=pembelian,
    )

def get_daftar_nama_barang():
    """
    Retrieve a list of product names.

    This function queries Produk objects ordered by name and returns
    a flat list of product names.

    Returns:
        list[str]: List of product names ordered alphabetically.
    """
    return list(Produk.objects.order_by(
        "nama_produk").values_list("nama_produk", flat=True))

def proses_stok_harian(logs, bulan, tahun, saldo_awal_bulan=0):
    """
    Process daily stock changes for a given month.

    This function builds a dictionary of stock movements per day,
    including initial balance, incoming, outgoing, damaged, office use,
    returns, and void transactions. It uses transaction logs to update
    daily stock values.

    Args:
        logs (iterable): List of tuples containing (tanggal, stok_awal,
            stok_akhir, jenis_perubahan).
        bulan (int): Month number (1-12).
        tahun (int): Year number.
        saldo_awal_bulan (int, optional): Initial stock balance at the
            start of the month. Defaults to 0.
    
    Returns:
        dict: Dictionary keyed by day number, each containing:
            - "awal", "akhir", "masuk", "keluar", "rusak",
                "kantor", "return", "void", "hari_ini"
                plus raw values for calculations.
    """
    hari_ini = datetime.now().day
    stok_harian = {
        i: {"awal": None, "akhir": None, 
            "masuk": 0, "keluar": 0, "rusak": 0, "kantor": 0, "return": 0,
            "void": 0,
            "hari_ini": i == hari_ini}
        for i in range(1, monthrange(tahun, bulan)[1] + 1)
    }

    # set stok awal hari pertama dari saldo bulan sebelumnya
    if 1 in stok_harian:
        stok_harian[1]["awal"] = saldo_awal_bulan
        stok_harian[1]["akhir"] = saldo_awal_bulan

    for tanggal_str, stok_awal, stok_akhir, jenis in logs:
        jenis = str(jenis).strip().upper()
        hari = tanggal_str.day  # integer

        if jenis == "AWAL":
            stok_harian[hari]["awal"] = stok_akhir
            stok_harian[hari]["akhir"] = stok_akhir

        elif jenis == "MASUK":
            if stok_awal is not None and stok_akhir is not None:
                if stok_harian[hari]["awal"] is None:
                    pass
                stok_harian[hari]["masuk"] += stok_akhir - stok_awal
                stok_harian[hari]["akhir"] = stok_akhir

        elif jenis == "KELUAR":
            if stok_awal is not None and stok_akhir is not None:
                stok_harian[hari]["keluar"] += stok_awal - stok_akhir
                stok_harian[hari]["akhir"] = stok_akhir

        elif jenis == "RUSAK":
            if stok_awal is not None and stok_akhir is not None:
                stok_harian[hari]["rusak"] += stok_awal - stok_akhir
                stok_harian[hari]["akhir"] = stok_akhir
        
        elif jenis == "KANTOR":
            if stok_awal is not None and stok_akhir is not None:
                stok_harian[hari]["kantor"] += stok_awal - stok_akhir
                stok_harian[hari]["akhir"] = stok_akhir
        
        elif jenis == "RETURN":
            if stok_awal is not None and stok_akhir is not None:
                stok_harian[hari]["return"] += stok_awal - stok_akhir
                stok_harian[hari]["akhir"] = stok_akhir
        
        elif jenis== "VOID_PENJUALAN":
                stok_harian[hari]["void"] += abs(stok_akhir - stok_awal)
                stok_harian[hari]["akhir"] = stok_akhir

        elif jenis== "VOID_PEMBELIAN":
                stok_harian[hari]["void"] += abs(stok_awal - stok_akhir)
                stok_harian[hari]["akhir"] = stok_akhir

        elif jenis== "VOID_RETURN":
                stok_harian[hari]["void"] += abs(stok_akhir - stok_awal)
                stok_harian[hari]["akhir"] = stok_akhir

    return stok_harian

def bentuk_kartu_stok(stok_harian, bulan, tahun):
    """
    Generate a stock card (kartu stok) from daily stock data.

    Thus function converts the processed daily stock dictionary into
    a list of rows suitable for reporting. Each row contains both 
    display values (with "-" for empty) and rwa values for totals.

    Args:
        stok_harian (dict): Dictionary of daily stock movements from
            proses_stok_harian.
        bulan (int): Month number (1-12).
        tahun (int): Year number.
    
    Returns:
        list[dict]: List of dictionaries representing stock card rows,
        each containg:
            - "tanggal","awal", "masuk", "keluar", "rusak",
                "kantor", "return_supplier", "void", "akhir", 
                "hari_ini"
                plus *_val fields for raw numeric values.   
    """
    kartu = []
    saldo_sebelumnya = None
    for hari in range(1, monthrange(tahun, bulan)[1] + 1):
        data = stok_harian[hari]

        # nilai asli
        masuk_val = data["masuk"]
        keluar_val = data["keluar"] or 0
        awal_val = data["awal"] if data["awal"] is not None else (
            saldo_sebelumnya if saldo_sebelumnya is not None else 0)
        akhir_val = data["akhir"] if data["akhir"] is not None else awal_val

        # nilai tampilan
        awal = awal_val if (data["masuk"] or data["keluar"] or \
                            data["awal"] is not None) else "-"
        masuk = masuk_val if masuk_val != 0 else "-"
        keluar = keluar_val if keluar_val != 0 else "-"
        rusak = data["rusak"] if data["rusak"] != 0 else "-"
        kantor = data["kantor"] if data["kantor"] != 0 else "-"
        return_supplier = data["return"] if data["return"] != 0 else "-"
        akhir = akhir_val if (data["masuk"] or data["keluar"] or \
                              data["akhir"] is not None) else "-"

        void_val = data["void"]
        void = void_val if void_val != 0 else "-"

        kartu.append({
            "tanggal": hari,
            "awal": awal,
            "masuk": masuk,
            "keluar": keluar,
            "rusak": rusak,
            "kantor": kantor,
            "return_supplier": return_supplier,
            "void": void,
            "akhir": akhir,
            "hari_ini": data["hari_ini"],
            # simpan nilai asli untuk perhitungan total
            "awal_val": awal_val,
            "masuk_val": masuk_val,
            "keluar_val": keluar_val,
            "rusak_val": data["rusak"],
            "kantor_val": data["kantor"],
            "return_val": data["return"],
            "void_val": void_val,
            "akhir_val": akhir_val,
        })

        saldo_sebelumnya = akhir_val
    return kartu

def generate_kartu_stok(produk_id, bulan, tahun):
    """
    Generate a monthly stock card for a product.

    This function retrieves stock logs for the given product and month,
    calculates daily stock movements, and compiles totals for reporting.
    It includes totals for incoming, outgoing, damaged, office use,
    returns, void transactions, and ending balance.

    Args:
        produk_id (int): Product ID.
        bulan (int): Month number (1-12).
        tahun (int): Year number.
    
    Returns:
        dict: Dictionary containing:
            - "kartu": List of daily stock card rows.
            - "total_masuk", "total_keluar", "total_rusak",
              "total_kantor", "total_return", "total_void",
              "total_akhir" (int): Monthly totals.
            - "bulan", "tahun" (int): Period reference.
    """
    tanggal_awal = date(tahun, bulan, 1)

    # cari stok akhir bulan sebelumnya
    bulan_sebelumnya = bulan - 1
    tahun_sebelumnya = tahun
    if bulan_sebelumnya == 0:
        bulan_sebelumnya = 12
        tahun_sebelumnya -= 1

    tanggal_akhir_sebelumnya = date(
        tahun_sebelumnya, bulan_sebelumnya, monthrange(
            tahun_sebelumnya, bulan_sebelumnya)[1])
    last_log = LogStok.objects.filter(
        produk_id=produk_id,
        tanggal__lte=tanggal_akhir_sebelumnya
    ).order_by("-tanggal").first()

    saldo_awal_bulan = last_log.stok_akhir if last_log else 0

    # proses log bulan ini
    tanggal_akhir = date(tahun, bulan, monthrange(tahun, bulan)[1])
    logs = LogStok.objects.filter(
        produk_id=produk_id,
        tanggal__range=(tanggal_awal, tanggal_akhir)
    ).order_by("tanggal").values_list("tanggal", "stok_awal", 
                                      "stok_akhir", "jenis_perubahan")

    stok_harian = proses_stok_harian(logs, bulan, tahun, saldo_awal_bulan)
    kartu = bentuk_kartu_stok(stok_harian, bulan, tahun)

    total_masuk = sum([row["masuk_val"] for row in kartu])
    total_keluar = sum([row["keluar_val"] for row in kartu])
    total_rusak = sum([row["rusak_val"] for row in kartu])
    total_kantor = sum([row["kantor_val"] for row in kartu])
    total_return = sum([row["return_val"] for row in kartu])
    total_akhir = kartu[-1]["akhir_val"] if kartu else 0
    total_void = sum([row["void_val"] for row in kartu])

    return {
        "kartu": kartu,
        "total_masuk": total_masuk,
        "total_keluar": total_keluar,
        "total_rusak": total_rusak,
        "total_kantor": total_kantor,
        "total_return": total_return,
        "total_void": total_void,
        "total_akhir": total_akhir,
        "bulan": bulan,
        "tahun": tahun
    }

def get_produk_id_by_nama(nama_produk):
    """
    Retrieve product ID by product name.

    Args:
        nama_produk (str): Product name.
    
    Returns:
        int or None: Product ID if found, otherwise None.
    """
    produk = Produk.objects.filter(nama_produk=nama_produk).first()
    return produk.id_produk if produk else None

def get_stok_akhir_semua_produk(tanggal):
    """
    Retrieve ending stock for all products up to a given date.

    This function checks the latest stock log for each product
    up to the specified date and returns the ending stock.

    Args:
        tanggal (str or date): Date string in "YYYY-MM-DD" format
            or a date object.
    
    Returns:
        list[dict]: List of dictionaries containing:
            - "id" (int): Product ID.
            - "nama" (str): Product name.
            - "stok" (int): Ending stock.
        Empty list if date format is invalid.
    """
    try:
        tanggal_obj = datetime.strptime(str(
            tanggal).strip(), "%Y-%m-%d").date()
    except ValueError as e:
        print("[ERROR] Format tanggal tidak valid:", tanggal, e)
        return []
    hasil = []
    for produk in Produk.objects.all().order_by("nama_produk"):
        # Ambil log terakhir sampai tanggal itu (stok akhir sebenarnya)

        stok_log = LogStok.objects.filter(
            produk_id=produk.id_produk,
            tanggal__lte=tanggal_obj
        ).order_by("-tanggal", "-id_log").first()
        stok_akhir = stok_log.stok_akhir if stok_log else 0

        hasil.append({
            "id": produk.id_produk,
            "nama": produk.nama_produk,
            "stok": stok_akhir
        })
    return hasil

def koreksi_stok_berantai(produk, tanggal_mulai):
    """
    Correct sequential stock logs after a given date.

    This function recalculates stock balances for all logs
    after the specified date, ensuring consistency in stock
    movements. It adjusts stok_awal and stok_akhir based on
    previous balances.

    Args:
        produk (Produk): Product object.
        tanggal_mulai (date): Starting date for correction.
    
    Returns:
        None
    """
    logs = LogStok.objects.filter(
        produk=produk, tanggal__gt=tanggal_mulai).order_by("tanggal")
    stok_sebelumnya = LogStok.objects.filter(
        produk=produk, tanggal__lte=tanggal_mulai).order_by("-tanggal").first()
    stok_awal = stok_sebelumnya.stok_akhir if stok_sebelumnya else produk.stok

    for log in logs:
        log.stok_awal = stok_awal
        if log.jenis_perubahan == "MASUK":
            jumlah_masuk = log.stok_akhir - log.stok_awal
            log.stok_akhir = stok_awal + jumlah_masuk
        elif log.jenis_perubahan == "KELUAR":
            jumlah_keluar = log.stok_awal - log.stok_akhir
            log.stok_akhir = stok_awal - jumlah_keluar
        if log.stok_awal < 0 or log.stok_akhir < 0:
            print(f"[WARNING] Koreksi stok negatif untuk {
                produk.nama_produk} tanggal {log.tanggal}")
        log.save()
        stok_awal = log.stok_akhir

def cek_log_harian(produk_id, tanggal):
    """
    Retrieve daily stock logs for a product.

    Args:
        produk_id (int): Product ID.
        tanggal (str): Date string in "YYYY-MM-DD" format.
    
    Returns:
        QuerySet: Stock log entries for the given product and date,
        including related transaction and supplier information.
    """
    tanggal = datetime.strptime(tanggal.strip(), "%Y-%m-%d").date()
    return LogStok.objects.filter(
        produk_id=produk_id,
        tanggal=tanggal
    ).select_related("transaksi", "pembelian__supplier").values(
        "tanggal", "stok_awal", "stok_akhir", "jumlah", "jenis_perubahan", 
        "transaksi__nama_member", "pembelian__supplier__nama_supplier")

def cek_log_bulanan(produk_id, bulan_str):
    """
    Retrieve monthly stock logs for a product.

    Args:
        produk_id (int): Product ID.
        bulan_str (str): Month string in "YYYY-MM" format.
    
    Returns:
        QuerySet: Stock log entries for the given product and month,
        including related transaction and supplier information.
    """
    # bulan_str format "YYY-MM"
    tahun, bulan = map(int, bulan_str.split("-"))
    return (LogStok.objects.filter(
        produk_id=produk_id,
        tanggal__year=tahun,
        tanggal__month=bulan
    ).select_related("transaksi", "pembelian__supplier").values(
        "tanggal", "stok_awal", "stok_akhir", "jumlah", "jenis_perubahan", 
        "transaksi__nama_member", "pembelian__supplier__nama_supplier"))


def export_kartu_stok_excel(bulan, tahun):
    """
    Export monthly stock card data to Excel.

    Thus function generates an Excel workbook containing stock card
    sheets for each product. Each sheet includes daily stock movements,
    totals for the month, and formatted headers. If no products exist,
    a dummy sheet is created.

    Args:
        bulan (int): Month number (1-12).
        tahun (int): Year number.
    
    Returns:
        HttpResponse: Excel file response containing stock and data.
    """
    nama_bulan_map = {
        1: "Januari", 2: "Februari", 3: "Maret", 4: "April",
        5: "Mei", 6: "Juni", 7: "Juli", 8: "Agustus",
        9: "September", 10: "Oktober", 11: "November", 12: "Desember"
    }
    bulan_nama = nama_bulan_map.get(bulan, str(bulan))

    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = f'attachment; filename="kartu_stok_{
        bulan_nama}_{tahun}.xlsx"'

    produk_list = Produk.objects.order_by("nama_produk")

    with pd.ExcelWriter(response, engine="openpyxl") as writer:
        if not produk_list.exists():
            # buat sheet dummy agar workbook tidak kosong
            df = pd.DataFrame([["-", "-", "-", "-", "-"]],
                              columns=["Tanggal","Stok Awal","Masuk",
                                       "Keluar","Stok Akhir"])
            df.to_excel(writer, sheet_name="Dummy", index=False)
            ws = writer.sheets["Dummy"]
            ws.sheet_state = "visible"
        else:
            for produk in produk_list:
                hasil = generate_kartu_stok(produk.id_produk, bulan, tahun)
                df = pd.DataFrame(hasil["kartu"])[[
                    "tanggal", "awal", "masuk", "keluar","rusak","kantor",
                    "return_supplier", "void", "akhir"]]
                df = df.rename(columns={
                    "tanggal": "Tanggal",
                    "awal": "Stok Awal",
                    "masuk": "Masuk",
                    "keluar": "Keluar",
                    "rusak": "Rusak",
                    "kantor": "Kantor",
                    "return_supplier": "Return",
                    "void": "Void",
                    "akhir": "Stok Akhir"
                })

                # tambah baris total
                total_row = {
                    "Tanggal": f"Total Bulan {bulan_nama}",
                    "Stok Awal": "-",
                    "Masuk": hasil["total_masuk"],
                    "Keluar": hasil["total_keluar"],
                    "Rusak": hasil["total_rusak"],
                    "Kantor": hasil["total_kantor"],
                    "Return": hasil["total_return"],
                    "Void": hasil["total_void"],
                    "Stok Akhir": hasil["total_akhir"],
                }
                df = pd.concat([df, pd.DataFrame([total_row])], 
                               ignore_index=True)

                sheet_name = (produk.nama_produk or "Produk")[:31]
                df.to_excel(writer, sheet_name=sheet_name, index=False, 
                            startrow=4)

                ws = writer.sheets[sheet_name]
                ws.sheet_state = "visible"  # pastikan sheet tidak hidden

                # Judul
                ws.merge_cells(start_row=1, start_column=1, end_row=1, 
                               end_column=9)
                cell1 = ws.cell(row=1, column=1)
                cell1.value = f"Kartu Stok {produk.nama_produk}"
                cell1.font = Font(bold=True, size=14)
                cell1.alignment = Alignment(horizontal="center")

                # Bulan & Tahun
                ws.merge_cells(start_row=2, start_column=1, end_row=2, 
                               end_column=8)
                cell2 = ws.cell(row=2, column=1)
                cell2.value = f"Bulan: {bulan_nama}, Tahun: {tahun}"
                cell2.font = Font(size=12)
                cell2.alignment = Alignment(horizontal="center")

                # Auto-fit kolom
                for i, col in enumerate(ws.columns, 1):
                    max_length = 0
                    col_letter = get_column_letter(i)
                    for cell in col[3:]:  # mulai dari baris 4
                        if cell.value:
                            max_length = max(max_length, len(str(
                                cell.value)))
                    ws.column_dimensions[col_letter].width = max_length + 2
                ws.column_dimensions["A"].width = 10

    return response

def rollback_stok_penjualan(trx, alasan=""):
    """
    Roll back stock changes for a voided sales transaction.

    This function restores product stok by adding back quantities
    from the given sales transaction details. It also logs the
    void action in LogStock.

    Args:
        trx (TransaksiPenjualan): Sales transaction object.
        alasan (str, optional): Reason for rollback. Defaults to "".
    
    Returns:
        None
    """
    for detail in trx.detailpenjualan_set.all():
        produk = detail.produk
        if produk: # cek produk ada
            stok_awal = produk.stok
            qty_void = detail.jumlah
            produk.stok += detail.jumlah
            produk.save()

            #catat log
            LogStok.objects.create(
                produk=produk,
                tanggal=date.today(),
                stok_awal=stok_awal,
                stok_akhir=produk.stok,
                jumlah=qty_void,
                jenis_perubahan="VOID_PENJUALAN",
                status="CONFIRMED",
                keterangan=alasan or f"Void Penjualan #{trx.id_transaksi}"
            )

def rollback_stok_pembelian(trx, alasan=""):
    """
    Roll back stock changes for a voided purchase transaction.

    This function reduces product stok by subtracing quantities
    from the given purchase transaction details. It also logs the
    void action in LogStock.

    Args:
        trx (TransaksiPembelian): Purchase transaction object.
        alasan (str, optional): Reason for rollback. Defaults to "".
    
    Returns:
        None
    """
    for detail in trx.detailpembelian_set.all():
        try:
            produk = Produk.objects.get(kode_produk=detail.kode_produk)
        except Produk.DoesNotExist:
            continue  # kalau produk tidak ditemukan, skip
        qty_void = detail.qty
        stok_awal = produk.stok
        produk.stok -= qty_void
        produk.save()

        LogStok.objects.create(
            produk=produk,
            tanggal=date.today(),
            stok_awal=stok_awal,
            stok_akhir=produk.stok,
            jumlah=qty_void,
            jenis_perubahan="VOID_PEMBELIAN",
            status="CONFIRMED",
            keterangan=alasan or f"Void Pembelian #{trx.id_pembelian}"
        )

def rollback_stok_return(log, alasan=""):
    """
    Roll back stock changes for a voided return transaction.

    This function restore product stok by adding back quantities
    from the given return log. It also logs the void action in LogStock.

    Args:
        log (LogStok): Stock log entry representing the return.
        alasan (str, optional): Reason for rollback. Defaults to "".
    
    Returns:
        None
    """
    produk = log.produk
    if produk:
        qty_void = log.jumlah
        stok_awal = produk.stok
        produk.stok += qty_void
        produk.save()

        LogStok.objects.create(
            produk=produk,
            tanggal=date.today(),
            stok_awal=stok_awal,
            stok_akhir=produk.stok,
            jumlah=qty_void,
            jenis_perubahan="VOID_RETURN",
            status="CONFIRMED",
            keterangan=alasan or f"Void Return #{log.id_log}"
        )
