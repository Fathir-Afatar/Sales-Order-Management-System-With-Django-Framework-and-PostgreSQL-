from django.urls import path
from pos_pintar.views import tracking_view

urlpatterns = [
    path("dashboard/", tracking_view.dashboard_view, name="tracking_dashboard"),
    path("kurir/", tracking_view.kurir_list_view, name="kurir_list"),
    path("kurir/update/<int:transaksi_id>/", tracking_view.tracking_kurir_update, name="tracking_kurir_update"),
    path("pelanggan/", tracking_view.pelanggan_list_view, name="pelanggan_list"),
]