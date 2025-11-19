from django.urls import path, include
from django.shortcuts import redirect
from pos_pintar.views.beranda_views import beranda_view
from . import views
from pos_pintar.views.nota_views import nota_json

def home_redirect(requests):
    return redirect('/member/')
# url untuk semua modul, bukan fungsi atau link didalam modul
urlpatterns = [
    path('', beranda_view, name='beranda'),
    path('api/nota/<int:transaksi_id>/', nota_json, name='nota_json'),
    path('member/', include('pos_pintar.urls.member_urls')),
    path('supplier/', include('pos_pintar.urls.supplier_urls')),
    path('pengeluaran/', include('pos_pintar.urls.pengeluaran_urls')),
    path('produk/', include('pos_pintar.urls.produk_urls')),
    path('pembelian/', include('pos_pintar.urls.pembelian_urls')),
    path('stok/', include('pos_pintar.urls.stok_urls')),
    path('penjualan/', include('pos_pintar.urls.penjualan_urls')),
    path('debug/', include('pos_pintar.urls.debug_urls')),
    path('pengaturan/', include('pos_pintar.urls.pengaturan_urls')),
    path('laporan/', include('pos_pintar.urls.laporan_urls')),
]