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

def prediksi_restock(lead_time=3):
    """
    Prediksi kapan perlu restock dari supplier untuk semua produk
    lead_time = waktu pengiriman supplier (hari)
    """
    hasil = []
    for produk in Produk.objects.all():
        stok_sekarang = produk.stok

        # Ambil data penjualan harian untuk produk ini
        qs = (
            DetailPenjualan.objects
            .filter(produk_id=produk.id_produk)
            .values('transaksi__tanggal')
            .annotate(total_terjual=Sum('jumlah'))
            .order_by('transaksi__tanggal')
        )
        df = pd.DataFrame(list(qs))

        if df.empty:
            info = "Belum ada data penjualan"
        else:
            rata_penjualan = df['total_terjual'].mean()
            if rata_penjualan <= 0:
                info = "Tidak bisa diprediksi"
            else:
                hari_habis = stok_sekarang / rata_penjualan
                tanggal_habis = date.today() + timedelta(days=int(hari_habis))
                tanggal_restock = tanggal_habis - timedelta(days=lead_time)
                info = f"Perlu restock sekitar {tanggal_restock.strftime('%d-%m-%Y')}"

        hasil.append({
            'produk': produk.nama_produk,
            'stok_sekarang': stok_sekarang,
            'restock_info': info
        })

    return hasil
