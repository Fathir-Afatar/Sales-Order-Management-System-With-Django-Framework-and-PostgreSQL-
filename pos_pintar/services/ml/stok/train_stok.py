# Standard library
import joblib

# Third-party
import pandas as pd
from sklearn.linear_model import LinearRegression

# Django
from django.db.models import Sum

# Local application
from pos_pintar.models import DetailPenjualan

def train_stok(produk_id):
    """Train a linear regression model to predict sales velocity for a specific product.

    Query and aggregate daily historical sales volumes for the designated product
    identifier. Generate a sequential time index to train a Linear Regression 
    model for forecasting upcoming demand and depletion rates. The trained model 
    is serialized and saved using a product-specific file path.

    Args:
        produk_id (int or str): The unique identifier of the product whose sales 
            data is being modeled.

    Returns:
        str: The file path to the saved `.pkl` model if training succeeds.
        None: If no transaction records are found for the given product.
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

