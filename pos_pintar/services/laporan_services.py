from pos_pintar.models.transaksi import DetailPenjualan, TransaksiPembelian, TransaksiPenjualan, DetailPembelian
from pos_pintar.models.master import Pengeluaran, Supplier, Member, ExpenseAccount, ExpenseCategory, ExpenseTransaction
from pos_pintar.models.forms import ProdukGiziForm, ProdukSampahForm
from pos_pintar.models.log import LogStok
from pos_pintar.models.produk import Produk
from django.db.models import Sum, Count, F, Case, When, IntegerField
from datetime import datetime, date, timedelta
from django.utils.timezone import make_aware

# ------ Ringkasan

def get_ringkasan(start_date=None, end_date=None):
    """
    Ringkasan keseluruhan: total penjualan, pembelian, pengeluaran
    """
    total_penjualan = TransaksiPenjualan.objects.filter(tanggal__range=(start_date, end_date)).aggregate(Sum("total_harga"))["total_harga__sum"] or 0
    total_pembelian = TransaksiPembelian.objects.filter(tanggal__range=(start_date, end_date)).aggregate(Sum("total_harga"))["total_harga__sum"] or 0
    total_pengeluaran = ExpenseTransaction.objects.filter(date__range=(start_date, end_date)).aggregate(Sum("amount"))["amount__sum"] or 0

    return {
        "total_penjualan": total_penjualan,
        "total_pembelian": total_pembelian,
        "total_pengeluaran": total_pengeluaran,
    }

# ------- Penjualan

def get_penjualan_ringkasan_range(start_date, end_date):
    qs = TransaksiPenjualan.objects.filter(tanggal__range=(start_date, end_date))
    total_penjualan = qs.aggregate(Sum("total_harga"))["total_harga__sum"] or 0

    details = DetailPenjualan.objects.filter(transaksi__tanggal__range=(start_date, end_date))
    total_laba = sum([
        (d.harga_satuan - (d.produk.harga_beli if d.produk else 0)) * d.jumlah
        for d in details
    ])
    return {
        "jumlah_hari": qs.values("tanggal").distinct().count(),
        "jumlah_transaksi": qs.count(),
        "total_penjualan": total_penjualan,
        "total_laba": total_laba,
    }

def get_penjualan_produk_range(start_date, end_date):
    qs = DetailPenjualan.objects.filter(transaksi__tanggal__range=(start_date, end_date))
    hasil = []
    # pakai values_list + flat=True
    for nama in qs.values_list("produk__nama_produk", flat=True).distinct():
        items = qs.filter(produk__nama_produk=nama)
        jumlah = sum([i.jumlah for i in items])
        pendapatan = sum([i.subtotal for i in items])
        laba = sum([
            (i.harga_satuan - (i.produk.harga_beli if i.produk else 0)) * i.jumlah
            for i in items
        ])
        hasil.append({
            "produk__nama_produk": nama,
            "jumlah": jumlah,
            "pendapatan": pendapatan,
            "laba": laba,
        })
    return hasil
    
def get_penjualan_member_range(start_date, end_date):
    qs = TransaksiPenjualan.objects.filter(tanggal__range=(start_date, end_date))
    hasil = []

    for member_obj in Member.objects.all():
        member_trans = qs.filter(kode_member_id=member_obj.id_member)
        total_belanja = sum([t.total_harga for t in member_trans])
        details = DetailPenjualan.objects.filter(transaksi__in=member_trans)
        kontribusi = sum([(d.harga_satuan - (d.produk.harga_beli if d.produk else 0)) * d.jumlah for d in details])
        frekuensi = member_trans.count()
        print("DEBUG service hasil length:", len(hasil))
        print("DEBUG member:", member_obj.kode_member, "transaksi count:", member_trans.count())
        hasil.append({
            "member__kode": member_obj.kode_member,   # charfield kode unik
            "member__nama": member_obj.nama,
            "member__alamat": member_obj.alamat,
            "member__no_hp": member_obj.no_hp,
            "member__koordinat": member_obj.koordinat,
            "member__ranting": member_obj.ranting,
            "member__tipe": member_obj.tipe,
            "member__influencer": member_obj.influencer.nama if member_obj.influencer else None,
            "total_belanja": total_belanja,
            "kontribusi": kontribusi,
            "frekuensi": frekuensi,
        })
        print("DEBUG service hasil length:", len(hasil))


    return hasil

