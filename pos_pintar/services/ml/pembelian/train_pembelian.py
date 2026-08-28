# Standard library
from datetime import timedelta, date
import joblib

# Third-party
import pandas as pd
from sklearn.linear_model import LinearRegression

# Django
from django.db.models import Sum

# Local application
from pos_pintar.models import TransaksiPembelian, DetailPenjualan, Produk

def train_pembelian():
    """Train the purchase regression model using daily procurement data.

    Query daily purchase transactions from the database, aggregate total 
    costs, and handle empty datasets. An incremental day index is engineered 
    as the training feature for the Linear Regression model. The trained model 
    is then saved to the local file system.

    Returns:
        bool: True if training and file export succeed.
        None: If no purchase data is available in the database.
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
    """Predict the required restocking dates for all products based on sales velocity.

    Calculate the average daily sales for each product using historical data to
    estimate when current inventory will deplete. The recommended restock date
    accounts for the supplier's lead time to prevent stockouts.

    Args:
        lead_time (int, optional): The number of days required for the supplier 
            to deliver the products. Defaults to 3.

    Returns:
        list of dict: A list containing inventory statistics and restock schedules 
            for each product. Each dictionary contains:
            - 'produk' (str): The name of the product.
            - 'stok_sekarang' (int): Current stock level.
            - 'restock_info' (str): Recommended restock date or estimation status.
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
