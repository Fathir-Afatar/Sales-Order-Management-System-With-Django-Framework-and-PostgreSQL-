from pos_pintar.models.transaksi import DetailPenjualan, TransaksiPembelian, TransaksiPenjualan
from pos_pintar.models.master import Pengeluaran, Supplier, Member
from pos_pintar.models.produk import Produk
from django.db import models
import pandas as pd
from collections import defaultdict
#from datetime import date

def get_detail_transaksi(id_transaksi, tipe):
    if tipe == "penjualan":
        return list(DetailPenjualan.objects.filter(transaksi_id=id_transaksi).values(
            "nama_produk", "jumlah", "harga_satuan", "subtotal"
        ))

    elif tipe == "pembelian":
        return list(DetailPenjualan.objects.filter(pembelian_id=id_transaksi).values(
            "kode_produk", "qty", "harga_beli", "total"
        ))

    elif tipe == "pengeluaran":
        pengeluaran = Pengeluaran.objects.filter(id_pengeluaran=id_transaksi).values(
            "kategori", "keterangan", "tanggal", "nominal"
        ).first()
        return pengeluaran or {}
    return []

    
def get_ringkasan_laporan(tanggal_awal, tanggal_akhir):
    penjualan = TransaksiPenjualan.objects.filter(
        tanggal__range=[tanggal_awal, tanggal_akhir]
    ).aggregate(total=models.Sum("total_harga"))["total"] or 0

    pembelian = TransaksiPembelian.objects.filter(
        tanggal__range=[tanggal_awal, tanggal_akhir]
    ).aggregate(total=models.Sum("total_harga"))["total"] or 0

    pengeluaran = Pengeluaran.objects.filter(
        tanggal__range=[tanggal_awal, tanggal_akhir]
    ).aggregate(total=models.Sum("nominal"))["total"] or 0

    return {
        "penjualan": penjualan,
        "pembelian": pembelian,
        "pengeluaran": pengeluaran
    }

def get_histori_transaksi(tipe, tanggal_awal, tanggal_akhir):
    if tipe == "penjualan":
        hasil = []
        transaksi_qs = TransaksiPenjualan.objects.filter(
            tanggal__range=[tanggal_awal, tanggal_akhir]
        ).order_by("-tanggal")

        for trx in transaksi_qs:
            detail_qs = DetailPenjualan.objects.filter(transaksi_id=trx.id_transaksi)
            detail_list = []

            for item in detail_qs:
                detail_list.append({
                    "produk_id": item.produk_id,
                    "nama_produk": item.nama_produk,
                    "jumlah": item.jumlah,
                    "subtotal": item.subtotal,
                })
            hasil.append({
                "id_transaksi": trx.id_transaksi,
                "tanggal": trx.tanggal,
                "total_harga": trx.total_harga,
                "detail": detail_list,
            })
            print("Transaksi:", trx.id_transaksi)
            print("Detail:", detail_list)
        return hasil
    
    elif tipe == "pembelian":
        return list(TransaksiPembelian.objects.filter(
            tanggal__range=[tanggal_awal, tanggal_akhir]
        ).order_by("-tanggal").values("id_pembelian", "tanggal", "total_harga", "supplier_id"))

    elif tipe == "pengeluaran":
        return list(Pengeluaran.objects.filter(
            tanggal__range=[tanggal_awal, tanggal_akhir]
        ).order_by("-tanggal").values("id_pengeluaran", "tanggal", "kategori", "nominal", "keterangan"))
    return []

def get_nama_supplier(supplier_id):
    supplier = Supplier.objects.filter(id_supplier=supplier_id).first()
    return supplier.nama_supplier if supplier else f"ID {supplier_id}"

def get_ringkasan_member(tanggal_awal, tanggal_akhir):
    laba_map = get_laba_member(tanggal_awal, tanggal_akhir)

    hasil = []
    members = Member.objects.annotate(
        frekuensi=models.Count("transaksipenjualan", filter=models.Q(transaksipenjualan__tanggal__date__range=[tanggal_awal, tanggal_akhir])),
        total_belanja = models.Sum("transaksipenjualan__total_harga", filter=models.Q(transaksipenjualan__tanggal__date__range=[tanggal_awal, tanggal_akhir]))
    ).order_by("-total_belanja")
    for m in members:
        hasil.append({
            "nama": m.nama,
            "frekuensi": m.frekuensi or 0,
            "total_belanja": m.total_belanja or 0,
            "kontribusi": laba_map.get(m.id_member, 0)
        })
    return hasil

def get_laba_member(tanggal_awal, tanggal_akhir):
    detail = DetailPenjualan.objects.select_related("produk", "transaksi").filter(
        transaksi__tanggal__date__range=[tanggal_awal, tanggal_akhir]
    )
    laba_map = {}
    for d in detail:
        member_id = d.transaksi.kode_member_id
        margin = d.subtotal - (d.produk.harga_beli * d.jumlah)
        laba_map[member_id] = laba_map.get(member_id, 0) + margin
    
    return laba_map

def get_ringkasan_harian_penjualan(tanggal_awal, tanggal_akhir):
    transaksi = get_histori_transaksi("penjualan", tanggal_awal, tanggal_akhir)
    ringkasan = defaultdict(lambda: {"tanggal": None, "total_harian": 0, "jumlah_transaksi": 0, "laba_harian": 0})
    
    for trx in transaksi:
        tanggal = trx["tanggal"].date() # hilangkan jam
        ringkasan[tanggal]["tanggal"] = tanggal
        ringkasan[tanggal]["total_harian"] += trx["total_harga"]
        ringkasan[tanggal]["jumlah_transaksi"] += 1
        # hitung laba dari detail
        for item in trx.get("detail", []):
            produk_id = item.get("produk_id")
            jumlah = item["jumlah"]
            subtotal = item["subtotal"]
            try:
                produk_obj = Produk.objects.get(id_produk=produk_id)
                harga_beli = produk_obj.harga_beli or 0
            except Produk.DoesNotExist:
                harga_beli = 0
            laba = subtotal - (jumlah * harga_beli)
            ringkasan[tanggal]["laba_harian"] += laba
    # Urutkan berdasarkan tanggal
    return sorted(ringkasan.values(),key=lambda x: x["tanggal"])
