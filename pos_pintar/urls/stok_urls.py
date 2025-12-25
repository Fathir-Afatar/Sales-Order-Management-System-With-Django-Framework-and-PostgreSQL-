from django.urls import path
from pos_pintar.views import stok_views

urlpatterns = [
    path("rekap/", stok_views.rekap_stok_view, name="rekap_stok"),
    path("kartu/", stok_views.kartu_stok_view, name="kartu_stok"),
    path("ringkasan/", stok_views.ringkasan_stok_view, name="ringkasan_stok"),
    path("audit/<int:produk_id>/", stok_views.audit_log_harian_view, name="audit_log_harian"),
    path('export-rekap/', stok_views.export_rekap_excel, name="export_rekap_excel")
]