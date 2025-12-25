from django.urls import path
from pos_pintar.views import pengeluaran_views

urlpatterns = [
    # Transaksi
    path("", pengeluaran_views.pengeluaran_list, name='pengeluaran_list'),
    path("tambah/", pengeluaran_views.pengeluaran_form, name='pengeluaran_form'),
    path("edit/<int:pk>/", pengeluaran_views.pengeluaran_form, name='pengeluaran_edit'),
    path("hapus/<int:pk>/", pengeluaran_views.pengeluaran_delete, name='pengeluaran_delete'),

    # Akun
    path("akun/", pengeluaran_views.account_list, name="account_list"),
    path("akun/tambah", pengeluaran_views.add_account, name="add_account"),
    path("akun/<int:pk>", pengeluaran_views.account_detail, name="account_detail"),
    path('accounts/<int:id_account>/edit/', pengeluaran_views.edit_account, name='edit_account'),
    path('accounts/<int:id_account>/delete/', pengeluaran_views.hapus_account, name='delete_account'),

    # Kategori
    path("kategori/tambah/", pengeluaran_views.add_category, name="add_category"),
]