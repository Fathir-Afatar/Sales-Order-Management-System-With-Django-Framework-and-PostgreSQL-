# Standard library
from datetime import datetime, date, timedelta
import calendar

# Third-party
import pandas as pd

# Django
from django.db.models import (Sum, Count, F, Case, When,
                              IntegerField, ExpressionWrapper, FloatField, Q)
from django.db.models.functions import (TruncWeek, TruncMonth, 
                                        TruncDate, TruncDay, Coalesce)

# Local application
from pos_pintar.models.transaksi import (
    DetailPenjualan, TransaksiPembelian, 
    TransaksiPenjualan, DetailPembelian, TransaksiLuarPenjualan
    )
from pos_pintar.models.master import (Supplier, Member, 
                                      ExpenseTransaction, ExpenseAccount)
from pos_pintar.models.log import LogStok
from pos_pintar.models.produk import Produk

"""
laporan_services.py
-------------------
Service layer for the reporting module in POS Pintar.

Responsibilities:
- Query and aggregate data from the database.
- Implement business logic for sales, purchases, expenses, supplier, 
    stock, waste, nutrition reports.
- Return structured data for views and helpers.

Notes:
- This module does not render HTML.
- Functions here focus solely on data integrity and backend processing.
"""

# ------ Ringkasan

def get_ringkasan_tahunan(year):
    months = []
    penjualan = []
    pembelian = []
    pengeluaran = []
    penjualan_void = []
    pembelian_void = []

    total_penjualan_year = 0
    total_pembelian_year = 0
    total_pengeluaran_year = 0
    total_penjualan_void_year = 0
    total_pembelian_void_year = 0
    
    for m in range(1, 13):
        start_date = date(year, m, 1)
        end_date = date(year, m, calendar.monthrange(year, m)[1])

        total_penjualan = TransaksiPenjualan.objects.filter(
            tanggal__range=(start_date, end_date)
        ).exclude(status="VOID").aggregate(Sum("total_harga"))["total_harga__sum"] or 0

        total_pembelian = TransaksiPembelian.objects.filter(
            tanggal__range=(start_date, end_date)
        ).exclude(status="VOID").aggregate(Sum("total_harga"))["total_harga__sum"] or 0

        total_pengeluaran = ExpenseTransaction.objects.filter(
            date__range=(start_date, end_date)
        ).aggregate(Sum("amount"))["amount__sum"] or 0

        total_penjualan_void = TransaksiPenjualan.objects.filter(
            tanggal__range=(start_date, end_date), status="VOID"
        ).aggregate(Sum("total_harga"))["total_harga__sum"] or 0

        total_pembelian_void = TransaksiPembelian.objects.filter(
            tanggal__range=(start_date, end_date), status="VOID"
        ).aggregate(Sum("total_harga"))["total_harga__sum"] or 0

        months.append(calendar.month_abbr[m])
        penjualan.append(total_penjualan)
        pembelian.append(total_pembelian)
        pengeluaran.append(total_pengeluaran)
        penjualan_void.append(total_penjualan_void)
        pembelian_void.append(total_pembelian_void)

        # akumulasi tahunan
        total_penjualan_year += total_penjualan
        total_pembelian_year += total_pembelian
        total_pengeluaran_year += total_pengeluaran
        total_penjualan_void_year += total_penjualan_void
        total_pembelian_void_year += total_pembelian_void

    return {
        "year": year,
        "months": months,
        "penjualan": penjualan,
        "pembelian": pembelian,
        "pengeluaran": pengeluaran,
        "penjualan_void": penjualan_void,
        "pembelian_void": pembelian_void,
        "total_penjualan_year": total_penjualan_year,
        "total_pengeluaran_year": total_pengeluaran_year,
        "total_pembelian_year": total_pembelian_year,
        "total_penjualan_void_year": total_penjualan_void_year,
        "total_pembelian_void_year": total_pembelian_void_year,
    }


def get_member_belanja_per_tipe(year):
    months = [calendar.month_abbr[m] for m in range(1, 13)]
    tipe_map = {}

    for tipe in Member.objects.values_list("tipe", flat=True).distinct():
        tipe_map[tipe] = []
        for m in range(1, 13):
            start_date = date(year, m, 1)
            end_date = date(year, m, calendar.monthrange(year, m)[1])
            total = (TransaksiPenjualan.objects
                     .filter(tanggal__range=(start_date, end_date),
                             kode_member__tipe=tipe)
                     .exclude(status="VOID")
                     .aggregate(Sum("total_harga"))["total_harga__sum"] or 0)
            tipe_map[tipe].append(total)

    return {"year": year, "months": months, "tipe_data": tipe_map}

def get_member_belanja_per_ranting(year):
    months = [calendar.month_abbr[m] for m in range(1, 13)]
    ranting_map = {}

    for tipe in Member.objects.values_list("tipe", flat=True).distinct():
        ranting_map[tipe] = []
        for m in range(1, 13):
            start_date = date(year, m, 1)
            end_date = date(year, m, calendar.monthrange(year, m)[1])
            total = (TransaksiPenjualan.objects
                     .filter(tanggal__range=(start_date, end_date),
                             kode_member__tipe=tipe)
                     .exclude(status="VOID")
                     .aggregate(Sum("total_harga"))["total_harga__sum"] or 0)
            ranting_map[tipe].append(total)

    return {"year": year, "months": months, "ranting_data": ranting_map}

def get_supplier_ringkasan(year):
    months = [calendar.month_abbr[m] for m in range(1, 13)]
    supplier_map = {}

    # ambil semua supplier unik
    suppliers = Supplier.objects.all()

    for supplier in suppliers:
        supplier_map[supplier.nama_supplier] = []
        for m in range(1, 13):
            start_date = date(year, m, 1)
            end_date = date(year, m, calendar.monthrange(year, m)[1])

            total_harga = (TransaksiPembelian.objects
                .filter(
                    tanggal__range=(start_date, end_date),
                    supplier=supplier
                )
                .filter(Q(status="SUKSES") | Q(status__isnull=True))
                .aggregate(total=Sum("total_harga"))["total"] or 0)

            supplier_map[supplier.nama_supplier].append(total_harga)

    return {"year": year, "months": months, "supplier_data": supplier_map}

def get_produk_kategori_ringkasan(year):
    months = [calendar.month_abbr[m] for m in range(1, 13)]
    kategori_map = {}

    # ambil semua kategori unik
    kategori_list = Produk.objects.values_list("kategori_produk", flat=True).distinct()

    for kategori in kategori_list:
        kategori_map[kategori or "Tanpa Merk"] = []
        for m in range(1, 13):
            start_date = date(year, m, 1)
            end_date = date(year, m, calendar.monthrange(year, m)[1])

            total_jual = (DetailPenjualan.objects
                .filter(
                    transaksi__tanggal__range=(start_date, end_date),
                    transaksi__status="SELESAI",
                    produk__kategori_produk=kategori
                )
                .aggregate(total=Sum("harga_satuan"))["total"] or 0)

            kategori_map[kategori or "Tanpa Merk"].append(total_jual)

    return {"year": year, "months": months, "kategori_data": kategori_map}


def get_pengeluaran_per_akun_tahunan(year):
    months = [calendar.month_abbr[m] for m in range(1, 13)]
    akun_map = {}

    akun_list = ExpenseAccount.objects.all()

    for akun in akun_list:
        values = []
        total_year = 0
        for m in range(1, 13):
            start_date = date(year, m, 1)
            end_date = date(year, m, calendar.monthrange(year, m)[1])

            total = (ExpenseTransaction.objects
                .filter(date__range=(start_date, end_date),
                        category__account=akun)
                .aggregate(total=Sum("amount"))["total"] or 0)

            values.append(total)
            total_year += total

        akun_map[akun.name] = {
            "values": values,       # list per bulan
            "total_year": total_year,  # total tahunan
        }

    return {"year": year, "months": months, "akun_data": akun_map}


