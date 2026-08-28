# Standard library
import joblib
from datetime import date

# Third-party
import pandas as pd

# Django
from django.db.models import Sum, F
from django.utils import timezone
from django.contrib.auth.decorators import login_required
from django.shortcuts import render

# Local application
from pos_pintar.models import (Produk, DetailPenjualan, 
                               TransaksiPenjualan, Member)
from pos_pintar.models.master import TrainingLog
from pos_pintar.services.ml.pembelian import train_pembelian

@login_required
def prediksi_stok_semua(request):
    """Predict stock depletion and next month's sales for all products.

    This Django view processes inventory and sales data to predict when the
    current stock of each product will deplete based on historical daily sales
    averages. It also uses pre-trained machine learning models (joblib/pickle)
    to forecast total sales units for the upcoming month.

    Args:
        request (HttpRequest): The Django HTTP request object containing optional
            query parameters:
            - 'month' (str/int): The target month filter (defaults to current month).
            - 'year' (str/int): The target year filter (defaults to current year).

    Returns:
        HttpResponse: A rendered HTML page ('ml/stok.html') with a context containing:
            - month (int): Selected filtering month.
            - year (int): Selected filtering year.
            - prev_month (int): Calculated previous month.
            - prev_year (int): Calculated previous year.
            - next_month (int): Calculated next month.
            - next_year (int): Calculated next year.
            - months (list): Tuple list of month numbers and Indonesian names.
            - years (range): Range of years for dropdown selection.
            - hasil_prediksi (list): List of dictionaries containing:
                - 'produk' (str): Product name.
                - 'stok_sekarang' (int): Current stock level.
                - 'prediksi_habis' (str): Estimated days until depletion.
                - 'prediksi_bulan_depan' (str): Forecasted units for next month.
    """
    hasil_prediksi = []
    today = timezone.now()
    month = int(request.GET.get("month", today.month))
    year = int(request.GET.get("year", today.year))
    
    # Loop semua produk
    for produk in Produk.objects.all():
        stok_sekarang = produk.stok

        # Ambil data penjualan harian
        qs = (
            DetailPenjualan.objects
            .filter(produk_id=produk.id_produk,
                    transaksi__tanggal__month=month,
                    transaksi__tanggal__year=year)
            .values('transaksi__tanggal')
            .annotate(total_terjual=Sum('jumlah'))
            .order_by('transaksi__tanggal')
        )
        df = pd.DataFrame(list(qs))

        if df.empty:
            prediksi_habis = "Belum ada data"
            prediksi_bulan_depan = "Belum ada data"
        else:
            # Hitung rata-rata penjualan harian
            rata_penjualan = df['total_terjual'].mean()

            # Prediksi kapan stok habis
            hari_habis = stok_sekarang / rata_penjualan if rata_penjualan > 0 else None
            prediksi_habis = (
                f"{hari_habis:.1f} hari" if hari_habis else "Tidak bisa diprediksi"
            )

            # Load model stok (jika ada)
            path_model = f'pos_pintar/services/ml/stok/stok_model_{produk.id_produk}.pkl'
            try:
                model = joblib.load(path_model)
                df['hari'] = range(1, len(df) + 1)
                hari_terakhir = df['hari'].max()
                hari_bulan_depan = [[hari_terakhir + i] for i in range(1, 31)]
                prediksi = model.predict(hari_bulan_depan)
                total_prediksi_bulan_depan = prediksi.sum()
                prediksi_bulan_depan = f"{total_prediksi_bulan_depan:.0f} unit"
            except FileNotFoundError:
                prediksi_bulan_depan = "Model belum dilatih"
        hasil_prediksi.append({
            'produk': produk.nama_produk,
            'stok_sekarang': stok_sekarang,
            'prediksi_habis': prediksi_habis,
            'prediksi_bulan_depan': prediksi_bulan_depan
        })

        # Hitung bulan sebelumnya & berikutnya
        prev_month, prev_year = (month - 1, year) if month > 1 else (12, year - 1)
        next_month, next_year = (month + 1, year) if month < 12 else (1, year + 1)

        # Daftar bulan & tahun untuk dropdown
        months = [
            (1, "Januari"), (2, "Februari"), (3, "Maret"), (4, "April"),
            (5, "Mei"), (6, "Juni"), (7, "Juli"), (8, "Agustus"), 
            (9, "September"), (10, "Oktober"), (11, "November"), (12, "Desember")
        ]
        years = range(today.year - 2, today.year + 3)
    
    context = {
        "month": month,
        "year": year,
        "prev_month": prev_month,
        "prev_year": prev_year,
        "next_month": next_month,
        "next_year": next_year,
        "months": months,
        "years": years,
        'hasil_prediksi': hasil_prediksi,
    }
    return render(request, 'ml/stok.html', context)

