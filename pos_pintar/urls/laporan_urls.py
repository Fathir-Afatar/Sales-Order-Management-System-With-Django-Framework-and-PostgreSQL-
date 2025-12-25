from django.urls import path
from pos_pintar.views import laporan_views
print("DEBUG: laporan_views file:", laporan_views.__file__)


urlpatterns = [
    # Laporan utama
    path("", laporan_views.laporan_base_view, name="laporan_base"),
    path("laporan/ringkasan/", laporan_views.laporan_ringkasan_view, name="laporan_ringkasan"),
    path("laporan/penjualan/", laporan_views.laporan_penjualan_view, name="laporan_penjualan"),
    path("laporan/pembelian/", laporan_views.laporan_pembelian_view, name="laporan_pembelian"),
    path("laporan/pengeluaran/", laporan_views.laporan_pengeluaran_view, name="laporan_pengeluaran"),
    path("laporan/stok/", laporan_views.laporan_stok_view, name="laporan_stok"),
    path("laporan/gizi/", laporan_views.laporan_gizi_view, name="laporan_gizi"),
    path("laporan/sampah/", laporan_views.laporan_sampah_view, name="laporan_sampah"),
    path("produk-detail/", laporan_views.laporan_produk_detail_view, name="laporan_produk_detail"),
    path("export-member-excel/<str:start_date>/<str:end_date>/", laporan_views.export_transaksi_excel, name="export_member_excel"),
]