# ------- Penjualan

def get_penjualan_ringkasan_range(start_date, end_date):
    qs = TransaksiPenjualan.objects.filter(tanggal__range=(start_date, end_date))
    total_voucher = qs.aggregate(voucher=Sum("voucher"))["voucher"] or 0

    qs_valid = qs.filter(
        Q(status="DRAFT") |
        Q(status="SELESAI"))

    qs_void = qs.filter(tanggal__range=(start_date, end_date), status="VOID")

    # Total Penjualan dari detail
    details = DetailPenjualan.objects.filter(transaksi__tanggal__range=(
        start_date, end_date), transaksi__status=("SELESAI"))
    
    # Total Penjualan hanya VOID
    details_void = DetailPenjualan.objects.filter(transaksi__tanggal__range=(
        start_date, end_date), transaksi__status=("VOID"))
    total_penjualan_void = details_void.aggregate(
        total=Sum(F("harga_satuan") * F("jumlah"))
    )["total"] or 0

    total_penjualan = (details.aggregate(
        total=Sum(F("harga_satuan") * F("jumlah"))
    )["total"] or 0) - total_voucher

    # Total Laba: margin per produk + ongkos kirim
    total_laba_margin = details.aggregate(
        total=Sum((F("harga_satuan") - Coalesce(F("harga_beli"), F("produk__harga_beli"))) * F("jumlah")))["total"] or 0

    total_ongkos = qs_valid.aggregate(
        total=Sum("ongkos_kirim")
    )["total"] or 0

    total_laba = total_laba_margin + total_ongkos - total_voucher

    return {
        "jumlah_hari": qs.values("tanggal").distinct().count(),
        "jumlah_transaksi": qs_valid.count(),
        "jumlah_void": qs_void.count(),
        "total_penjualan": total_penjualan,
        "total_penjualan_void": total_penjualan_void,
        "total_laba": total_laba,
        "total_ongkos": total_ongkos,
        "total_voucher": total_voucher,
    }

def get_penjualan_detail_per_member(start_date, end_date):
    qs = TransaksiPenjualan.objects.filter(tanggal__range=(start_date, end_date))
    qs = qs.values("nama_member").annotate(
        total=Sum("total_harga")
    )
    return list(qs)

def get_penjualan_produk_range(start_date, end_date):
    """
    Deprecated: This function is no longer used.
    """
    qs = DetailPenjualan.objects.filter(transaksi__tanggal__range=(
        start_date, end_date))
    hasil = []
    # pakai values_list + flat=True
    for nama in qs.values_list("produk__nama_produk", flat=True).distinct():
        items = qs.filter(produk__nama_produk=nama)
        jumlah = sum([i.jumlah for i in items])
        pendapatan = sum([i.subtotal for i in items])
        laba = sum([
            (i.harga_satuan - (i.harga_beli)) * i.jumlah
            for i in qs
        ])
        hasil.append({
            "produk__nama_produk": nama,
            "jumlah": jumlah,
            "pendapatan": pendapatan,
            "laba": laba,
        })
    return hasil
    
