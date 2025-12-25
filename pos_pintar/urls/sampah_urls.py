from django.urls import path
from pos_pintar.views import sampah_views

urlpatterns = [
    # modul sampah
    path("sampah/", sampah_views.sampah_view, name="sampah"),
    path("sampah/edit/<int:id_produk>/", sampah_views.edit_sampah, name="edit_sampah"),
]