@login_required
def prediksi_penjualan(request):
    today = timezone.now()
    month = int(request.GET.get("month", today.month))
    year = int(request.GET.get("year", today.year))

    try:
        model_penjualan = joblib.load(
            'pos_pintar/services/ml/penjualan/model_penjualan.pkl')
        model_laba = joblib.load(
            'pos_pintar/services/ml/penjualan/model_laba.pkl')
    except FileNotFoundError:
        model_penjualan = None
        model_laba = None
    
    qs = (
        DetailPenjualan.objects
        .filter(transaksi__tanggal__month=month,
                transaksi__tanggal__year=year)
        .values('transaksi__tanggal')
        .annotate(
            total_penjualan=Sum(F('jumlah') * F('harga_satuan')),
            total_laba=Sum((F('harga_satuan') 
                            - F('produk__harga_beli')) * F('jumlah'))
        )
        .order_by('transaksi__tanggal')
    )
    df = pd.DataFrame(list(qs))

    # isi default
    pred_penjualan_minggu = None
    pred_laba_minggu = None
    pred_penjualan_bulan = None
    pred_laba_bulan = None
    prediksi_minggu = "Model belum dilatih / data kosong"
    prediksi_bulan = "Model belum dilatih / data kosong"

    if not df.empty and model_penjualan and model_laba:
        df['hari'] = range(1, len(df)+1)
        hari_terakhir = df['hari'].max()

        # Prediksi minggu depan (7 hari) dengan DataFrame
        hari_minggu = pd.DataFrame({'hari': range(hari_terakhir+1, hari_terakhir+8)})
        pred_penjualan_minggu = model_penjualan.predict(hari_minggu).sum()
        pred_laba_minggu = model_laba.predict(hari_minggu).sum()

        # Prediksi bulan depan (30 hari) dengan DataFrame
        hari_bulan = pd.DataFrame({'hari': range(hari_terakhir+1, hari_terakhir+31)})
        pred_penjualan_bulan = model_penjualan.predict(hari_bulan).sum()
        pred_laba_bulan = model_laba.predict(hari_bulan).sum()

        prediksi_minggu = f"Penjualan: {pred_penjualan_minggu:,.0f}, Laba: {pred_laba_minggu:,.0f}"
        prediksi_bulan = f"Penjualan: {pred_penjualan_bulan:,.0f}, Laba: {pred_laba_bulan:,.0f}"

    # Hitung bulan sebelumnya & berikutnya
    prev_month, prev_year = (month - 1, year) if month > 1 else (12, year - 1)
    next_month, next_year = (month + 1, year) if month < 12 else (1, year + 1)

    # Daftar bulan & tahun untuk dropdown
    months = [
        (1, "Januari"), (2, "Februari"), (3, "Maret"), (4, "April"),
        (5, "Mei"), (6, "Juni"), (7, "Juli"), (8, "Agustus"),
        (9, "September"), (10, "Oktober"), (11, "November"), (12, "Desember")
    ]
    years = range(today.year - 2, today.year + 3)

    context = {
        "month": month,
        "year": year,
        "prev_month": prev_month,
        "prev_year": prev_year,
        "next_month": next_month,
        "next_year": next_year,
        "months": months,
        "years": years,
        'prediksi_minggu': prediksi_minggu,
        'prediksi_bulan': prediksi_bulan,
        'pred_penjualan_minggu': f"{pred_penjualan_minggu:,.0f}" if 
            pred_penjualan_minggu is not None else None,
        'pred_laba_minggu': f"{pred_laba_minggu:,.0f}" if 
            pred_laba_minggu is not None else None,
        'pred_penjualan_bulan': f"{pred_penjualan_bulan:,.0f}" if 
            pred_penjualan_bulan is not None else None,
        'pred_laba_bulan': f"{pred_laba_bulan:,.0f}" if 
            pred_laba_bulan is not None else None,
    }

    return render(request, 'ml/penjualan.html', context)

