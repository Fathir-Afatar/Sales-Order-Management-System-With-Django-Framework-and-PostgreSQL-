from django.urls import path
from pos_pintar.views import pengeluaran_views

urlpatterns = [
    path("", pengeluaran_views.pengeluaran_list, name='pengeluaran_list'),
    path("tambah/", pengeluaran_views.pengeluaran_form, name='pengeluaran_form'),
    path("edit/<int:pk>/", pengeluaran_views.pengeluaran_form, name='pengeluaran_edit'),
    path("hapus/<int:pk>/", pengeluaran_views.pengeluaran_delete, name='pengeluaran_delete'),
]