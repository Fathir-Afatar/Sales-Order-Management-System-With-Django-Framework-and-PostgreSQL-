from django.urls import path
from pos_pintar.views import gizi_views

urlpatterns = [
    # modul gizi
    path("gizi/", gizi_views.gizi_view, name="gizi"),
    path("gizi/edit/<int:id_produk>/", gizi_views.edit_gizi, name="edit_gizi"),
]