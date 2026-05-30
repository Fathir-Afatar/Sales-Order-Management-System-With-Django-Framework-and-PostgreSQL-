from django.urls import path
from pos_pintar.views import stok_views

urlpatterns = [
    path("rekap/", stok_views.rekap_stok_view, name="rekap_stok"),
    path("kartu/", stok_views.kartu_stok_view, name="kartu_stok"),
    path("ringkasan/", stok_views.ringkasan_stok_view, name="ringkasan_stok"),
    path("list/", stok_views.proses_stok_lain_list, name="proses_stok_list"),
    path("lain/", stok_views.proses_stok_lain_form, name="proses_stok_lain"),
    path("void/", stok_views.void_list_view, name="void_list"),
    path('form/', stok_views.void_form_view, name="void_form"),
    path('riwayat/', stok_views.riwayat_stok_list, name="riwayat_stok"),
    path("audit/<int:produk_id>/", stok_views.audit_log_harian_view, name="audit_log_harian"),
    path('export-rekap/', stok_views.export_rekap_excel, name="export_rekap_excel"),
    path("audit_bulanan/<int:produk_id>/", stok_views.audit_log_bulanan_view, name="audit_log_bulanan"),
    path("api/cari-produk/", stok_views.cari_produk_api, name="cari_produk_api"),
]