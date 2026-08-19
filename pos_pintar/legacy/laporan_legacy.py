# Standard library
from datetime import datetime, date, timedelta
import calendar

# Third-party
import pandas as pd
import openpyxl  # type: ignore

# Django
from django.db.models import (Sum, Count, F, Case, When,
                              IntegerField, Q)
from django.db.models.functions import (TruncMonth, Coalesce)
from django.contrib.auth.decorators import login_required

from django.shortcuts import render, get_object_or_404
from django.utils import timezone
from django.http import JsonResponse, HttpResponse

# Local application
from pos_pintar.models.transaksi import (DetailPenjualan, TransaksiPembelian, 
    TransaksiPenjualan, Kelurahan)
from pos_pintar.models.master import Member
from pos_pintar.models.log import LogStok
from pos_pintar.models.produk import Produk
from pos_pintar.services import laporan_services
from pos_pintar.helpers.graphic_helper import laporan_graphic_helper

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