def get_penjualan_member_range(start_date, end_date):
    """
    Deprecated: This function is no longer used.
    """
    qs = TransaksiPenjualan.objects.filter(tanggal__range=(start_date, end_date))
    hasil = []

    for member_obj in Member.objects.all():
        member_trans = qs.filter(kode_member_id=member_obj.id_member)
        total_belanja = sum([t.total_harga for t in member_trans])
        details = DetailPenjualan.objects.filter(transaksi__in=member_trans)
        kontribusi = sum([(d.harga_satuan - (d.harga_beli if d.produk else 0)) 
                          * d.jumlah for d in details])
        frekuensi = member_trans.count()
        hasil.append({
            "member__kode": member_obj.kode_member,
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
    return hasil

# ----- Pembelian

def get_pembelian_ringkasan(start_date=None, end_date=None):#
    if start_date and end_date:
        start_date = datetime.strptime(start_date, "%Y-%m-%d").date()
        end_date = datetime.strptime(end_date, "%Y-%m-%d").date()
        qs = TransaksiPembelian.objects.filter(
            tanggal__range=(start_date, end_date)).filter(
                Q(status="SUKSES") | Q(status="") | Q(status__isnull=True))
    else:
        qs = TransaksiPembelian.objects.filter(
            Q(status="SUKSES") | Q(status="") | Q(status__isnull=True)
        )

    qs = qs.values("supplier__nama_supplier").annotate(
        frekuensi=Count("id_pembelian"),
        total=Sum("total_harga")
    )
    return qs.aggregate(
        frekuensi=Count("id_pembelian"),
        total=Sum("total_harga")
    )


def get_pembelian_ringkasan_void(start_date=None, end_date=None):#
    if start_date and end_date:
        start_date = datetime.strptime(start_date, "%Y-%m-%d").date()
        end_date = datetime.strptime(end_date, "%Y-%m-%d").date()
        qs = TransaksiPembelian.objects.filter(
            tanggal__range=(start_date, end_date),
            status="VOID"
        )
    else:
        qs = TransaksiPembelian.objects.filter(status="VOID")

    qs = qs.values("supplier__nama_supplier").annotate(
        frekuensi=Count("id_pembelian"),
        total=Sum("total_harga")
    )
    return qs.aggregate(
        frekuensi=Count("id_pembelian"),
        total=Sum("total_harga")
    )


def get_pembelian_harian(start_date=None, end_date=None):#
    qs = TransaksiPembelian.objects.filter(
        tanggal__range=(start_date, end_date)
                        ).filter(Q(status="SUKSES") | Q(status="") |
                                 Q(status__isnull=True)
                        ).values("tanggal").annotate(
        total=Sum("total_harga")
    ).order_by("tanggal")

    return list(qs)


def get_pembelian_mingguan(start_date, end_date):#
    qs = TransaksiPembelian.objects.filter(
        tanggal__range=[start_date, end_date]
    ).filter(Q(status="SUKSES") | Q(status="") | Q(status__isnull=True)
    ).annotate(
        minggu=TruncWeek("tanggal")
    ).values("minggu").annotate(
        total=Sum("total_harga")
    ).order_by("minggu")

    return qs

def get_pembelian_ringkasan_detail(start_date=None, end_date=None):#
    qs = TransaksiPembelian.objects.filter(
        Q(status="SUKSES") | Q(status="") | Q(status__isnull=True)
    )
    if start_date and end_date:
        qs = qs.filter(tanggal__range=(start_date, end_date))

    return list(
        qs.values("supplier__nama_supplier").annotate(
            frekuensi=Count("id_pembelian"),
            total=Sum("total_harga")
        )
    )


def get_top_supplier_total(start_date=None, end_date=None):
    """
    Deprecated: This function is no longer used.
    """
    qs = TransaksiPembelian.objects.filter(
        tanggal__range=(start_date, end_date)
    ).values("supplier__nama_supplier").annotate(
        total=Sum("total_harga")
    ).order_by("-total")[:10]

    return list(qs)

def get_top_suplier_frekuensi(start_date=None, end_date=None):
    """
    Deprecated: This function is no longer used.
    """
    qs = TransaksiPembelian.objects.filter(
        tanggal__range=(start_date, end_date)
    ).values("supplier__nama_supplier").annotate(
        frekuensi=Count("id_pembelian")
    ).order_by("-frekuensi")[:10]

    return list(qs)


def get_pembelian_bulanan(start_date, end_date):
    """
    Deprecated: This function is no longer used.
    """
    qs = TransaksiPembelian.objects.filter(
        tanggal__range=[start_date, end_date]
    ).annotate(
        bulan=TruncMonth("tanggal")
    ).values("bulan").annotate(
        total=Sum("total")
    ).order_by("bulan")

    return qs

# ----- Pengeluaran

def get_pengeluaran_ringkasan(start_date=None, end_date=None):###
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
        "category__account__description",
        "category__name",
        "note"
    ).annotate(total=Sum("amount"))

    return list(qs)


def get_pengeluaran_harian(start_date=None, end_date=None):##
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


def get_pengeluaran_per_akun(start_date=None, end_date=None):#
    if start_date and end_date:
        start_date = datetime.strptime(start_date, "%Y-%m-%d").date()
        end_date = datetime.strptime(end_date, "%Y-%m-%d").date()
    else:
        today = date.today()
        start_date = today.replace(day=1)
        end_date = today

    qs = ExpenseTransaction.objects.filter(date__range=(start_date, end_date)) \
        .values(
            "category__account__id",
            "category__account__name",
            "category__account__description",
            "category__name"
        ).annotate(total=Sum("amount")) \
        .order_by("category__account__name", "category__name")

    akun_dict = {}
    for row in qs:
        akun_id = row["category__account__id"]
        if akun_id not in akun_dict:
            akun_dict[akun_id] = {
                "nama_akun": row["category__account__name"],
                "deskripsi": row["category__account__description"],
                "kategori": [],
                "total_akun": 0
            }
        akun_dict[akun_id]["kategori"].append({
            "nama_kategori": row["category__name"],
            "total": row["total"]
        })
        akun_dict[akun_id]["total_akun"] += row["total"]

    return list(akun_dict.values())

def get_pengeluaran_total(start_date=None, end_date=None):#
    if start_date and end_date:
        start_date = datetime.strptime(start_date, "%Y-%m-%d").date()
        end_date = datetime.strptime(end_date, "%Y-%m-%d").date()
        qs = ExpenseTransaction.objects.filter(date__range=(start_date, end_date))
    else:
        today = date.today()
        start_date = today.replace(day=1)
        end_date = today
        qs = ExpenseTransaction.objects.filter(date__range=(start_date, end_date))

    return qs.aggregate(total=Sum("amount"))["total"] or 0

def get_pengeluaran_harian_per_akun(start_date=None, end_date=None):#
    if start_date and end_date:
        start_date = datetime.strptime(start_date, "%Y-%m-%d").date()
        end_date = datetime.strptime(end_date, "%Y-%m-%d").date()
    else:
        today = date.today()
        start_date = today.replace(day=1)
        end_date = today

    qs = ExpenseTransaction.objects.filter(date__range=(start_date, end_date)) \
        .annotate(tanggal=TruncDate("date")) \
        .values("tanggal", "category__account__name") \
        .annotate(total=Sum("amount")) \
        .order_by("tanggal", "category__account__name")

    return list(qs), start_date, end_date

# Gizi
def get_gizi_ringkasan():#
    """
    Deprecated: This function is no longer used.
    """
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

def get_gizi_per_produk():#
    """
    Deprecated: This function is no longer used.
    """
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
def get_ringkasan_sampah_per_jenis(start_date=None, end_date=None):#
    """
    Deprecated: This function is no longer used.
    """
    qs = DetailPenjualan.objects.select_related("produk", "transaksi")
    print(qs.count())
    for d in qs[:5]:
        if d.produk and d.produk.volume_sampah is not None:
            print(d.jumlah, d.produk, d.produk.volume_sampah)
        else:
            print(d.jumlah, d.produk, "volume_sampah kosong")

    if start_date and end_date:
        qs = qs.filter(transaksi__tanggal__range=(start_date, end_date))

    ringkasan = {}
    for d in qs:
        if not d.produk or d.produk.volume_sampah is None:
            continue
        jenis = d.produk.jenis_sampah or "lainnya"
        volume = d.jumlah * (d.produk.volume_sampah or 0)
        ringkasan[jenis] = ringkasan.get(jenis, 0) + volume

    return [{"jenis_sampah": k, "total_volume": v} for k, v in ringkasan.items()]

def get_top10_produk_sampah(start_date=None, end_date=None):#
    """
    Deprecated: This function is no longer used.
    """
    qs = DetailPenjualan.objects.select_related("produk", "transaksi")

    if start_date and end_date:
        qs = qs.filter(transaksi__tanggal__range=(start_date, end_date))

    data = {}
    jenis_map = {}
    for d in qs:
        if not d.produk:
            continue
        nama = d.produk.nama_produk or "(Tanpa Nama)"
        volume = d.jumlah * (d.produk.volume_sampah or 0)
        data[nama] = data.get(nama, 0) + volume
        jenis_map[nama] = d.produk.jenis_sampah or "lainnya"

    hasil = [
        {"nama_produk": nama, "jenis_sampah": jenis_map[nama],
         "volume_sampah": volume}
        for nama, volume in data.items()
    ]

    hasil = sorted(hasil, key=lambda x: x["volume_sampah"], reverse=True)
    return hasil[:10]

def get_top10_member_sampah(start_date=None, end_date=None):#
    """
    Deprecated: This function is no longer used.
    """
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

# Member
def get_ringkasan_member(start_date=None, end_date=None):#

    qs = TransaksiPenjualan.objects.filter(
        tanggal__range=(start_date, end_date),
        status="SELESAI"
        )

    # Ringkasan per Status
    status_summary = qs.values("kode_member__tipe") \
        .annotate(jumlah_transaksi=Sum("total_harga"), 
                  frekuensi=Count("id_transaksi"))

    ranting_summary = qs.values("kode_member__ranting") \
        .annotate(jumlah_transaksi=Sum("total_harga"), 
                  frekuensi=Count("id_transaksi"))

    return {
        "status": list(status_summary),
        "ranting": list(ranting_summary),
        "periode": f"{start_date.strftime('%B %Y')}"
    }

def get_linechart_tipe(start_date, end_date):#
    qs = (TransaksiPenjualan.objects
          .filter(tanggal__range=(start_date, end_date), status="SELESAI")
          .annotate(tgl=TruncDate("tanggal"))
          .values("tgl", "kode_member__tipe")
          .annotate(jumlah_transaksi=Sum("total_harga"))
          .order_by("tgl"))
    return list(qs)

def get_linechart_ranting(start_date, end_date):#
    qs = (TransaksiPenjualan.objects
          .filter(tanggal__range=(start_date, end_date), status="SELESAI")
          .annotate(tgl=TruncDate("tanggal"))
          .values("tgl", "kode_member__ranting")
          .annotate(jumlah_transaksi=Sum("total_harga"))
          .order_by("tgl"))
    return list(qs)

def get_detail_member(start_date, end_date):###
    qs = (DetailPenjualan.objects
          .filter(transaksi__tanggal__range=(start_date, end_date), 
                  transaksi__status="SELESAI")
          .annotate(
              laba=ExpressionWrapper(
                  (F("harga_satuan") - Coalesce(F("harga_beli"), F("produk__harga_beli"))) * F("jumlah"),
                  output_field=FloatField()
              )
          )
          .values(
              "transaksi__kode_member__id_member",
              "transaksi__kode_member__kode_member",
              "transaksi__kode_member__nama",
              "transaksi__kode_member__influencer__nama",
              "transaksi__kode_member__tipe",
              "transaksi__kode_member__ranting",
          )
          .annotate(
              total_belanja=Sum(F("harga_satuan") * F("jumlah")),
              kontribusi=Sum("laba") + Sum("transaksi__ongkos_kirim")
          )
          .order_by("transaksi__kode_member__tipe", 
                    "transaksi__kode_member__nama"))

    data = []
    for d in qs:
        data.append({
            "id_member": d["transaksi__kode_member__id_member"],
            "kode_member": d["transaksi__kode_member__kode_member"],
            "nama": d["transaksi__kode_member__nama"],
            "influencer": d["transaksi__kode_member__influencer__nama"],
            "tipe": d["transaksi__kode_member__tipe"],
            "ranting": d["transaksi__kode_member__ranting"],
            "total_belanja": d["total_belanja"] or 0,
            "kontribusi": d["kontribusi"] or 0,
        })
    # Tambahkan member yang hanya punya transaksi luar
    qs_luar = (TransaksiLuarPenjualan.objects
               .filter(tanggal__gte=start_date, tanggal__lte=end_date)
               .values("member__id_member",
                       "member__kode_member",
                       "member__nama",
                       "member__influencer__nama",
                       "member__tipe",
                       "member__ranting")
                .annotate(total_belanja=Sum("nominal"),
                          kontribusi=Sum("laba"))
                .order_by("member__tipe", "member__nama"))
    for d in qs_luar:
        # cek apakah sudah ada di data
        if not any(m["id_member"] == d["member__id_member"] for m in data):
            data.append({
                "id_member": d["member__id_member"],
                "kode_member": d["member__kode_member"],
                "nama": d["member__nama"],
                "influencer": d["member__influencer__nama"],
                "tipe": d["member__tipe"],
                "ranting": d["member__ranting"],
                "total_belanja": d["total_belanja"] or 0,
                "kontribusi": d["kontribusi"] or 0,
            })
    return data

def get_detail_member_tahunan(tahun):#
    start_date = date(tahun, 1, 1)
    end_date = date(tahun, 12, 31)

    qs = (DetailPenjualan.objects
          .filter(transaksi__tanggal__range=(start_date, end_date), 
                  transaksi__status="SELESAI")
          .annotate(
              bln=TruncMonth("transaksi__tanggal"),
              laba=ExpressionWrapper(
                  (F("harga_satuan") - Coalesce(F("harga_beli"), F("produk__harga_beli"))) * F("jumlah"),
                  output_field=FloatField()
              )
          )
          .values(
              "bln",
              "transaksi__kode_member__id_member",
              "transaksi__kode_member__kode_member",
              "transaksi__kode_member__nama",
              "transaksi__kode_member__influencer__nama",
              "transaksi__kode_member__tipe",
              "transaksi__kode_member__ranting",
          )
          .annotate(
              total_belanja=Sum(F("harga_satuan") * F("jumlah")),
              kontribusi=Sum("laba") + Sum("transaksi__ongkos_kirim")
          )
          .order_by("bln", "transaksi__kode_member__tipe", 
                    "transaksi__kode_member__nama"))

    data = []
    for d in qs:
        data.append({
            "bulan": d["bln"].strftime("%B %Y"),
            "id_member": d["transaksi__kode_member__id_member"],
            "kode_member": d["transaksi__kode_member__kode_member"],
            "nama": d["transaksi__kode_member__nama"],
            "influencer": d["transaksi__kode_member__influencer__nama"],
            "tipe": d["transaksi__kode_member__tipe"],
            "ranting": d["transaksi__kode_member__ranting"],
            "total_belanja": d["total_belanja"] or 0,
            "kontribusi": d["kontribusi"] or 0,
        })
    return data

def get_ringkasan_member_tipe(start_date, end_date):#
    qs = (DetailPenjualan.objects
          .filter(transaksi__tanggal__range=(start_date, end_date),
                  transaksi__status="SELESAI")
          .annotate(
              laba=ExpressionWrapper(
                  (F("harga_satuan") - Coalesce(F("harga_beli"), F("produk__harga_beli"))) * F("jumlah"),
                  output_field=FloatField()
              )
          )
          .values("transaksi__kode_member__tipe")
          .annotate(
              total_belanja=Sum(F("harga_satuan") * F("jumlah")),
              kontribusi=Sum("laba") + Sum("transaksi__ongkos_kirim")
          )
          .order_by("transaksi__kode_member__tipe"))
    return list(qs)

def get_ringkasan_member_ranting(start_date, end_date):#
    qs = (DetailPenjualan.objects
          .filter(transaksi__tanggal__range=(start_date, end_date),
                  transaksi__status="SELESAI")
          .annotate(
              laba=ExpressionWrapper(
                  (F("harga_satuan") - Coalesce(F("harga_beli"), F("produk__harga_beli"))) * F("jumlah"),
                  output_field=FloatField()
              ))
          .values("transaksi__kode_member__ranting")
          .annotate(
              total_belanja=Sum(F("harga_satuan") * F("jumlah")),
              kontribusi=Sum("laba") + Sum("transaksi__ongkos_kirim")
          )
          .order_by("transaksi__kode_member__ranting"))

    data = []
    for d in qs:
        ranting_val = d["transaksi__kode_member__ranting"]
        ranting = ranting_val if ranting_val not in [None, ""] else "Tanpa Ranting"
        data.append({
            "ranting": ranting,
            "total_belanja": d["total_belanja"] or 0,
            "kontribusi": d["kontribusi"] or 0,
        })
    return data

# ---- Produk

def get_ringkasan_produk(start_date, end_date):#
    qs = DetailPenjualan.objects.filter(
        transaksi__tanggal__date__gte=start_date,
        transaksi__tanggal__date__lte=end_date,
        transaksi__status="SELESAI")
    
    agg = qs.aggregate(
        qty=Sum("jumlah"),
        beli=Sum(F("jumlah") * F("produk__harga_beli")),
        jual=Sum(F("jumlah") * F("harga_satuan")),
        laba=Sum(ExpressionWrapper(
            (F("harga_satuan") - Coalesce(F("harga_beli"), F("produk__harga_beli"))) * F("jumlah"),
            output_field=FloatField()
        ))
    )
    return {
        "total_qty": agg["qty"] or 0,
        "total_beli": agg["beli"] or 0,
        "total_jual": agg["jual"] or 0,
        "total_laba": agg["laba"] or 0,
    }

def get_linechart_jual(start_date, end_date):#
    qs = (DetailPenjualan.objects
          .filter(transaksi__tanggal__date__gte=start_date,
                  transaksi__tanggal__date__lte=end_date)
          .values("transaksi__tanggal__date")
          .annotate(total=Sum(F("jumlah") * F("harga_satuan")))
          .order_by("transaksi__tanggal__date"))
    return qs

def get_linechart_qty(start_date, end_date):#
    qs = (DetailPenjualan.objects
          .filter(transaksi__tanggal__date__gte=start_date,
                  transaksi__tanggal__date__lte=end_date,
                  transaksi__status="SELESAI")
          .values("transaksi__tanggal__date")
          .annotate(total=Sum("jumlah"))
          .order_by("transaksi__tanggal__date"))
    return qs

def get_detail_produks(tahun=None, bulan=None):
    """
    Deprecated: This function is no longer used.
    """
    qs = Produk.objects.all()

    # filter tahun penuh
    if tahun:
        qs = qs.filter(detailpenjualan__transaksi__tanggal__year=tahun)

    # filter bulan spesifik (override tahun)
    if bulan:
        qs = qs.filter(detailpenjualan__transaksi__tanggal__month=bulan)

    qs = (qs.filter(
            Q(detailpenjualan__transaksi__status="SELESAI") |
            Q(detailpenjualan__transaksi__status__isnull=True) |
            Q(detailpenjualan__transaksi__status="")
        )
        .exclude(detailpenjualan__transaksi__status="VOID")
        .annotate(
            qty=Sum("detailpenjualan__jumlah"),
            total_beli=Sum(
                F("detailpenjualan__jumlah") *
                Coalesce(F("detailpenjualan__harga_beli"), F("harga_beli"))
            ),
            total_jual=Sum(F("detailpenjualan__jumlah") * 
                           F("detailpenjualan__harga_satuan")),
            total_laba=Sum(
                F("detailpenjualan__jumlah") *
                (F("detailpenjualan__harga_satuan") -
                 Coalesce(F("detailpenjualan__harga_beli"), F("harga_beli")))
            )
        )
        .order_by("-qty"))

    return [
        {
            "id_produk": p.id_produk,
            "nama_produk": p.nama_produk,
            "qty": p.qty or 0,
            "total_beli": p.total_beli or 0,
            "total_jual": p.total_jual or 0,
            "total_laba": p.total_laba or 0,
        }
        for p in qs
    ]

def get_ringkasan_produk_kategori(start_date, end_date):
    qs = (DetailPenjualan.objects
        .filter(transaksi__tanggal__date__gte=start_date,
                transaksi__tanggal__date__lte=end_date,
                transaksi__status="SELESAI")
        .values("produk__kategori_produk")
        .annotate(
            total_qty=Sum("jumlah"),
            total_beli=Sum(F("jumlah") * F("produk__harga_beli")),
            total_jual=Sum(F("jumlah") * F("harga_satuan")),
            total_laba=ExpressionWrapper(
                  (F("harga_satuan") - Coalesce(F("harga_beli"), F("produk__harga_beli"))) * F("jumlah"),
                  output_field=FloatField()
              )
        )
        .order_by("-total_qty"))
    
    return [
        {
            "kategori": r["produk__kategori_produk"] or "Tanpa Merk",
            "total_qty": r["total_qty"] or 0,
            "total_beli": r["total_beli"] or 0,
            "total_jual": r["total_jual"] or 0,
            "total_laba": r["total_laba"] or 0,
        }
        for r in qs
    ]

def get_detail_produk(start_date, end_date):#
    qs = (Produk.objects
        .filter(detailpenjualan__transaksi__tanggal__date__gte=start_date,
                detailpenjualan__transaksi__tanggal__date__lte=end_date,
                detailpenjualan__transaksi__status="SELESAI")
        .annotate(
            qty=Sum("detailpenjualan__jumlah"),
            total_beli=Sum(F("detailpenjualan__jumlah") * Coalesce(
                F("detailpenjualan__harga_beli"), F("harga_beli"))),
            total_jual=Sum(F("detailpenjualan__jumlah") * 
                           F("detailpenjualan__harga_satuan")),
            total_laba=Sum(
                F("detailpenjualan__jumlah") *
                (F("detailpenjualan__harga_satuan") - Coalesce(
                    F("detailpenjualan__harga_beli"), F("harga_beli")))
            )
        )
        .order_by("-qty"))
    
    # return list of dict biar gampang dipakai di export
    return [
        {
            "id_produk": p.id_produk,
            "nama_produk": p.nama_produk,
            "qty": p.qty or 0,
            "total_beli": p.total_beli or 0,
            "total_jual": p.total_jual or 0,
            "total_laba": p.total_laba or 0,
        }
        for p in qs
    ]

def get_detail_produk_tahunan(tahun):#
    qs = (Produk.objects
        .filter(detailpenjualan__transaksi__tanggal__year=tahun,
                detailpenjualan__transaksi__status="SELESAI")
        .annotate(
            qty=Sum("detailpenjualan__jumlah"),
            total_beli=Sum(F("detailpenjualan__jumlah") * F("harga_beli")),
            total_jual=Sum(F("detailpenjualan__jumlah") * 
                           F("detailpenjualan__harga_satuan")),
            total_laba=Sum(
                F("detailpenjualan__jumlah") *
                (F("detailpenjualan__harga_satuan") - Coalesce(
                    F("detail_penjualan__harga_beli"), F("harga_beli")))
            )
        )
        .order_by("-qty"))
    
    return [
        {
            "id_produk": p.id_produk,
            "nama_produk": p.nama_produk,
            "qty": p.qty or 0,
            "total_beli": p.total_beli or 0,
            "total_jual": p.total_jual or 0,
            "total_laba": p.total_laba or 0,
        }
        for p in qs
    ]

# Supplier

def get_ringkasan_supplier(start_date, end_date):#
    qs_transaksi = TransaksiPembelian.objects.filter(
        tanggal__gte=start_date,
        tanggal__lte=end_date,
    ).filter(Q(status="SUKSES") | Q(status__isnull=True))

    jumlah_supplier = qs_transaksi.values("supplier").distinct().count()
    jumlah_transaksi = qs_transaksi.count()
    total_harga = qs_transaksi.aggregate(total=Sum("total_harga"))["total"] or 0

    qty_terbeli = (DetailPembelian.objects
        .filter(pembelian__tanggal__gte=start_date,
                pembelian__tanggal__lte=end_date,
                )
        .filter(Q(pembelian__status="SUKSES") | Q(pembelian__status__isnull=True))
        .aggregate(total=Sum("qty"))["total"] or 0)

    return {
        "jumlah_supplier": jumlah_supplier,
        "jumlah_transaksi": jumlah_transaksi,
        "total_harga": total_harga,
        "qty_terbeli": qty_terbeli,
    }

def get_linechart_supplier_total(start_date, end_date):#
    qs = (TransaksiPembelian.objects
        .filter(tanggal__gte=start_date, tanggal__lte=end_date)
        .filter(Q(status="SUKSES") | Q(status__isnull=True))
        .annotate(hari=TruncDay("tanggal"))
        .values("hari")
        .annotate(total=Sum("total_harga"))
        .order_by("hari"))
    return list(qs)

def get_linechart_supplier_qty(start_date, end_date):#
    qs = (DetailPembelian.objects
        .filter(pembelian__tanggal__gte=start_date,
                pembelian__tanggal__lte=end_date)
        .filter(Q(pembelian__status="SUKSES") | Q(pembelian__status__isnull=True))
        .annotate(hari=TruncDay("pembelian__tanggal"))
        .values("hari")
        .annotate(qty=Sum("qty"))
        .order_by("hari"))
    return list(qs)

def get_detail_supplier(start_date, end_date):###
    # ambil total pembelian & transaksi per supplier
    pembelian_qs = (TransaksiPembelian.objects
        .filter(
            tanggal__gte=start_date,
            tanggal__lte=end_date
        )
        .filter(Q(status="SUKSES") | Q(status__isnull=True) | Q(status=""))
        .exclude(status="VOID")
        .values("supplier_id", "supplier__nama_supplier")
        .annotate(
            total_pembelian=Sum("total_harga"),
            total_transaksi=Count("id_pembelian", distinct=True),
        ))

    # ambil qty & jumlah produk per supplier
    detail_qs = (DetailPembelian.objects
        .filter(
            pembelian__tanggal__gte=start_date,
            pembelian__tanggal__lte=end_date
        )
        .filter(Q(pembelian__status="SUKSES") | Q(pembelian__status__isnull=True) | 
                Q(pembelian__status=""))
        .exclude(pembelian__status="VOID")
        .values("pembelian__supplier_id")
        .annotate(
            qty_terbeli=Sum("qty"),
            jumlah_produk=Count("kode_produk", distinct=True),
        ))

    # gabungkan hasil
    detail_map = {d["pembelian__supplier_id"]: d for d in detail_qs}

    data = []
    for row in pembelian_qs:
        supplier_id = row["supplier_id"]
        detail = detail_map.get(supplier_id, {})
        data.append({
            "id_supplier": supplier_id,
            "nama_supplier": row["supplier__nama_supplier"],
            "qty_terbeli": detail.get("qty_terbeli", 0),
            "total_pembelian": row["total_pembelian"] or 0,
            "total_transaksi": row["total_transaksi"] or 0,
            "jumlah_produk": detail.get("jumlah_produk", 0),
        })

    return data

# Stok
def get_stok_pergerakan(start_date=None, end_date=None):
    """
    Deprecated: This function is no longer used.
    """
    qs = LogStok.objects.filter(tanggal__range=(start_date, end_date)).values(
        "produk__nama_produk", "jenis_perubahan"
    ).annotate(
        stok_awal=Sum("stok_awal"),
        stok_akhir=Sum("stok_akhir")
    )
    return list(qs)

def get_top10_barang(start_date=None, end_date=None):
    qs = LogStok.objects.all()
    if start_date and end_date:
        qs = qs.filter(tanggal__range=(start_date, end_date))

    # keluar = stok_awal - stok_akhir kalau jenis_perubahan = 'keluar'
    qs = qs.values("produk__nama_produk").annotate(
        total_keluar=Sum(
            Case(
                When(jenis_perubahan__iexact="KELUAR", then=F("stok_awal") 
                     - F("stok_akhir")),
                default=0,
                output_field=IntegerField()
            )
        ),
        total_masuk=Sum(
            Case(
                When(jenis_perubahan__iexact="MASUK", then=F("stok_akhir") 
                     - F("stok_awal")),
                default=0,
                output_field=IntegerField()
            )
        )
    ).order_by("-total_keluar")[:10]

    return list(qs)

def get_top10_rusak(start_date=None, end_date=None): 
    qs = LogStok.objects.all()
    if start_date and end_date:
        qs = qs.filter(tanggal__range=(start_date, end_date))

    # ambil log barang yang rusak
    qs = qs.values("produk__nama_produk").annotate(
        total_rusak=Sum(
            Case(
                When(jenis_perubahan__iexact="RUSAK", then=F("stok_awal") 
                     - F("stok_akhir")),
                default=0,
                output_field=IntegerField()
            )
        )
    ).order_by("-total_rusak")[:10]

    return list(qs)

def get_top10_return(start_date=None, end_date=None):
    qs = LogStok.objects.all()
    if start_date and end_date:
        qs = qs.filter(tanggal__range=(start_date, end_date))

    # ambil barang return
    qs = qs.values("produk__nama_produk").annotate(
        total_return=Sum(
            Case(
                When(jenis_perubahan__iexact="RETURN", then=F("stok_awal") 
                     - F("stok_akhir")),
                default=0,
                output_field=IntegerField()
            )
        )
    ).order_by("-total_return")[:10]

    return list(qs)

def get_top10_kantor(start_date=None, end_date=None):
    qs = LogStok.objects.all()
    if start_date and end_date:
        qs = qs.filter(tanggal__range=(start_date, end_date))

    # ambil log barang yang rusak
    qs = qs.values("produk__nama_produk").annotate(
        total_kantor=Sum(
            Case(
                When(jenis_perubahan__iexact="KANTOR", then=F("stok_awal") 
                     - F("stok_akhir")),
                default=0,
                output_field=IntegerField()
            )
        )
    ).order_by("-total_kantor")[:10]

    return list(qs)

def get_masuk_keluar_per_barang(produk_id, start_date=None, end_date=None):
    """
    Deprecated: This function is no longer used.
    """
    qs = LogStok.objects.filter(produk_id=produk_id)

    if start_date and end_date:
        qs = qs.filter(tanggal__range=(start_date, end_date))
    data = qs.aggregate(
        total_masuk=Sum(
            Case(
                When(jenis_perubahan__iexact="MASUK", then=F("stok_akhir") 
                     - F("stok_awal")),
                default=0,
                output_field=IntegerField()
            )
        ),
        total_keluar=Sum(
            Case(
                When(jenis_perubahan__iexact="KELUAR", then=F("stok_awal") 
                     - F("stok_akhir")),
                default=0,
                output_field=IntegerField()
            )
        )
    )
    return data

# ------ Dataset

def get_dataset_produk_kategori(year=None, month=None, kategori=None):##
    months = [
        (1,"Januari"),(2,"Februari"),(3,"Maret"),(4,"April"),(5,"Mei"),
        (6,"Juni"),(7,"Juli"),(8,"Agustus"),(9,"September"),(10,"Oktober"),
        (11,"November"),(12,"Desember")
    ]

    kategori_list = list(
        Produk.objects.exclude(kategori_produk__isnull=True)
        .order_by("kategori_produk")
        .exclude(kategori_produk__exact="")
        .values_list("kategori_produk", flat=True)
        .distinct()
    )

    # tambahkan kategori khusus
    kategori_list += ["Ongkir", "Voucher"]

    dataset = []

    bulan_range = [month] if month else range(1, 13)

    for kat in kategori_list:
        row = {
            "kategori": kat,
            "bulan": {},
            "grand": {"qty": 0, "jumlah": 0, "laba": 0}
        }

        for b in bulan_range:
            if kat == "Ongkir":
                qs = TransaksiPenjualan.objects.filter(
                    tanggal__year=year,
                    tanggal__month=b,
                    status="SELESAI"
                )
                val = qs.aggregate(ongkir=Sum("ongkos_kirim"))["ongkir"] or 0
                bulan_data = {"qty": 0, "jumlah": val, "laba": 0}
                row["grand"]["jumlah"] += val

            elif kat == "Voucher":
                qs = TransaksiPenjualan.objects.filter(
                    tanggal__year=year,
                    tanggal__month=b,
                    status="SELESAI"
                )
                val = qs.aggregate(voucher=Sum("voucher"))["voucher"] or 0
                bulan_data = {"qty": 0, "jumlah": val, "laba": 0}
                row["grand"]["jumlah"] += val

            else:
                qs = DetailPenjualan.objects.filter(
                    transaksi__tanggal__year=year,
                    transaksi__tanggal__month=b,
                    produk__kategori_produk=kat,
                    transaksi__status="SELESAI"
                )
                qty_val = qs.aggregate(qty=Sum("jumlah"))["qty"] or 0
                jumlah_val = qs.aggregate(
                    jumlah=Sum(
                        ExpressionWrapper(F("harga_satuan") * F("jumlah"),
                                          output_field=FloatField()))
                )["jumlah"] or 0
                laba_val = qs.aggregate(
                    laba=Sum(
                        (F("harga_satuan") - Coalesce(
                            F("harga_beli"), F("produk__harga_beli"))) 
                            * F("jumlah"), output_field=FloatField())
                )["laba"] or 0

                bulan_data = {"qty": qty_val, "jumlah": jumlah_val, "laba": laba_val}
                row["grand"]["qty"] += qty_val
                row["grand"]["jumlah"] += jumlah_val
                row["grand"]["laba"] += laba_val

            row["bulan"][b] = bulan_data

        dataset.append(row)
    
    if kategori:
        dataset = [d for d in dataset if d["kategori"] == kategori]
    
    if month:
        months = [m for m in months if m[0] == month]

    return dataset, months, kategori_list

def get_dataset_produk_nama(year=None, month=None, nama_produk=None):##
    months = [
        (1,"Januari"),(2,"Februari"),(3,"Maret"),(4,"April"),(5,"Mei"),(6,"Juni"),
        (7,"Juli"),(8,"Agustus"),(9,"September"),(10,"Oktober"),
        (11,"November"),(12,"Desember")
    ]

    produk_list = list(
        Produk.objects.exclude(nama_produk__isnull=True)
        .exclude(nama_produk__exact="")
        .values_list("nama_produk", flat=True)
        .distinct()
        .order_by("nama_produk")
    )

    # tambahkan produk khusus
    produk_list += ["Ongkir", "Voucher"]

    dataset = []
    bulan_range = [month] if month else range(1, 13)

    for nama in produk_list:
        row = {
            "nama_produk": nama,
            "bulan": {},
            "grand": {"qty": 0, "jumlah": 0, "laba": 0}
        }

        for b in bulan_range:
            if nama == "Ongkir":
                qs = TransaksiPenjualan.objects.filter(
                    tanggal__year=year,
                    tanggal__month=b,
                    status="SELESAI"
                )
                val = qs.aggregate(ongkir=Sum("ongkos_kirim"))["ongkir"] or 0
                bulan_data = {"qty": 0, "jumlah": val, "laba": 0}
                row["grand"]["jumlah"] += val

            elif nama == "Voucher":
                qs = TransaksiPenjualan.objects.filter(
                    tanggal__year=year,
                    tanggal__month=b,
                    status="SELESAI"
                )
                val = qs.aggregate(voucher=Sum("voucher"))["voucher"] or 0
                bulan_data = {"qty": 0, "jumlah":val, "laba": 0}
                row["grand"]["jumlah"] += val

            else:
                qs = DetailPenjualan.objects.filter(
                    transaksi__tanggal__year=year,
                    transaksi__tanggal__month=b,
                    produk__nama_produk=nama,
                    transaksi__status="SELESAI"
                )

                qty_val = qs.aggregate(qty=Sum("jumlah"))["qty"] or 0
                jumlah_val = qs.aggregate(
                    jumlah=Sum(
                        ExpressionWrapper(F("harga_satuan") * F("jumlah"),
                                          output_field=FloatField()))
                )["jumlah"] or 0
                laba_val = qs.aggregate(
                    laba=Sum(
                        (F("harga_satuan") - Coalesce(
                            F("harga_beli"), F("produk__harga_beli"))) 
                            * F("jumlah"), output_field=FloatField())
                )["laba"] or 0

                bulan_data = {
                    "qty": qty_val,
                    "jumlah": jumlah_val,
                    "laba": laba_val
                }
                row["bulan"][b] = bulan_data

                # update grand total
                row["grand"]["qty"] += qty_val
                row["grand"]["jumlah"] += jumlah_val
                row["grand"]["laba"] += laba_val
            
            row["bulan"][b] = bulan_data

        dataset.append(row)
    
    # filter nama produk kalau dipilih
    if nama_produk:
        dataset = [d for d in dataset if d["nama_produk"] == nama_produk]
    
    # filter months kalau bulan dipilih
    if month:
        months = [m for m in months if m[0] == month]

    return dataset, months, produk_list

def get_dataset_member(year=None, month=None, tipe=None, ranting=None):##
    months = [
        (1,"Januari"),(2,"Februari"),(3,"Maret"),(4,"April"),(5,"Mei"),(6,"Juni"),
        (7,"Juli"),(8,"Agustus"),(9,"September"),(10,"Oktober"),
        (11,"November"),(12,"Desember")
    ]

    members = Member.objects.all().order_by("nama")
    if tipe:
        members = members.filter(tipe=tipe)
    if ranting:
        members = members.filter(ranting=ranting)

    dataset = []
    bulan_range = [month] if month else range(1, 13)

    for m in members:
        row = {
            "kode_member": m.kode_member,
            "nama": m.nama,
            "influencer": m.influencer.nama if m.influencer else None,
            "tipe": m.tipe,
            "ranting": m.ranting,
            "bulan": {},
            "grand": {"qty": 0, "belanja": 0, "kontribusi": 0, "luar": 0}
        }

        for b in bulan_range:
            qs = DetailPenjualan.objects.filter(
                transaksi__kode_member=m,
                transaksi__tanggal__year=year,
                transaksi__tanggal__month=b,
                transaksi__status="SELESAI"
            ).aggregate(
                qty=Sum("jumlah"),
                belanja=Sum(F("harga_satuan") * F("jumlah")),
                kontribusi=ExpressionWrapper(Sum(
                    (F("harga_satuan") - Coalesce(
                        F("harga_beli"), F("produk__harga_beli"))) * 
                        F("jumlah")) + Sum("transaksi__ongkos_kirim"),
                        output_field=FloatField())
            )

            qs_luar = TransaksiLuarPenjualan.objects.filter(
                member=m,
                tanggal__year=year,
                tanggal__month=b
            ).aggregate(luar=Sum("nominal"))

            bulan_data = {
                "qty": qs["qty"] or 0,
                "belanja": qs["belanja"] or 0,
                "kontribusi": qs["kontribusi"] or 0,
                "luar": qs_luar["luar"] or 0
            }
            row["bulan"][b] = bulan_data

            for k in row["grand"]:
                row["grand"][k] += bulan_data[k]

        dataset.append(row)

    # filter months keluar dari loop
    if month:
        months = [m for m in months if m[0] == month]

    return dataset, months

def get_dataset_member_kategori_produk(year, tipe=None, ranting=None):##
    # Ambil semua kategori produk
    kategori_list = (Produk.objects.exclude(kategori_produk__isnull=True)
                     .exclude(kategori_produk__exact="")
                     .values_list("kategori_produk", flat=True)
                     .distinct()
                     )
    
    members = Member.objects.all().order_by("nama")
    dataset = []

    if tipe:
        members = members.filter(tipe=tipe)
    if ranting:
        members = members.filter(ranting=ranting)

    dataset = []
    for m in members:
        row = {
            "kode_member": m.kode_member,
            "nama": m.nama,
            "influencer": m.influencer.nama if m.influencer else None,
            "tipe": m.tipe,
            "ranting": m.ranting,
            "kategori": {},
            "grand": {"qty": 0, "belanja": 0, "kontribusi": 0}
        }

        for kat in kategori_list:
            qs = DetailPenjualan.objects.filter(
                transaksi__kode_member=m,
                transaksi__tanggal__year=year,
                produk__kategori_produk=kat,
                transaksi__status="SELESAI"
            ).aggregate(
                qty=Sum("jumlah"),
                belanja=Sum(F("harga_satuan") * F("jumlah")),
                kontribusi=ExpressionWrapper(Sum(
                    (F("harga_satuan") - Coalesce(
                        F("harga_beli"), F("produk__harga_beli"))) 
                        * F("jumlah")) + Sum("transaksi__ongkos_kirim"),
                        output_field=FloatField())
            )

            kat_data = {
                "qty": qs["qty"] or 0,
                "belanja": qs["belanja"] or 0,
                "kontribusi": qs["kontribusi"] or 0
            }
            row["kategori"][kat] = kat_data

            # update grand total
            for k in row["grand"]:
                row["grand"][k] += kat_data[k]

        dataset.append(row)

    return dataset, list(kategori_list)

def get_dataset_stok(year=None, month=None, nama_produk=None):##
    months = [
        (1,"Januari"),(2,"Februari"),(3,"Maret"),(4,"April"),(5,"Mei"),(6,"Juni"),
        (7,"Juli"),(8,"Agustus"),(9,"September"),(10,"Oktober"),
        (11,"November"),(12,"Desember")
    ]

    produk_list = Produk.objects.exclude(
        nama_produk__isnull=True).exclude(nama_produk__exact="").order_by("nama_produk")
    if nama_produk:
        produk_list = produk_list.filter(nama_produk=nama_produk).order_by("nama_produk")

    dataset = []
    bulan_range = [month] if month else range(1, 13)

    for p in produk_list:
        row = {
            "nama_produk": p.nama_produk,
            "bulan": {}
        }

        # stok akhir Desember tahun sebelumnya
        prev_year = year - 1
        saldo_awal = 0
        prev_logs = LogStok.objects.filter(
            produk=p,
            tanggal__year=prev_year,
            tanggal__month=12
        )

        masuk_prev, keluar_prev = 0, 0
        for log in prev_logs:
            jenis = str(log.jenis_perubahan).strip().upper()
            if jenis == "MASUK" and log.stok_awal is not None and log.stok_akhir is not None:
                masuk_prev += (log.stok_akhir - log.stok_awal)
            elif jenis == "KELUAR" and log.stok_awal is not None and log.stok_akhir is not None:
                keluar_prev += (log.stok_awal - log.stok_akhir)

        saldo_awal = masuk_prev - keluar_prev
        stok_awal_bulan = saldo_awal

        for b in bulan_range:
            logs = LogStok.objects.filter(
                produk=p,
                tanggal__year=year,
                tanggal__month=b
            )

            masuk, keluar, rusak, kantor, ret = 0, 0, 0, 0, 0
            for log in logs:
                jenis = str(log.jenis_perubahan).strip().upper()
                if jenis == "MASUK" and log.stok_awal is not None and log.stok_akhir is not None:
                    masuk += (log.stok_akhir - log.stok_awal)
                elif jenis == "KELUAR" and log.stok_awal is not None and log.stok_akhir is not None:
                    keluar += (log.stok_awal - log.stok_akhir)
                elif jenis == "RUSAK":
                    rusak += (log.stok_awal - log.stok_akhir)
                elif jenis == "KANTOR":
                    kantor += (log.stok_awal - log.stok_akhir)
                elif jenis == "RETURN":
                    ret += (log.stok_awal - log.stok_akhir)

            stok_akhir_bulan = stok_awal_bulan + masuk - (keluar + rusak + kantor + ret)

            row["bulan"][b] = {
                "awal": stok_awal_bulan,
                "masuk": masuk,
                "keluar": keluar,
                "rusak": rusak,
                "kantor": kantor,
                "return": ret,
                "akhir": stok_akhir_bulan
            }
            stok_awal_bulan = stok_akhir_bulan

        dataset.append(row)

    # filter months kalau bulan dipilih
    if month:
        months = [m for m in months if m[0] == month]

    return dataset, months, list(produk_list.values_list("nama_produk", flat=True))

def get_dataset_pengeluaran(year=None, month=None, account=None, category=None):##
    months = [
        (1, "Januari"), (2,"Februari"), (3,"Maret"), (4,"April"), (5,"Mei"),
        (6,"Juni"), (7,"Juli"), (8,"Agustus"), (9,"September"), (10,"Oktober"),
        (11,"November"), (12,"Desember")
    ]

    accounts = ExpenseAccount.objects.all()
    if account:
        accounts = accounts.filter(name=account)

    dataset = []

    for acc in accounts:
        categories = acc.categories.all()
        if category:
            categories = categories.filter(name=category)

        for cat in categories:
            row = {
                "akun": acc.name,
                "deskripsi": acc.description,
                "kategori": cat.name,
                "bulan": {},
                "grand": {"amount": 0}
            }

            bulan_range = [month] if month else range(1, 13)

            for b in bulan_range:
                qs = ExpenseTransaction.objects.filter(
                    category=cat,
                    date__year=year,
                    date__month=b
                ).aggregate(total=Sum("amount"))

                amount = qs["total"] or 0
                row["bulan"][b] = {"amount": amount}
                row["grand"]["amount"] += amount
            
            dataset.append(row)
    
    if month:
        months = [m for m in months if m[0] == month]

    return dataset, months


def get_dataset_supplier(year=None, month=None, supplier=None):
    months = [
        (1,"Januari"), (2,"Februari"), (3,"Maret"), (4,"April"), (5,"Mei"), 
        (6,"Juni"), (7,"Juli"), (8,"Agustus"), (9,"September"), (10,"Oktober"),
        (11,"November"),(12,"Desember")
    ]

    suppliers = Supplier.objects.all().order_by("nama_supplier")
    if supplier:
        suppliers = suppliers.filter(nama_supplier=supplier)

    dataset = []

    for sup in suppliers:
        row = {
            "nama_supplier": sup.nama_supplier,
            "alamat": sup.alamat,
            "no_hp": sup.no_hp,
            "bulan": {},
            "grand": {"qty": 0, "jumlah": 0}
        }

        bulan_range = [month] if month else range(1, 13)

        for b in bulan_range:
            qs = DetailPembelian.objects.filter(
                pembelian__supplier=sup,
                pembelian__tanggal__year=year,
                pembelian__tanggal__month=b
            ).filter(Q(pembelian__status="SUKSES") | 
                     Q(pembelian__status__isnull=True)
            ).exclude(pembelian__status="VOID"
            ).aggregate(
                qty=Sum("qty"),
                jumlah=Sum("total")
            )

            bulan_data = {
                "qty": qs["qty"] or 0,
                "jumlah": qs["jumlah"] or 0
            }
            row["bulan"][b] = bulan_data

            # update grand total
            row["grand"]["qty"] += bulan_data["qty"]
            row["grand"]["jumlah"] += bulan_data["jumlah"]

        dataset.append(row)
    
    if month:
        months = [m for m in months if m[0] == month]

    return dataset, months

# Bar Chart Racing
def top5_produk_penjualan():
    """
    Deprecated: This function is no longer used.
    """
    qs = DetailPenjualan.objects.values('nama_produk').annotate(
        total=Sum('jumlah')).order_by('-total')[:5]
    df = pd.DataFrame(list(qs))
    return df

def top5_produk_kategori():
    """
    Deprecated: This function is no longer used.
    """
    qs = DetailPenjualan.objects.values('produk__kategori_produk').annotate(
        total=Sum('jumlah')).order_by('-total')[:5]
    df = pd.DataFrame(list(qs))
    return df

def top5_member_tipe():
    """
    Deprecated: This function is no longer used.
    """
    qs = TransaksiPenjualan.objects.values('kode_member__tipe').annotate(
        total=Sum('total_harga')).order_by('-total')[:5]
    df = pd.DataFrame(list(qs))
    return df

def top5_member_ranting():
    """
    Deprecated: This function is no longer used.
    """
    qs = TransaksiPenjualan.objects.values('kode_member__ranting').annotate(
        total=Sum('total_harga')).order_by('-total')[:5]
    df = pd.DataFrame(list(qs))
    return df

def top5_supplier_pembelian():
    """
    Deprecated: This function is no longer used.
    """
    qs = TransaksiPembelian.objects.values('supplier__nama_supplier').annotate(
        total=Sum('total_harga')).order_by('-total')[:5]
    df = pd.DataFrame(list(qs))
    return df