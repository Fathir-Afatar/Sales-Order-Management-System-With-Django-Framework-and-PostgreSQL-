from django.urls import path
from pos_pintar.views import laporan_views

urlpatterns = [
    path('laporan/', laporan_views.laporan_view, name='laporan'),
    path('laporan/penjualan/<int:id_transaksi>/',laporan_views.detail_penjualan, name="detail_penjualan"),
    path('laporan/member/export', laporan_views.export_laporan_member_excel, name="export_laporan_member_excel"),
]