@login_required
def prediksi_pembelian(request):
    """Predict sales revenue and profit forecasts for upcoming periods.

    This Django view aggregates monthly transaction data to calculate daily
    sales revenue and net profit. It utilizes pre-trained machine learning 
    models (`joblib`) to forecast total revenue and profit for both the 
    next week (7 days) and the next month (30 days).

    Args:
        request (HttpRequest): The Django HTTP request object containing optional
            query parameters:
            - 'month' (str/int): The target month filter (defaults to current month).
            - 'year' (str/int): The target year filter (defaults to current year).

    Returns:
        HttpResponse: A rendered HTML page ('ml/penjualan.html') with a context containing:
            - month (int): Selected filtering month.
            - year (int): Selected filtering year.
            - prev_month (int): Calculated previous month.
            - prev_year (int): Calculated previous year.
            - next_month (int): Calculated next month.
            - next_year (int): Calculated next year.
            - months (list): Tuple list of month numbers and Indonesian names.
            - years (range): Range of years for dropdown selection.
            - prediksi_minggu (str): Summary string of weekly forecast status.
            - prediksi_bulan (str): Summary string of monthly forecast status.
            - pred_penjualan_minggu (str/None): Formatted weekly revenue prediction.
            - pred_laba_minggu (str/None): Formatted weekly profit prediction.
            - pred_penjualan_bulan (str/None): Formatted monthly revenue prediction.
            - pred_laba_bulan (str/None): Formatted monthly profit prediction.
    """
    today = timezone.now()
    month = int(request.GET.get("month", today.month))
    year = int(request.GET.get("year", today.year))

    try:
        model = joblib.load('pos_pintar/services/ml/pembelian/model_pembelian.pkl')
    except FileNotFoundError:
        model = None

    qs = (
        TransaksiPenjualan.objects
        .filter(tanggal__month=month,
                tanggal__year=year)
        .values('tanggal')
        .annotate(total_pembelian=Sum('total_harga'))
        .order_by('tanggal')
    )
    df = pd.DataFrame(list(qs))

    if df.empty or not model:
        prediksi_minggu = "Model belum dilatih / data kosong"
        prediksi_bulan = "Model belum dilatih / data kosong"
    else:
        df['hari'] = range(1, len(df)+1)
        hari_terakhir = df['hari'].max()

        hari_minggu = [[hari_terakhir + i] for i in range(1, 8)]
        pred_minggu = model.predict(hari_minggu).sum()

        hari_bulan = [[hari_terakhir + 1] for i in range(1, 31)]
        pred_bulan = model.predict(hari_bulan).sum()
        
        prediksi_minggu = f"{pred_minggu:,.0f}"
        prediksi_bulan = f"{pred_bulan:,.0f}"
    
    # Contoh restock untuk produk id = 1

    restock_info = train_pembelian.prediksi_restock(lead_time=3)

    # Hitung bulan sebelumnya & berikutnya
    prev_month, prev_year = (month - 1, year) if month > 1 else (12, year - 1)
    next_month, next_year = (month + 1, year) if month < 12 else (1, year + 1)

    # Daftar bulan & tahun untuk dropdown
    months = [
        (1, "Januari"), (2, "Februari"), (3, "Maret"), (4, "April"),
        (5, "Mei"), (6, "Juni"), (7, "Juli"), (8, "Agustus"),
        (9, "September"), (10, "Oktober"), (11, "November"), (12, "Desember")
    ]
    years = range(today.year - 2, today.year + 3)

    context = {
        "month": month,
        "year": year,
        "prev_month": prev_month,
        "prev_year": prev_year,
        "next_month": next_month,
        "next_year": next_year,
        "months": months,
        "years": years,
        'prediksi_minggu': prediksi_minggu,
        'prediksi_bulan': prediksi_bulan,
        'restock_info': restock_info
    }
    return render(request, 'ml/pembelian.html', context)

