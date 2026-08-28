# Standard library
import joblib

# Third-party
import pandas as pd
from sklearn.linear_model import LinearRegression

# Django
from django.db.models import Sum, F, ExpressionWrapper, FloatField
from django.db.models.functions import Coalesce

# Local application
from pos_pintar.models import DetailPenjualan

def train_penjualan():
    """Train the sales and profit regression models using daily transaction data.

    Query daily sales details from the database, aggregate total revenue and
    total profit, and handle missing values. An incremental day index is 
    engineered to serve as the feature for two separate linear regression models. 
    The trained models are then saved to the local file system.

    Returns:
        bool: True if training and file export succeed.
        None: If no transaction data is available in the database.
    """
    # Ambil data penjualan harian
    qs = (
        DetailPenjualan.objects
        .values('transaksi__tanggal')
        .annotate(
            total_penjualan=Sum(F('jumlah') * F('harga_satuan')),
            total_laba=Sum(ExpressionWrapper(
                  (F("harga_satuan") - Coalesce(F("harga_beli"), F("produk__harga_beli"))) * F("jumlah"),
                  output_field=FloatField()
              ))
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