# ----- Pembelian

def get_pembelian_ringkasan(start_date=None, end_date=None):
    if start_date and end_date:
        start_date = datetime.strptime(start_date, "%Y-%m-%d").date()
        end_date = datetime.strptime(end_date, "%Y-%m-%d").date()
        qs = TransaksiPembelian.objects.filter(tanggal__range=(start_date, end_date))
    else:
        qs = TransaksiPembelian.objects.all()

    qs = qs.values("supplier__nama_supplier").annotate(
        frekuensi=Count("id_pembelian"),
        total=Sum("total_harga")
    )
    return list(qs)

def get_pembelian_harian(start_date=None, end_date=None):
    qs = TransaksiPembelian.objects.filter(
        tanggal__range=(start_date, end_date)
    ).values("tanggal").annotate(
        total=Sum("total_harga")
    ).order_by("tanggal")
    return list(qs)


def get_top_supplier_total(start_date=None, end_date=None):
    qs = TransaksiPembelian.objects.filter(
        tanggal__range=(start_date, end_date)
    ).values("supplier__nama_supplier").annotate(
        total=Sum("total_harga")
    ).order_by("-total")[:10]
    return list(qs)

def get_top_suplier_frekuensi(start_date=None, end_date=None):
    qs = TransaksiPembelian.objects.filter(
        tanggal__range=(start_date, end_date)
    ).values("supplier__nama_supplier").annotate(
        frekuensi=Count("id_pembelian")
    ).order_by("-frekuensi")[:10]
    return list(qs)

# ----- Pengeluaran

def get_pengeluaran_ringkasan(start_date=None, end_date=None):
    if start_date and end_date:
        start_date = datetime.strptime(start_date, "%Y-%m-%d").date()
        end_date = datetime.strptime(end_date, "%Y-%m-%d").date()
        qs = ExpenseTransaction.objects.filter(date__range=(start_date, end_date))
    else:
        today = date.today()
        start_date = today.replace(day=1)
        end_date = today
        qs = ExpenseTransaction.objects.filter(date__range=(start_date, end_date))

    qs = qs.values(
        "category__account__name",
        "category__name"
    ).annotate(total=Sum("amount"))

    return list(qs)
def get_pengeluaran_harian(start_date=None, end_date=None):
    if start_date and end_date:
        start_date = datetime.strptime(start_date, "%Y-%m-%d").date()
        end_date = datetime.strptime(end_date, "%Y-%m-%d").date()
    else:
        today = date.today()
        start_date = today.replace(day=1)
        end_date = today

    qs = ExpenseTransaction.objects.filter(date__range=(start_date, end_date)) \
        .values("date").annotate(total=Sum("amount")).order_by("date")

    totals = {d["date"]: d["total"] for d in qs}

    harian = []
    current = start_date
    running_total = 0
    while current <= end_date:
        total_hari = totals.get(current, 0)
        running_total += total_hari
        harian.append({
            "date": current,
            "total": total_hari,
            "akumulasi": running_total
        })
        current += timedelta(days=1)

    return harian, start_date, end_date

# Stok
def get_stok_pergerakan(start_date=None, end_date=None):
    qs = LogStok.objects.filter(tanggal__range=(start_date, end_date)).values(
        "produk__nama_produk", "jenis_perubahan"
    ).annotate(
        stok_awal=Sum("stok_awal"),
        stok_akhir=Sum("stok_akhir")
    )
    return list(qs)

# top 10 barang pergerakan tertinggi

def get_top10_barang(start_date=None, end_date=None):
    qs = LogStok.objects.all()
    if start_date and end_date:
        qs = qs.filter(tanggal__range=(start_date, end_date))

    # keluar = stok_awal - stok_akhir kalau jenis_perubahan = 'keluar'
    qs = qs.values("produk__nama_produk").annotate(
        total_keluar=Sum(
            Case(
                When(jenis_perubahan__iexact="KELUAR", then=F("stok_awal") - F("stok_akhir")),
                default=0,
                output_field=IntegerField()
            )
        ),
        total_masuk=Sum(
            Case(
                When(jenis_perubahan__iexact="MASUK", then=F("stok_akhir") - F("stok_awal")),
                default=0,
                output_field=IntegerField()
            )
        )
    ).order_by("-total_keluar")[:10]

    return list(qs)

