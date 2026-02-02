import pandas as pd
from sklearn.linear_model import LinearRegression
from django.db.models import Sum, F
import joblib
from pos_pintar.models import DetailPenjualan

def train_penjualan():
    """
    Latih model prediksi penjualan:
    - Prediksi total penjualan (omzet) minggu depan & bulan depan
    - Prediksi total laba minggu & bulan depan
    """
    # Ambil data penjualan harian
    qs = (
        DetailPenjualan.objects
        .values('transaksi__tanggal')
        .annotate(
            total_penjualan=Sum(F('jumlah') * F('harga_satuan')),
            total_laba=Sum((F('harga_satuan') - F('produk__harga_beli')) * F('jumlah'))
        )
        .order_by('transaksi__tanggal')
    )
    df = pd.DataFrame(list(qs))
    if df.empty:
        print("Tidak ada data penjualan.")
        return None
    
    # Isi NaN dengan 0 agar aman
    df['total_penjualan'] = df['total_penjualan'].fillna(0)
    df['total_laba'] = df['total_laba'].fillna(0)

    # Tambahkan index hari
    df['hari'] = range(1, len(df) + 1)

    # Latih model untuk penjualan
    model_penjualan = LinearRegression()
    model_penjualan.fit(df[['hari']], df['total_penjualan'])

    # Latih model untuk laba
    model_laba = LinearRegression()
    model_laba.fit(df[['hari']], df['total_laba'])

    # Simpan model
    joblib.dump(model_penjualan, 'pos_pintar/services/ml/penjualan/model_penjualan.pkl')
    joblib.dump(model_laba, 'pos_pintar/services/ml/penjualan/model_laba.pkl')

    print("Model penjualan & laba berhasil disimpan.")
    return True