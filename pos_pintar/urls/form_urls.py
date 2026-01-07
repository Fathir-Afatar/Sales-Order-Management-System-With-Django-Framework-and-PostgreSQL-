from django.urls import path
from pos_pintar.views import form_penjualan

urlpatterns = [
    path("form/", form_penjualan.form_penjualan, name="form_penjualan"),
    path("status/", form_penjualan.status_transaksi, name="status_transaksi"),
    path("status/<int:pk>/selesai/", form_penjualan.tandai_selesai, name="tandai_selesai"),
    path("update/<int:pk>/", form_penjualan.update_transaksi, name="update_transaksi"),
    path("laporan/", form_penjualan.laporan_transaksi, name="laporan_transaksi"),
]