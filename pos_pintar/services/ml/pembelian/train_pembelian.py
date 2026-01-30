import pandas as pd
from sklearn.linear_model import LinearRegression
from django.db.models import Sum
import joblib
from datetime import timedelta, date
from pos_pintar.models import TransaksiPembelian, DetailPenjualan, Produk

def train_pembelian():
    """
    Latih model prediksi pembelian:
    - Prediksi total pembelian minggu depan & bulan depan
    """

    # Ambil data pembelian harian
    qs = (
        TransaksiPembelian.objects
        .values('tanggal')
        .annotate(total_pembelian=Sum('total_harga'))
        .order_by('tanggal')
    )

    df = pd.DataFrame(list(qs))
    if df.empty:
        print("Tidak ada data pembelian.")
        return None
    
    # Tambahkan index hari
    df['hari'] = range(1, len(df) + 1)

    # Latih model Linear Regression
    model = LinearRegression()
    model.fit(df[['hari']], df['total_pembelian'])

    # Simpan model
    joblib.dump(model, 'pos_pintar/services/ml/pembelian/model_pembelian.pkl')

    print("Model pembelian berhasil disimpan.")
    return True

def prediksi_restock(produk_id, lead_time=3):
    """
    Prediksi kapan perlu restock dari supplier untuk produk tertentu
    lead_time = waktu pengiriman supplier (hari)
    """
    try:
        produk = Produk.objects.get(pk=produk_id)
    except Produk.DoesNotExist:
        return "Produk tidak ditemukan"

    stok_sekarang = produk.stok
    
    # Ambil data penjualan harian
    qs = (
        DetailPenjualan.objects
        .filter(produk_id=produk_id)
        .values('transaksi__tanggal')
        .annotate(total_terjual=Sum('jumlah'))
        .order_by('transaksi__tanggal')
    )
    df = pd.DataFrame(list(qs))

    if df.empty:
        return "Belum ada data penjualan"
    
    rata_penjualan = df['total_terjual'].mean()
    if rata_penjualan <= 0:
        return "Tidak bisa diprediksi"
    
    hari_habis = stok_sekarang / rata_penjualan
    tanggal_habis = date.today() + timedelta(days=int(hari_habis))

    tanggal_restock = tanggal_habis - timedelta(days=lead_time)
    return f"Perlu restock sekitar {tanggal_restock.strftime('%d-%m-%Y')}"