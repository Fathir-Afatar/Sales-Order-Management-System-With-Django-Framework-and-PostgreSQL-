from django.urls import path
from pos_pintar.views import product_views

urlpatterns = [
    path("", product_views.produk_list, name="produk_list"),
    path("log-harga/", product_views.log_harga_view, name="log_harga"),
    path("kartu-harga/", product_views.kartu_harga_view, name="kartu_harga"),
    path("tambah/", product_views.produk_form, name="produk_form"),
    path("edit/<int:pk>/", product_views.produk_form, name="produk_edit"),
    path("hapus/<int:pk>/", product_views.produk_delete, name="produk_delete"),
    path("detail/<int:pk>/", product_views.produk_detail, name="produk_detail"),
    path("import/", product_views.produk_import, name="produk_import"),
    path("export/products/", product_views.export_products_excel, name="export_products_excel"),
    path("paket/", product_views.paket_list, name="paket_list"),
    path("paket/form/", product_views.paket_form, name="paket_form"),
    path("paket/form/<int:id_paket>/", product_views.paket_form, name="paket_form_edit"),
    path("paket/hapus/<int:id_paket>/", product_views.hapus_paket, name="hapus_paket"),
]