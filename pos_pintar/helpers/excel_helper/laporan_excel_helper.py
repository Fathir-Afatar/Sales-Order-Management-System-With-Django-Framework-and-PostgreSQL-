# Third-party
import openpyxl
import pandas as pd
from openpyxl.styles import Font, Alignment # type: ignore

# Django
from django.http import HttpResponse

def helper_export_pengeluaran_excel(judul, data, start_date_obj, end_date_obj):
    """
    Generate Excel file for dataset member report.

    Args:
        judul: Title of file        
        dataset (list[dict]): Data result query  laporan_services.get_pengeluaran_ringkasan.
        start_date_obj : Start of date (key).
        end_date_obj : End of date (key).

    Returns:
        HttpResponse: Excel file response.
    """
    # Buat workbook
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Pengeluaran"

    # Tulis judul
    ws.merge_cells("A1:D1")
    cell = ws["A1"]
    cell.value = judul
    cell.font = Font(size=14, bold=True)
    cell.alignment = Alignment(horizontal="center")

    # Header tabel
    headers = ["Akun", "Deskripsi", "Kategori", "Catatan", "Total"]
    ws.append(headers)

    # Data
    for p in data:
        ws.append([
            p["category__account__name"],
            p["category__account__description"],
            p["category__name"],
            p.get("note", ""),
            p["total"]
        ])

    # Response
    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    filename = f"pengeluaran_{start_date_obj.strftime('%Y%m%d')}_{end_date_obj.strftime('%Y%m%d')}.xlsx"
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    wb.save(response)
    return response

def helper_export_member_excel(data, bulan_str, tahun_str, start_date, end_date):
    """
    Generate Excel file for dataset member report.

    Args:
        dataset (list[dict]): Data result query laporan_services.get_dataset_member.
        months (list[tuple]): List month (key, label).
        year_int (int): Year filter.
        tipe (str, optional): Filter type member.
        ranting (str, optional): Filter branch member.

    Returns:
        HttpResponse: Excel file response.
    """
    df = pd.DataFrame(data)

    response = HttpResponse(content_type="application/vnd.ms-excel")
    filename = f"laporan_member_{start_date}_{end_date}.xlsx"
    response["Content-Disposition"] = f"attachment; filename={filename}"

    with pd.ExcelWriter(response, engine="openpyxl") as writer:
        df.to_excel(writer, sheet_name="Laporan", index=False, startrow=2)
        ws = writer.sheets["Laporan"]

        judul = f"Laporan Penjualan Member {bulan_str} {tahun_str}"
        end_col = max(1, len(df.columns))  # aman meski df kosong
        ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=end_col)

        cell = ws.cell(row=1, column=1)
        cell.value = judul
        cell.font = cell.font.copy(bold=True, size=14)
        cell.alignment = cell.alignment.copy(horizontal="center")

    return response