@login_required
def prediksi_member(request):
    """Predict member purchase behavior and spending for upcoming periods.

    This Django view analyzes individual member transaction histories for a given
    month and year. It utilizes two pre-trained machine learning models: a
    classification model to predict whether a member will make a purchase next 
    week, and a regression model to forecast their total spending for next month.

    Args:
        request (HttpRequest): The Django HTTP request object containing optional
            query parameters:
            - 'month' (str/int): The target month filter (defaults to current month).
            - 'year' (str/int): The target year filter (defaults to current year).

    Returns:
        HttpResponse: A rendered HTML page ('ml/member.html') with a context containing:
            - month (int): Selected filtering month.
            - year (int): Selected filtering year.
            - prev_month (int): Calculated previous month.
            - prev_year (int): Calculated previous year.
            - next_month (int): Calculated next month.
            - next_year (int): Calculated next year.
            - months (list): Tuple list of month numbers and Indonesian names.
            - years (range): Range of years for dropdown selection.
            - data_prediksi_minggu (list): List of dictionaries for members predicted 
                to shop next week, each containing:
                - 'nama' (str): Member's name.
                - 'tipe' (str): Member's account type.
                - 'ranting' (str): Member's branch office/location.
                - 'perkiraan' (str): Fixed status string indicator.
            - data_prediksi_bulan (list): List of dictionaries for predicted member
                spending next month, each containing:
                - 'nama' (str): Member's name.
                - 'tipe' (str): Member's account type.
                - 'ranting' (str): Member's branch office/location.
                - 'prediksi_bulan_depan' (str): Formatted currency forecast value.
    """
    today = timezone.now()
    month = int(request.GET.get("month", today.month))
    year = int(request.GET.get("year", today.year))
    
    # Load model minggu depan
    try:
        model_minggu = joblib.load(
            'pos_pintar/services/ml/member/model_member.pkl')
    except FileNotFoundError:
        model_minggu = None

    # Load model bulan depan
    try:
        model_bulan = joblib.load(
            'pos_pintar/services/ml/member/model_spending.pkl')
    except FileNotFoundError:
        model_bulan = None

    data_prediksi_minggu = []
    data_prediksi_bulan = []

    for member in Member.objects.all():
        qs = TransaksiPenjualan.objects.filter(
            kode_member=member.id_member, tanggal__month=month, 
            tanggal__year=year).order_by('tanggal')
        if not qs.exists():
            continue

        total_spent = qs.aggregate(Sum('total_harga'))['total_harga__sum'] or 0
        purchase_count = qs.count()
        avg_purchase_value = total_spent / purchase_count if purchase_count > 0 else 0
        last_purchase = qs.last().tanggal.date()
        days_since_last = (date.today() - last_purchase).days

        # Prediksi minggu depan
        if model_minggu:
            X = [[days_since_last, avg_purchase_value, purchase_count, 
                  total_spent]]
            pred_minggu = model_minggu.predict(X)[0]
            if int(round(pred_minggu)) == 1:
                data_prediksi_minggu.append({
                    'nama': member.nama,
                    'tipe': member.tipe,
                    'ranting': member.ranting,
                    'perkiraan': "Akan belanja minggu depan"
                })

        # Prediksi bulan depan (nilai belanja)
        if model_bulan:
            X_bulan = [[avg_purchase_value, purchase_count, total_spent, 
                        days_since_last]]
            pred_bulan = model_bulan.predict(X_bulan)[0]
            data_prediksi_bulan.append({
                'nama': member.nama,
                'tipe': member.tipe,
                'ranting':member.ranting,
                'prediksi_bulan_depan': f"{pred_bulan:,.0f}"
            })

    # Hitung bulan sebelumnya & berikutnya
    prev_month, prev_year = (month - 1, year) if month > 1 else (12, year - 1)
    next_month, next_year = (month + 1, year) if month < 12 else (1, year + 1)

    # Daftar bulan & tahun untuk dropdown
    months = [
        (1, "Januari"), (2, "Februari"), (3, "Maret"), (4, "April"),
        (5, "Mei"), (6, "Juni"), (7, "Juli"), (8, "Agustus"),
        (9, "September"), (10, "Oktober"), (11, "November"), (12, "Desember")
    ]
    years = range(today.year - 2, today.year + 3)

    context = {
        "month": month,
        "year": year,
        "prev_month": prev_month,
        "prev_year": prev_year,
        "next_month": next_month,
        "next_year": next_year,
        "months": months,
        "years": years,
        'data_prediksi_minggu': data_prediksi_minggu,
        'data_prediksi_bulan': data_prediksi_bulan
    }
    return render(request, 'ml/member.html', context)

