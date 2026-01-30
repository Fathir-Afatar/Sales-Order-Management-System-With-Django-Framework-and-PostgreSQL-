import pandas as pd
from sklearn.linear_model import LinearRegression
from django.db.models import Sum
import joblib
from pos_pintar.models import DetailPenjualan

def train_stok(produk_id):
    """
    Latih model stok untuk produk tertentu:
    - Prediksi kapan stok habis
    - Prediksi jumlah terjual bulan depan
    """
    # Ambil data penjualan harian dari ORM
    qs = (
        DetailPenjualan.objects
        .filter(produk_id=produk_id)
        .values('transaksi__tanggal')
        .annotate(total_terjual=Sum('jumlah')) # jumlah terjual per tanggal
        .order_by('transaksi__tanggal')
    )

    # Convert ke DataFrame

    df = pd.DataFrame(list(qs))
    if df.empty:
        print("Tidak ada data penjualan untuk produk ini.")
        return None
    
    # Tambahkan kolom index hari
    df['hari'] = range(1, len(df) + 1)

    # Siapkan data untuk training
    X = df[['hari']]
    y = df['total_terjual']

    # Latih model Linear Regression
    model = LinearRegression()
    model.fit(X, y)

    # Simpan model ke file .pkl
    path_model = f'pos_pintar/services/ml/stok/stok_model_{produk_id}.pkl'
    joblib.dump(model, path_model)
    
    print(f"Model stok untuk produk {produk_id} berhasil disimpan di {path_model}")
    return path_model