def helper_export_dataset_member_excel(dataset, months, year_int, tipe=None, ranting=None):
    """
    Generate Excel file for dataset member report.

    Args:
        dataset (list[dict]): Data result query laporan_services.get_dataset_member.
        months (list[tuple]): List month (key, label).
        year_int (int): Year filter.
        tipe (str, optional): Filter type member.
        ranting (str, optional): Filter branch member.

    Returns:
        HttpResponse: Excel file response.
    """
    # workbook tetap dibuat, tapi kalau dataset kosong → file kosong
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = f"Dataset Member {year_int if year_int else ''}"

    # header identitas
    headers_top = ["Kode", "Nama", "Influencer", "Tipe", "Ranting"]
    for i, h in enumerate(headers_top, start=1):
        ws.merge_cells(start_row=1, start_column=i, end_row=2, end_column=i)
        ws.cell(row=1, column=i).value = h

    # header bulan sesuai filter
    col_index = len(headers_top) + 1
    for _, label in months:
        ws.merge_cells(start_row=1, start_column=col_index, end_row=1, end_column=col_index+3)
        ws.cell(row=1, column=col_index).value = label
        ws.cell(row=2, column=col_index).value = "Qty"
        ws.cell(row=2, column=col_index+1).value = "Belanja"
        ws.cell(row=2, column=col_index+2).value = "Kontribusi"
        ws.cell(row=2, column=col_index+3).value = "Luar"
        col_index += 4

    # grand total
    ws.merge_cells(start_row=1, start_column=col_index, end_row=1, end_column=col_index+3)
    ws.cell(row=1, column=col_index).value = "Grand Total"
    ws.cell(row=2, column=col_index).value = "Qty"
    ws.cell(row=2, column=col_index+1).value = "Belanja"
    ws.cell(row=2, column=col_index+2).value = "Kontribusi"
    ws.cell(row=2, column=col_index+3).value = "Luar"

    # isi dataset kalau ada
    row_index = 3
    for row in dataset:
        ws.cell(row=row_index, column=1).value = row["kode_member"]
        ws.cell(row=row_index, column=2).value = row["nama"]
        ws.cell(row=row_index, column=3).value = row["influencer"]
        ws.cell(row=row_index, column=4).value = row["tipe"]
        ws.cell(row=row_index, column=5).value = row["ranting"]

        col_index = 6
        for bulan, _ in months:
            bulan_data = row["bulan"][bulan]
            ws.cell(row=row_index, column=col_index).value = bulan_data["qty"]
            ws.cell(row=row_index, column=col_index+1).value = bulan_data["belanja"]
            ws.cell(row=row_index, column=col_index+2).value = bulan_data["kontribusi"]
            ws.cell(row=row_index, column=col_index+3).value = bulan_data["luar"]
            col_index += 4

        ws.cell(row=row_index, column=col_index).value = row["grand"]["qty"]
        ws.cell(row=row_index, column=col_index+1).value = row["grand"]["belanja"]
        ws.cell(row=row_index, column=col_index+2).value = row["grand"]["kontribusi"]
        ws.cell(row=row_index, column=col_index+3).value = row["grand"]["luar"]

        row_index += 1

    # response
    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    filename = f"dataset_member_{year_int if year_int else 'filtered'}.xlsx"
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    wb.save(response)
    return response

def helper_export_dataset_member_kategori_produk_excel(year, kategori_list, dataset, tipe=None, ranting=None):
    """
    Generate Excel file for dataset member report with product category.

    Args:
        dataset (list[dict]): Data result query laporan_services.get_dataset_member_kategori_produk.
        year (int): Year.
        tipe (str, optional): Filter type of  member.
        ranting (str, optional): Filter branch of member.

    Returns:
        HttpResponse: Excel file response.
    """
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = f"Dataset Member Kategori Produk {year}"

    # Header identitas
    headers_top = ["Kode", "Nama", "Influencer", "Tipe", "Ranting"]
    for i, h in enumerate(headers_top, start=1):
        ws.merge_cells(start_row=1, start_column=i, end_row=2, end_column=i)
        ws.cell(row=1, column=i).value = h

    col_index = len(headers_top) + 1

    # Header kategori produk
    for kat in kategori_list:
        ws.merge_cells(start_row=1, start_column=col_index, end_row=1, end_column=col_index+2)
        ws.cell(row=1, column=col_index).value = kat

        ws.cell(row=2, column=col_index).value = "Qty"
        ws.cell(row=2, column=col_index+1).value = "Belanja"
        ws.cell(row=2, column=col_index+2).value = "Kontribusi"

        col_index += 3

    # Grand total
    ws.merge_cells(start_row=1, start_column=col_index, end_row=1, end_column=col_index+2)
    ws.cell(row=1, column=col_index).value = "Grand Total"
    ws.cell(row=2, column=col_index).value = "Qty"
    ws.cell(row=2, column=col_index+1).value = "Belanja"
    ws.cell(row=2, column=col_index+2).value = "Kontribusi"

    # === ISI DATASET ===
    row_index = 3
    for row in dataset:
        # identitas member
        ws.cell(row=row_index, column=1).value = row["kode_member"]
        ws.cell(row=row_index, column=2).value = row["nama"]
        ws.cell(row=row_index, column=3).value = row["influencer"]
        ws.cell(row=row_index, column=4).value = row["tipe"]
        ws.cell(row=row_index, column=5).value = row["ranting"]

        col_index = 6
        for kat in kategori_list:
            kat_data = row["kategori"][kat]
            ws.cell(row=row_index, column=col_index).value = kat_data["qty"]
            ws.cell(row=row_index, column=col_index+1).value = kat_data["belanja"]
            ws.cell(row=row_index, column=col_index+2).value = kat_data["kontribusi"]
            col_index += 3

        # grand total
        ws.cell(row=row_index, column=col_index).value = row["grand"]["qty"]
        ws.cell(row=row_index, column=col_index+1).value = row["grand"]["belanja"]
        ws.cell(row=row_index, column=col_index+2).value = row["grand"]["kontribusi"]

        row_index += 1

    # Response
    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    filename = f"dataset_member_kategori_produk_{year}.xlsx"
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    wb.save(response)
    return response

