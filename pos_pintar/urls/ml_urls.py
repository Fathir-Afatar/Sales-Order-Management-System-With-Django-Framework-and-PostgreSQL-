from django.urls import path
from pos_pintar.views import ml_views

urlpatterns = [
    path('stok/', ml_views.prediksi_stok_semua, name='ml_prediksi_stok'),
    path('penjualan/', ml_views.prediksi_penjualan, name='ml_prediksi_penjualan'),
    path('pembelian/', ml_views.prediksi_pembelian, name='ml_prediksi_pembelian'),
    path('member/', ml_views.prediksi_member, name='ml_prediksi_member'),
    path('logs/', ml_views.training_logs, name='ml_training_logs'),
]