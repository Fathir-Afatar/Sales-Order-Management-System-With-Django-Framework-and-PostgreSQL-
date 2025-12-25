from django.urls import path
from pos_pintar.views import pembelian_views

urlpatterns = [
    path("", pembelian_views.pembelian_list, name="pembelian_list"),
    path("pembelian/form/", pembelian_views.pembelian_form, name="pembelian_form"),
    path("pembelian/konfirmasi/", pembelian_views.pembelian_konfirmasi, name="pembelian_konfirmasi"),
    path("pembelian/simpan/", pembelian_views.pembelian_simpan, name="pembelian_simpan"),
    path("pembelian/<int:pembelian_id>/detail/", pembelian_views.pembelian_detail, name="pembelian_detail"),
    path("pembelian/<int:pembelian_id>/koreksi/", pembelian_views.pembelian_koreksi, name="pembelian_koreksi"),
    path("pembelian/<int:pembelian_id>/flat-nota/", pembelian_views.pembelian_flat_nota, name="pembelian_flat_nota"),
]