def helper_export_dataset_pengeluaran_excel(year_int, months, dataset):
    """
    Generate Excel file for dataset expense report.

    Args:
        dataset (list[dict]): Data result query laporan_services.get_dataset_pengeluaran.
        months (list[tuple]): List month (key, label).
        year_int (int): Year filter.

    Returns:
        HttpResponse: Excel file response.
    """
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = f"Dataset Pengeluaran {year_int if year_int else ''}"

    # Header identitas
    headers_top = ["Akun", "Deskripsi", "Kategori"]
    for i, h in enumerate(headers_top, start=1):
        ws.merge_cells(start_row=1, start_column=i, end_row=2, end_column=i)
        ws.cell(row=1, column=i).value = h

    col_index = len(headers_top) + 1

    # Header bulan
    for _, label in months:
        ws.merge_cells(start_row=1, start_column=col_index, end_row=1, end_column=col_index)
        ws.cell(row=1, column=col_index).value = label
        ws.cell(row=2, column=col_index).value = "Amount"
        col_index += 1

    # Grand total
    ws.merge_cells(start_row=1, start_column=col_index, end_row=1, end_column=col_index)
    ws.cell(row=1, column=col_index).value = "Grand Total"
    ws.cell(row=2, column=col_index).value = "Amount"

    # === ISI DATASET ===
    row_index = 3
    for row in dataset:
        ws.cell(row=row_index, column=1).value = row["akun"]
        ws.cell(row=row_index, column=2).value = row["deskripsi"]
        ws.cell(row=row_index, column=3).value = row["kategori"]

        col_index = 4
        for bulan, _ in months:
            ws.cell(row=row_index, column=col_index).value = row["bulan"][bulan]["amount"]
            col_index += 1

        ws.cell(row=row_index, column=col_index).value = row["grand"]["amount"]
        row_index += 1

    # Response
    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    filename = f"dataset_pengeluaran_{year_int if year_int else ''}.xlsx"
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    wb.save(response)
    return response

def helper_export_dataset_supplier_excel(year_int, months, dataset):
    """
    Generate Excel file for dataset supplier report.

    Args:
        dataset (list[dict]): Data result query laporan_services.get_dataset_supplier.
        months (list[tuple]): List month (key, label).
        year_int (int): Year filter.

    Returns:
        HttpResponse: Excel file response.
    """
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = f"Dataset Supplier {year_int}"

    # Header identitas
    headers_top = ["Nama Supplier", "Alamat", "No HP"]
    for i, h in enumerate(headers_top, start=1):
        ws.merge_cells(start_row=1, start_column=i, end_row=2, end_column=i)
        ws.cell(row=1, column=i).value = h

    col_index = len(headers_top) + 1

    # Header bulan
    for _, label in months:
        ws.merge_cells(start_row=1, start_column=col_index, end_row=1, end_column=col_index+1)
        ws.cell(row=1, column=col_index).value = label

        ws.cell(row=2, column=col_index).value = "Qty"
        ws.cell(row=2, column=col_index+1).value = "Jumlah"

        col_index += 2

    # Grand total
    ws.merge_cells(start_row=1, start_column=col_index, end_row=1, end_column=col_index+1)
    ws.cell(row=1, column=col_index).value = "Grand Total"
    ws.cell(row=2, column=col_index).value = "Qty"
    ws.cell(row=2, column=col_index+1).value = "Jumlah"

    # === ISI DATASET ===
    row_index = 3
    for row in dataset:
        ws.cell(row=row_index, column=1).value = row["nama_supplier"]
        ws.cell(row=row_index, column=2).value = row["alamat"]
        ws.cell(row=row_index, column=3).value = row["no_hp"]

        col_index = 4
        for bulan, _ in months:
            bulan_data = row["bulan"][bulan]
            ws.cell(row=row_index, column=col_index).value = bulan_data["qty"]
            ws.cell(row=row_index, column=col_index+1).value = bulan_data["jumlah"]
            col_index += 2

        ws.cell(row=row_index, column=col_index).value = row["grand"]["qty"]
        ws.cell(row=row_index, column=col_index+1).value = row["grand"]["jumlah"]

        row_index += 1

    # Response
    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    filename = f"dataset_supplier_{year_int}.xlsx"
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    wb.save(response)
    return response

