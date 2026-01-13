from django.urls import path
from pos_pintar.views import penjualan_views

urlpatterns = [
    path('transaksi/', penjualan_views.penjualan_view, name='transaksi_penjualan'),
    path('tambah/', penjualan_views.tambah_ke_keranjang_view, name='tambah_ke_keranjang'),
    path('simpan/', penjualan_views.simpan_penjualan_view, name='simpan_penjualan'),
    path('riwayat/', penjualan_views.riwayat_penjualan_view, name='riwayat_penjualan'),
    path('hapus/', penjualan_views.hapus_produk_view, name='hapus_produk'),
    path('reset/', penjualan_views.reset_transaksi_view, name='reset_transaksi_view'),
    path('penjualan/preview/<int:transaksi_id>/', penjualan_views.preview_nota_view, name='preview_nota'),
    path('penjualan/cetak/<int:transaksi_id>/', penjualan_views.cetak_nota_view, name='cetak_nota'),
    path('nota/<int:transaksi_id>/download-image/', penjualan_views.download_nota_as_image, name='download_nota_image'),
    path('penjualan/transaksi-luar', penjualan_views.transaksi_luar_list_view, name='transaksi_luar_penjualan'),
    path('penjualan/transaksi-luar/riwayat/', penjualan_views.transaksi_luar_list_view, name='riwayat_transaksi_luar'),
    path('penjualan/transaksi-luar/tambah/', penjualan_views.transaksi_luar_create_view, name='transaksi_luar_create'),
    path('penjualan/transaksi_luar/export/', penjualan_views.transaksi_luar_export_excel, name='transaksi_luar_export_excel'),
]