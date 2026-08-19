# Standard library
import openpyxl
from openpyxl.styles import Font, Alignment # type:ignore
from openpyxl.utils import get_column_letter # type: ignore
from openpyxl.styles import Font

# Django
from django.db.models import Sum, F

# Local application
from pos_pintar.models import LogStok
from pos_pintar.services.stok_services import generate_kartu_stok

def build_helper_rekap_stok_excel(produk_list, tanggal_obj_awal, tanggal_obj_akhir):
    """
    Create Excel Workbook contains stock recap.
    Args:
        Products (QuerySet): list of products.
    Returns:
        Workbook: openpyxl Workbook ready to save.
    """
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Rekap Stok"

    judul = f"Rekap Perubahan Stok - Periode {tanggal_obj_awal.strftime('%d %B %Y')} - {tanggal_obj_akhir.strftime('%d %B %Y')}"
    ws.append([judul])
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=9)
    ws["A1"].font = Font(bold=True, size=12)

    hasil = []
    for produk in produk_list:
        logs = LogStok.objects.filter(
            produk=produk,
            tanggal__range=[tanggal_obj_awal, tanggal_obj_akhir]
        ).order_by("tanggal", "id_log")

        first_log = logs.first()
        stok_awal = first_log.stok_awal if first_log else 0

        last_log = logs.last()
        stok_akhir = last_log.stok_akhir if last_log else stok_awal

        keluar = logs.filter(jenis_perubahan__iexact="KELUAR").aggregate(
            total=Sum(F("stok_awal") - F("stok_akhir"))
        )["total"] or 0

        masuk = logs.filter(jenis_perubahan__iexact="MASUK").aggregate(
            total=Sum(F("stok_akhir") - F("stok_awal"))
        )["total"] or 0

        rusak = logs.filter(jenis_perubahan__iexact="RUSAK").aggregate(
            total=Sum(F("stok_awal") - F("stok_akhir"))
        )["total"] or 0

        kantor = logs.filter(jenis_perubahan__iexact="KANTOR").aggregate(
            total=Sum(F("stok_awal") - F("stok_akhir"))
        )["total"] or 0

        return_supplier = logs.filter(jenis_perubahan__iexact="RETURN").aggregate(
            total=Sum("jumlah"))["total"] or 0

        void_penjualan = logs.filter(jenis_perubahan="VOID_PENJUALAN").aggregate(
            total=Sum("jumlah"))["total"] or 0
        void_pembelian = logs.filter(jenis_perubahan="VOID_PEMBELIAN").aggregate(
            total=Sum("jumlah"))["total"] or 0
        void_return = logs.filter(jenis_perubahan="VOID_RETURN").aggregate(
            total=Sum("jumlah"))["total"] or 0

        void_total = void_penjualan + void_pembelian + void_return

        hasil.append({
            "nama": produk.nama_produk,
            "stok_awal": stok_awal,
            "masuk": masuk,
            "keluar": keluar,
            "rusak": rusak,
            "kantor": kantor,
            "return_supplier": return_supplier,
            "void_total": void_total,
            "stok_akhir": stok_akhir
        })

    # ringkasan total
    jumlah_produk = len(hasil)
    total_awal = sum(item["stok_awal"] for item in hasil)
    total_masuk = sum(item["masuk"] for item in hasil)
    total_keluar = sum(item["keluar"] for item in hasil)
    total_rusak = sum(item["rusak"] for item in hasil)
    total_kantor = sum(item["kantor"] for item in hasil)
    total_return = sum(item["return_supplier"] for item in hasil)
    total_void = sum(item["void_total"] for item in hasil)
    total_akhir = sum(item["stok_akhir"] for item in hasil)

    ws.append([])
    ws.append([
        f"Total Product: {jumlah_produk}",
        f"Stok Awal: {total_awal}",
        f"Masuk: {total_masuk}",
        f"Keluar: {total_keluar}",
        f"Rusak: {total_rusak}",
        f"Kantor: {total_kantor}",
        f"Return: {total_return}",
        f"Void: {total_void}",
        f"Stok Akhir: {total_akhir}"
    ])
    for cell in ws[3]:
        cell.font = Font(bold=True)

    ws.append([])
    ws.append(["Nama Produk", "Stok Awal", "Masuk", "Keluar","Rusak",
               "Kantor", "Return", "Void", "Stok Akhir"])
    for cell in ws[5]:
        cell.font = Font(bold=True)

    for item in hasil:
        ws.append([
            item["nama"],
            item["stok_awal"],
            item["masuk"],
            item["keluar"],
            item["rusak"],
            item["kantor"],
            item["return_supplier"],
            item["void_total"],
            item["stok_akhir"]
        ])

    return wb

def build_helper_export_kartu_stok_excel(produk_list, bulan, tahun, bulan_nama):
    """
    Create Excel Workbook contains stock card each product.
    Args:
        Products (QuerySet): list of products.
    Returns:
        Workbook: openpyxl Workbook ready to save.
    """
    wb = openpyxl.Workbook()
    # hapus sheet default
    wb.remove(wb.active)

    if not produk_list.exists():
        ws = wb.create_sheet("Dummy")
        ws.append(["Tanggal","Stok Awal","Masuk","Keluar","Stok Akhir"])
        ws.append(["-", "-", "-", "-", "-"])
    else:
        for produk in produk_list:
            hasil = generate_kartu_stok(produk.id_produk, bulan, tahun)
            ws = wb.create_sheet((produk.nama_produk or "Produk")[:31])

            # Judul
            ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=9)
            cell1 = ws.cell(row=1, column=1)
            cell1.value = f"Kartu Stok {produk.nama_produk}"
            cell1.font = Font(bold=True, size=14)
            cell1.alignment = Alignment(horizontal="center")

            # Bulan & Tahun
            ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=8)
            cell2 = ws.cell(row=2, column=1)
            cell2.value = f"Bulan: {bulan_nama}, Tahun: {tahun}"
            cell2.font = Font(size=12)
            cell2.alignment = Alignment(horizontal="center")

            # Header
            ws.append([
                "Tanggal","Stok Awal","Masuk","Keluar","Rusak",
                "Kantor","Return","Void","Stok Akhir"
            ])

            # Isi data
            for row in hasil["kartu"]:
                ws.append([
                    row["tanggal"], row["awal"], row["masuk"], row["keluar"],
                    row["rusak"], row["kantor"], row["return_supplier"],
                    row["void"], row["akhir"]
                ])

            # Total
            ws.append([
                f"Total Bulan {bulan_nama}", "-", hasil["total_masuk"],
                hasil["total_keluar"], hasil["total_rusak"], hasil["total_kantor"],
                hasil["total_return"], hasil["total_void"], hasil["total_akhir"]
            ])

            # Auto-fit kolom
            for i, col in enumerate(ws.columns, 1):
                max_length = 0
                col_letter = get_column_letter(i)
                for cell in col:
                    if cell.value:
                        max_length = max(max_length, len(str(cell.value)))
                ws.column_dimensions[col_letter].width = max_length + 2
            ws.column_dimensions["A"].width = 10

    return wb