def helper_export_dataset_produk_kategori_excel(year_int, months, dataset):
    """
    Generate Excel file for dataset product per category report.

    Args:
        dataset (list[dict]): Data result query laporan_services.get_dataset_produk_kategori.
        months (list[tuple]): List month (key, label).
        year_int (int): Year filter.

    Returns:
        HttpResponse: Excel file response.
    """
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = f"Dataset Produk Kategori {year_int}"

    # Header identitas
    ws.merge_cells(start_row=1, start_column=1, end_row=2, end_column=1)
    ws.cell(row=1, column=1).value = "Kategori Produk"

    col_index = 2

    # Header bulan
    for _, label in months:
        ws.merge_cells(start_row=1, start_column=col_index, end_row=1, end_column=col_index+2)
        ws.cell(row=1, column=col_index).value = label

        ws.cell(row=2, column=col_index).value = "Qty"
        ws.cell(row=2, column=col_index+1).value = "Jumlah"
        ws.cell(row=2, column=col_index+2).value = "Laba"

        col_index += 3

    # Grand total
    ws.merge_cells(start_row=1, start_column=col_index, end_row=1, end_column=col_index+2)
    ws.cell(row=1, column=col_index).value = "Grand Total"
    ws.cell(row=2, column=col_index).value = "Qty"
    ws.cell(row=2, column=col_index+1).value = "Jumlah"
    ws.cell(row=2, column=col_index+2).value = "Laba"

    # === ISI DATASET ===
    row_index = 3
    for row in dataset:
        ws.cell(row=row_index, column=1).value = row["kategori"]

        col_index = 2
        for bulan, _ in months:
            bulan_data = row["bulan"][bulan]
            ws.cell(row=row_index, column=col_index).value = bulan_data["qty"]
            ws.cell(row=row_index, column=col_index+1).value = bulan_data["jumlah"]
            ws.cell(row=row_index, column=col_index+2).value = bulan_data["laba"]
            col_index += 3

        ws.cell(row=row_index, column=col_index).value = row["grand"]["qty"]
        ws.cell(row=row_index, column=col_index+1).value = row["grand"]["jumlah"]
        ws.cell(row=row_index, column=col_index+2).value = row["grand"]["laba"]

        row_index += 1

    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    filename = f"dataset_produk_kategori_{year_int}.xlsx"
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    wb.save(response)
    return response

