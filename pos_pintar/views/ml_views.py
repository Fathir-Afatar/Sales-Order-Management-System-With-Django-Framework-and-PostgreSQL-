from django.shortcuts import render
import joblib
import pandas as pd
from django.db.models import Sum, F
from datetime import date
from pos_pintar.models import Produk, DetailPenjualan, TransaksiPenjualan, Member
from pos_pintar.services.ml.pembelian.train_pembelian import prediksi_restock

def prediksi_stok_semua(request):
    hasil_prediksi = []
    
    # Loop semua produk
    for produk in Produk.objects.all():
        stok_sekarang = produk.stok

        # Ambil data penjualan harian
        qs = (
            DetailPenjualan.objects
            .filter(produk_id=produk.id_produk)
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
    
    context = {
        'hasil_prediksi': hasil_prediksi,
    }
    return render(request, 'ml/stok.html', context)

def prediksi_penjualan(request):
    try:
        model_penjualan = joblib.load('pos_pintar/services/ml/penjualan/model_penjualan.pkl')
        model_laba = joblib.load('pos_pintar/services/ml/penjualan/model_laba.pkl')
    except FileNotFoundError:
        model_penjualan = None
        model_laba = None
    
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

    if df.empty or not model_penjualan or not model_laba:
        prediksi_minggu = "Model belum dilatih / data kosong"
        prediksi_bulan = "Model belum dilatih / data kosong"
    else:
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

        prediksi_minggu = f"Penjualan: Rp {pred_penjualan_minggu:,.0f}, Laba: Rp{pred_laba_minggu:,.0f}"
        prediksi_bulan = f"Penjualan: Rp {pred_penjualan_bulan:,.0f}, Laba: Rp {pred_laba_bulan:,.0f}"

    context = {
        'prediksi_penjualan_minggu': f"Rp {pred_penjualan_minggu:,.0f}",
        'prediksi_laba_minggu': f"Rp {pred_laba_minggu:,.0f}",
        'pred_penjualan_bulan': f"Rp {pred_penjualan_bulan:,.0f}",
        'pred_laba_bulan': f"Rp {pred_laba_bulan:,.0f}",
    }

    return render(request, 'ml/penjualan.html', context)

def prediksi_pembelian(request):
    try:
        model = joblib.load('pos_pintar/services/ml/pembelian/model_pembelian.pkl')
    except FileNotFoundError:
        model = None

    qs = (
        TransaksiPenjualan.objects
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
        
        prediksi_minggu = f"Rp {pred_minggu:,.0f}"
        prediksi_bulan = f"Rp {pred_bulan:,.0f}"
    
    # Contoh restock untuk produk id = 1

    restock_info = prediksi_restock(lead_time=3)

    context = {
        'prediksi_minggu': prediksi_minggu,
        'prediksi_bulan': prediksi_bulan,
        'restock_info': restock_info
    }
    return render(request, 'ml/pembelian.html', context)


def prediksi_member(request):
    # Load model minggu depan
    try:
        model_minggu = joblib.load('pos_pintar/services/ml/member/model_member.pkl')
    except FileNotFoundError:
        model_minggu = None

    # Load model bulan depan
    try:
        model_bulan = joblib.load('pos_pintar/services/ml/member/model_spending.pkl')
    except FileNotFoundError:
        model_bulan = None

    data_prediksi_minggu = []
    data_prediksi_bulan = []

    for member in Member.objects.all():
        qs = TransaksiPenjualan.objects.filter(kode_member=member.id_member).order_by('tanggal')
        if not qs.exists():
            continue

        total_spent = qs.aggregate(Sum('total_harga'))['total_harga__sum'] or 0
        purchase_count = qs.count()
        avg_purchase_value = total_spent / purchase_count if purchase_count > 0 else 0
        last_purchase = qs.last().tanggal.date()
        days_since_last = (date.today() - last_purchase).days

        # Prediksi minggu depan
        if model_minggu:
            X = [[days_since_last, avg_purchase_value, purchase_count, total_spent]]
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
            X_bulan = [[avg_purchase_value, purchase_count, total_spent, days_since_last]]
            pred_bulan = model_bulan.predict(X_bulan)[0]
            data_prediksi_bulan.append({
                'nama': member.nama,
                'tipe': member.tipe,
                'ranting':member.ranting,
                'prediksi_bulan_depan': f"Rp {pred_bulan:,.0f}"
            })

    context = {
        'data_prediksi_minggu': data_prediksi_minggu,
        'data_prediksi_bulan': data_prediksi_bulan
    }
    return render(request, 'ml/member.html', context)