# perbandingan masuk vs keluar per produk
def get_masuk_keluar_per_barang(produk_id, start_date=None, end_date=None):
    qs = LogStok.objects.filter(produk_id=produk_id)

    if start_date and end_date:
        qs = qs.filter(tanggal__range=(start_date, end_date))
    print("Jumlah log stok untuk produk:", qs.count())
    print("Jenis perubahan unik:", qs.values_list("jenis_perubahan", flat=True).distinct())
    print(qs.count())

    data = qs.aggregate(
        total_masuk=Sum(
            Case(
                When(jenis_perubahan__iexact="MASUK", then=F("stok_akhir") - F("stok_awal")),
                default=0,
                output_field=IntegerField()
            )
        ),
        total_keluar=Sum(
            Case(
                When(jenis_perubahan__iexact="KELUAR", then=F("stok_awal") - F("stok_akhir")),
                default=0,
                output_field=IntegerField()
            )
        )
    )
    return data

# Gizi
def get_gizi_ringkasan():
    qs = Produk.objects.filter(is_aktif=True)

    total_karbo = sum(p.karbohidrat or 0 for p in qs)
    total_gula = sum(p.gula or 0 for p in qs)
    total_lemak = sum(p.lemak or 0 for p in qs)
    total_garam = sum(p.garam or 0 for p in qs)

    return {
        "karbohidrat": total_karbo,
        "gula": total_gula,
        "lemak": total_lemak,
        "garam": total_garam,
    }

def get_gizi_per_produk():
    qs = Produk.objects.filter(is_aktif=True)

    data = []
    for p in qs:
        data.append({
            "id": p.id_produk,
            "nama_produk": p.nama_produk,
            "karbohidrat": p.karbohidrat or 0,
            "gula": p.gula or 0,
            "lemak": p.lemak or 0,
            "garam": p.garam or 0,
        })
    return data

# Sampah
def get_ringkasan_sampah_per_jenis(start_date=None, end_date=None):
    qs = DetailPenjualan.objects.select_related("produk", "transaksi")

    if start_date and end_date:
        qs = qs.filter(transaksi__tanggal__range=(start_date, end_date))

    ringkasan = {}
    for d in qs:
        if not d.produk:
            continue
        jenis = d.produk.jenis_sampah or "lainnya"
        volume = d.jumlah * (d.produk.volume_sampah or 0)
        ringkasan[jenis] = ringkasan.get(jenis, 0) + volume

    return ringkasan


def get_top10_produk_sampah(start_date=None, end_date=None):
    qs = DetailPenjualan.objects.select_related("produk", "transaksi")

    if start_date and end_date:
        qs = qs.filter(transaksi__tanggal__range=(start_date, end_date))

    data = {}
    for d in qs:
        if not d.produk:
            continue
        nama = d.produk.nama_produk or "(Tanpa Nama)"
        data[nama] = data.get(nama, 0) + d.jumlah * (d.produk.volume_sampah or 0)

    hasil = [
        {
            "nama_produk": d.produk.nama_produk or "(Tanpa Nama)",
            "jenis_sampah": d.produk.jenis_sampah or "lainnya",
            "volume_sampah": d.jumlah * (d.produk.volume_sampah or 0)
        }
        for d in qs if d.produk
    ]

    hasil = sorted(hasil, key=lambda x: x["volume_sampah"], reverse=True)
    return hasil[:10]


def get_top10_member_sampah(start_date=None, end_date=None):
    qs = DetailPenjualan.objects.select_related("produk", "transaksi")

    if start_date and end_date:
        qs = qs.filter(transaksi__tanggal__range=(start_date, end_date))

    data = {}
    for d in qs:
        if not d.produk or not d.transaksi.nama_member:
            continue
        nama = d.transaksi.nama_member
        data[nama] = data.get(nama, 0) + d.jumlah * (d.produk.volume_sampah or 0)

    hasil = [{"nama_member": k, "total_sampah": v} for k, v in data.items()]
    hasil = sorted(hasil, key=lambda x: x["total_sampah"], reverse=True)
    return hasil[:10]