def helper_export_dataset_produk_nama_excel(year_int, months, dataset):
    """
    Generate Excel file for dataset product report.

    Args:
        dataset (list[dict]): Data result query laporan_services.get_dataset_produk_nama.
        months (list[tuple]): List month (key, label).
        year_int (int): Year filter.

    Returns:
        HttpResponse: Excel file response.
    """
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = f"Dataset Produk Nama {year_int}"

    # Header identitas
    ws.merge_cells(start_row=1, start_column=1, end_row=2, end_column=1)
    ws.cell(row=1, column=1).value = "Nama Produk"

    col_index = 2

    # Header bulan
    for _, label in months:
        ws.merge_cells(start_row=1, start_column=col_index, end_row=1, end_column=col_index+2)
        ws.cell(row=1, column=col_index).value = label

        ws.cell(row=2, column=col_index).value = "Qty"
        ws.cell(row=2, column=col_index+1).value = "Jumlah"
        ws.cell(row=2, column=col_index+2).value = "Laba"

        col_index += 3

    # Grand total
    ws.merge_cells(start_row=1, start_column=col_index, end_row=1, end_column=col_index+2)
    ws.cell(row=1, column=col_index).value = "Grand Total"
    ws.cell(row=2, column=col_index).value = "Qty"
    ws.cell(row=2, column=col_index+1).value = "Jumlah"
    ws.cell(row=2, column=col_index+2).value = "Laba"

    # === ISI DATASET ===
    row_index = 3
    for row in dataset:
        ws.cell(row=row_index, column=1).value = row["nama_produk"]

        col_index = 2
        for bulan, _ in months:
            bulan_data = row["bulan"][bulan]
            ws.cell(row=row_index, column=col_index).value = bulan_data["qty"]
            ws.cell(row=row_index, column=col_index+1).value = bulan_data["jumlah"]
            ws.cell(row=row_index, column=col_index+2).value = bulan_data["laba"]
            col_index += 3

        ws.cell(row=row_index, column=col_index).value = row["grand"]["qty"]
        ws.cell(row=row_index, column=col_index+1).value = row["grand"]["jumlah"]
        ws.cell(row=row_index, column=col_index+2).value = row["grand"]["laba"]

        row_index += 1

    # Response
    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    filename = f"dataset_produk_nama_{year_int}.xlsx"
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    wb.save(response)
    return response

def helper_export_dataset_stok_excel(year_int, months, dataset):
    """
    Generate Excel file for dataset stock movement report.

    Args:
        dataset (list[dict]): Data result query laporan_services.get_dataset_stok.
        months (list[tuple]): List month (key, label).
        year_int (int): Year filter.

    Returns:
        HttpResponse: Excel file response.
    """
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = f"Dataset Stok {year_int}"

    # Header identitas
    ws.merge_cells(start_row=1, start_column=1, end_row=2, end_column=1)
    ws.cell(row=1, column=1).value = "Nama Produk"

    col_index = 2

    # Header bulan
    for _, label in months:
        ws.merge_cells(start_row=1, start_column=col_index, end_row=1, end_column=col_index+6)
        ws.cell(row=1, column=col_index).value = label

        ws.cell(row=2, column=col_index).value = "Awal"
        ws.cell(row=2, column=col_index+1).value = "Masuk"
        ws.cell(row=2, column=col_index+2).value = "Keluar"
        ws.cell(row=2, column=col_index+3).value = "Rusak"
        ws.cell(row=2, column=col_index+4).value = "Kantor"
        ws.cell(row=2, column=col_index+5).value = "Return"
        ws.cell(row=2, column=col_index+6).value = "Akhir"

        col_index += 7

    # === ISI DATASET ===
    row_index = 3
    for row in dataset:
        ws.cell(row=row_index, column=1).value = row["nama_produk"]

        col_index = 2
        for bulan, _ in months:
            bulan_data = row["bulan"][bulan]
            ws.cell(row=row_index, column=col_index).value = bulan_data["awal"]
            ws.cell(row=row_index, column=col_index+1).value = bulan_data["masuk"]
            ws.cell(row=row_index, column=col_index+2).value = bulan_data["keluar"]
            ws.cell(row=row_index, column=col_index+3).value = bulan_data["rusak"]
            ws.cell(row=row_index, column=col_index+4).value = bulan_data["kantor"]
            ws.cell(row=row_index, column=col_index+5).value = bulan_data["return"]         
            ws.cell(row=row_index, column=col_index+6).value = bulan_data["akhir"]
            col_index += 7

        row_index += 1

    # Response
    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    filename = f"dataset_stok_{year_int}.xlsx"
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    wb.save(response)
    return response