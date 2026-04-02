from django.urls import path
from pos_pintar.views import laporan_views
print("DEBUG: laporan_views file:", laporan_views.__file__)
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    # Laporan utama
    path("", laporan_views.laporan_base_view, name="laporan_base"),
    path("laporan/ringkasan/", laporan_views.laporan_ringkasan_view, name="laporan_ringkasan"),
    path("laporan/penjualan/", laporan_views.laporan_penjualan_view, name="laporan_penjualan"),
    path("laporan/pembelian/", laporan_views.laporan_pembelian_view, name="laporan_pembelian"),
    path("laporan/pengeluaran/", laporan_views.laporan_pengeluaran_view, name="laporan_pengeluaran"),
    path("laporan/pengeluaran", laporan_views.laporan_pengeluaran_export, name="laporan_pengeluaran_export"),
    path("laporan/member/", laporan_views.laporan_member_view, name="laporan_member"),
    path("laporan/member/table", laporan_views.laporan_member_table, name="laporan_member_table"),
    path("laporan/member/detail/<int:id_member>/", laporan_views.laporan_member_detail, name="laporan_member_detail"),
    path("laporan/produk/", laporan_views.laporan_produk_view, name="laporan_produk"),
    path("laporan/produk/table", laporan_views.laporan_produk_table, name="laporan_produk_table"),
    path("laporan/produk/detail/<int:id_produk>/", laporan_views.laporan_produk_detail, name="laporan_produk_detail"),
    path("laporan/supplier/", laporan_views.laporan_supplier_view, name="laporan_supplier"),
    path("laporan/supplier/table",laporan_views.laporan_supplier_table, name="laporan_supplier_table"),
    path("laporan/supplier/detail/<int:id_supplier>/", laporan_views.laporan_supplier_detail, name="laporan_supplier_detail"),

    path("laporan/stok/", laporan_views.laporan_stok_view, name="laporan_stok"),
    path("laporan/gizi/", laporan_views.laporan_gizi_view, name="laporan_gizi"),
    path("laporan/sampah/", laporan_views.laporan_sampah_view, name="laporan_sampah"),
    path("produk-detail/", laporan_views.laporan_produk_detail_view, name="laporan_produk_detail"),
    path("laporan/member/export/excel/", laporan_views.export_member_excel_view, name="export_member_excel"),
    path("lapiran/dataset/", laporan_views.dataset_index, name="dataset_index"),
    path("laporan/dataset-member/", laporan_views.dataset_member, name="dataset_member"),
    path("laporan/dataset-member/export/", laporan_views.export_dataset_member_excel, name="export_dataset_member_excel"),
    path("laporan/dataset-member-kategori-produk/", laporan_views.dataset_member_kategori_produk, name="dataset_member_kategori_produk"),
    path("laporan/dataset-member-kategori-produk/export/", laporan_views.export_dataset_member_kategori_produk_excel, name="export_dataset_member_kategori_produk_excel"),
    path("laporan/dataset-pengeluaran/", laporan_views.dataset_pengeluaran, name="dataset_pengeluaran"),
    path("laporan/pengeluaran/export/", laporan_views.export_dataset_pengeluaran_excel, name="export_dataset_pengeluaran_excel"),
    path("laporan/dataset-supplier/", laporan_views.dataset_supplier, name="dataset_supplier"),
    path("laporan/dataset-supplier/export/", laporan_views.export_dataset_supplier_excel, name="export_dataset_supplier_excel"),
    path("laporan/dataset-produk-kategori/", laporan_views.dataset_produk_kategori, name="dataset_produk_kategori"),
    path("laporan/dataset-produk-kategori/export", laporan_views.export_dataset_produk_kategori_excel, name="export_dataset_produk_kategori_excel"),
    path("laporan/dataset-produk-nama/", laporan_views.dataset_produk_nama, name="dataset_produk_nama"),
    path("laporan/dataset-produk-nama/export", laporan_views.export_dataset_produk_nama_excel, name="export_dataset_produk_nama_excel"),
    path("laporan/dataset-stok/", laporan_views.dataset_stok, name="dataset_stok"),
    path("laporan/dataset-stok/export", laporan_views.export_dataset_stok_excel, name="export_dataset_stok_excel"),
    path("laporan/cybermap/data/", laporan_views.cybermap_data, name="cybermap_data"),
    path("laporan/cybermap/", laporan_views.cybermap_view, name="cybermap_view"),
    path("laporan/barchart/", laporan_views.barchart_dashboard, name="barchart_dashboard"),
    #path("laporan/member/export/", laporan_views.laporan_member_export, name="laporan_member_export"),
    #path("laporan/produk/export/", laporan_views.laporan_produk_export, name="laporan_produk_export"),
    #path("laporan/supplier/export/", laporan_views.laporan_supplier_export, name="laporan_supplier_export"),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
