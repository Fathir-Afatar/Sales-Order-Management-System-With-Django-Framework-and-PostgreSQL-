# Third-party
import openpyxl

def build_helper_products_excel(products):
    """
    Create Excel Workbook contains produk data.
    Args:
        products (QuerySet): List of Produk.
    Returns:
        Workbook: openpyxl Workbook ready to save.
    """
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Products"

    # Header kolom
    ws.append([
        "Nama", "Kode", "Kategori", "Merk", "Harga Beli",
        "Harga Jual", "Selisih(Laba)", "% Margin", "Stok", "Berat"
    ])

    # Isi data
    for produk in products:
        ws.append([
            produk.nama_produk,
            produk.kode_produk,
            produk.kategori_produk,
            produk.merk,
            produk.harga_beli,
            produk.harga_jual,
            produk.selisih,
            produk.margin,
            produk.stok,
            produk.berat
        ])

    return wb
