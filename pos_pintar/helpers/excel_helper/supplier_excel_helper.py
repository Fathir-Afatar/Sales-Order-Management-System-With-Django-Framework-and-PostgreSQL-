# Third-party
import openpyxl

def build_helper_suppliers_excel(suppliers):
    """
    Create Excel Workbook contains supplier data.
    Args:
        suppliers (QuerySet): List of suppliers.
    Returns:
        Workbook: openpyxl Workbook ready to save.
    """
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Supplier"

    # Header kolom
    ws.append(["Kode Supplier", "Nama", "Alamat", "No HP"])

    # Isi data
    for supplier in suppliers:
        ws.append([
            supplier.kode_supplier,
            supplier.nama_supplier,
            supplier.alamat,
            supplier.no_hp
        ])

    return wb
