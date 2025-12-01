from django.urls import path
from pos_pintar.views import product_views

urlpatterns = [
    path("", product_views.produk_list, name="produk_list"),
    path("tambah/", product_views.produk_form, name="produk_form"),
    path("edit/<int:pk>/", product_views.produk_form, name="produk_edit"),
    path("hapus/<int:pk>/", product_views.produk_delete, name="produk_delete"),
    path("import/", product_views.produk_import, name="produk_import"),
    path("export/products/", product_views.export_products_excel, name="export_products_excel"),
]