@login_required
def training_logs(request):
    """Retrieve and display machine learning model training logs.

    This Django view fetches historical machine learning training logs filtered
    by a specific month and year. The results are ordered in reverse chronological
    order (most recent first) to keep track of model training histories and performance.

    Args:
        request (HttpRequest): The Django HTTP request object containing optional
            query parameters:
            - 'month' (str/int): The target month filter (defaults to current month).
            - 'year' (str/int): The target year filter (defaults to current year).

    Returns:
        HttpResponse: A rendered HTML page ('ml/logs.html') with a context containing:
            - logs (QuerySet): A collection of TrainingLog model instances.
            - month (int): Selected filtering month.
            - year (int): Selected filtering year.
            - prev_month (int): Calculated previous month.
            - prev_year (int): Calculated previous year.
            - next_month (int): Calculated next month.
            - next_year (int): Calculated next year.
            - months (list): Tuple list of month numbers and Indonesian names.
            - years (range): Range of years for dropdown selection.
    """
    today = timezone.now()
    month = int(request.GET.get("month", today.month))
    year = int(request.GET.get("year", today.year))

    logs = TrainingLog.objects.filter(
        tanggal_training__month=month,
        tanggal_training__year=year
    ).order_by("-tanggal_training")

    # Hitung bulan sebelumnya & berikutnya
    prev_month, prev_year = (month - 1, year) if month > 1 else (12, year - 1)
    next_month, next_year = (month + 1, year) if month < 12 else (1, year + 1)

    # Daftar bulan & tahun untuk dropdown
    months = [
        (1, "Januari"), (2, "Februari"), (3, "Maret"), (4, "April"),
        (5, "Mei"), (6, "Juni"), (7, "Juli"), (8, "Agustus"),
        (9, "September"), (10, "Oktober"), (11, "November"), (12, "Desember")
    ]
    years = range(today.year - 2, today.year + 3)

    context = {
        "logs": logs,
        "month": month,
        "year": year,
        "prev_month": prev_month,
        "prev_year": prev_year,
        "next_month": next_month,
        "next_year": next_year,
        "months": months,
        "years": years,
    }
    return render(request, "ml/logs.html", context)


