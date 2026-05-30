import pandas as pd
from sklearn.linear_model import LogisticRegression, LinearRegression
from django.db.models import Sum, Count
import joblib
from datetime import date, timedelta
from pos_pintar.models import Member, TransaksiPenjualan

def train_member():
    """
    Latih model prediksi siapa member yang akan belanja minggu depan.
    """
    data = []
    for member in Member.objects.all():
        qs = TransaksiPenjualan.objects.filter(kode_member=member.id_member).order_by('tanggal')
        if not qs.exists():
            continue

        # Hitung fitur
        total_spent = qs.aggregate(Sum('total_harga'))['total_harga__sum'] or 0
        purchase_count = qs.count()
        avg_purchase_value = total_spent / purchase_count if purchase_count > 0 else 0
        last_purchase = qs.last().tanggal.date()
        days_silence_last = (date.today() - last_purchase).days

        # Label: apakah minggu depan ada transaksi
        next_week = date.today() + timedelta(days=7)
        label = qs.filter(tanggal__date__lte=next_week, tanggal__date__gte=date.today()).exists()

        data.append({
            'id_member': member.id_member,
            'days_since_last': days_silence_last,
            'avg_purchase_value': avg_purchase_value,
            'purchase_count': purchase_count,
            'total_spent': total_spent,
            'label': int(label)
        })
    
    df = pd.DataFrame(data)
    if df.empty:
        print("Tidak ada data member dengan transaksi.")
        return None
    
    if df['label'].nunique() < 2:
        print("Training skipped: hanya ada satu kelas dalam data.")
        return None
    
    X = df[['days_since_last', 'avg_purchase_value', 'purchase_count', 'total_spent']]
    y = df['label']

    print("Unique classes in y:", df['label'].unique())
    print("Count per class:", df['label'].value_counts())

    model = LogisticRegression()
    model.fit(X, y)

    joblib.dump(model, 'pos_pintar/services/ml/member/model_member.pkl')
    print("Model prediksi member berhasil disimpan.")
    return True

def train_member_spending():
    """
    Latih model prediksi nilai belanja per member bulan depan.
    """
    data = []
    for member in Member.objects.all():
        qs = TransaksiPenjualan.objects.filter(kode_member=member.id_member).order_by('tanggal')
        if not qs.exists():
            continue

        total_spent = qs.aggregate(Sum('total_harga'))['total_harga__sum'] or 0
        purchase_count = qs.count()
        avg_purchase_value = total_spent / purchase_count if purchase_count > 0 else 0
        last_purchase = qs.last().tanggal.date()
        days_since_last = (date.today() - last_purchase).days

        # Label: nilai belanja bulan terkahir (sebagai target training)
        last_month = date.today().month - 1 if date.today().month > 1 else 12
        last_month_spending = qs.filter(tanggal__month=last_month).aggregate(Sum('total_harga'))['total_harga__sum'] or 0

        data.append({
            'id_member': member.id_member,
            'avg_purchase_value': avg_purchase_value,
            'purchase_count': purchase_count,
            'total_spent': total_spent,
            'days_since_last': days_since_last,
            'label': last_month_spending
        })
    
    # Training dilakukan setelah semua data terkumpul
    
    df = pd.DataFrame(data)
    if df.empty:
        print("Tidak ada data member dengan transaksi.")
        return None
    
    X = df[['avg_purchase_value', 'purchase_count', 'total_spent', 'days_since_last']]
    y = df['label']

    model = LinearRegression()
    model.fit(X, y)

    joblib.dump(model, 'pos_pintar/services/ml/member/model_spending.pkl')
    print("Model prediksi nilai belanja member berhasil disimpan.")
    return True
