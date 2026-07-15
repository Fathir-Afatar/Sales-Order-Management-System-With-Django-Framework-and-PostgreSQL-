from django.db import models
from pos_pintar.models.master import Supplier, Member
from django.utils import timezone
from django import forms

class TransaksiPembelian(models.Model):
    id_pembelian = models.AutoField(primary_key=True)
    tanggal = models.DateField(blank=True, null=True)
    supplier = models.ForeignKey(Supplier, on_delete=models.SET_NULL, blank=True, null=True)
    nama_supplier = models.CharField(max_length=200, blank=True, null=True)
    subtotal = models.FloatField(blank=True, null=True)
    diskon_persen = models.FloatField(blank=True, null=True)
    nominal_diskon = models.FloatField(blank=True, null=True)
    total_harga = models.FloatField(blank=True, null=True)
    status = models.TextField(blank=True, null=True)


    class Meta:
        managed = True
        db_table = 'transaksi_pembelian'


class TransaksiPenjualan(models.Model):
    id_transaksi = models.AutoField(primary_key=True)
    tanggal = models.DateTimeField(blank=True, null=False) # tanggal transaksi dibuat
    kode_member = models.ForeignKey(Member, on_delete=models.SET_NULL, db_column='kode_member', blank=True, null=True)
    nama_member = models.TextField(blank=True, null=True)
    total_harga = models.FloatField()
    ongkos_kirim = models.FloatField(blank=True, null=True)
    voucher = models.FloatField(blank=True, null=True)
    metode_bayar = models.TextField(blank=True, null=True)
    catatan = models.TextField(blank=True, null=True)
    status = models.TextField(blank=True, null=True)
    tanggal_aksi = models.DateTimeField(blank=True, null=True) # kapan transaksi selesai (nota kembali)

    class Meta:
        managed = True
        db_table = 'transaksi_penjualan'

class DetailPembelian(models.Model):
    id_detail = models.AutoField(primary_key=True)
    pembelian = models.ForeignKey('TransaksiPembelian', models.DO_NOTHING, blank=True, null=True)
    kode_produk = models.TextField(blank=True, null=True)
    nama_produk = models.CharField(max_length=200, blank=True, null=True)
    qty = models.IntegerField(blank=True, null=True)
    harga_beli = models.FloatField(blank=True, null=True)
    total = models.FloatField(blank=True, null=True)

    class Meta:
        managed = True
        db_table = 'detail_pembelian'


class DetailPenjualan(models.Model):
    id_detail = models.AutoField(primary_key=True)
    transaksi = models.ForeignKey('TransaksiPenjualan', models.DO_NOTHING)
    produk = models.ForeignKey('Produk', on_delete=models.SET_NULL, null=True, blank=True)
    paket = models.ForeignKey('Paket', on_delete=models.SET_NULL, null=True, blank=True)
    nama_produk = models.TextField()
    jumlah = models.IntegerField()
    harga_satuan = models.FloatField() 
    harga_beli = models.FloatField(blank=True, null=True)
    diskon = models.FloatField(blank=True, null=True)
    subtotal = models.FloatField()
    satuan = models.TextField(blank=True, null=True)
    catatan = models.TextField(blank=True, null=True)

    class Meta:
        managed = True
        db_table = 'detail_penjualan'

class TransaksiLuarPenjualan(models.Model):
    TIPE_CHOICES = [
        ("serviceac", "Service AC"),
        ("angsuran", "Angsuran"),
    ]
    METODE_CHOICES = [
        ("cash", "CASH"),
        ("transfer", "TRANSFER"),
    ]

    id_transaksi = models.AutoField(primary_key=True)
    member = models.ForeignKey(Member, on_delete=models.SET_NULL, null=True, blank=True)
    tanggal = models.DateField()
    tipe_transaksi = models.CharField(max_length=20, choices=TIPE_CHOICES, default="lainnya")
    nominal = models.DecimalField(max_digits=12, decimal_places=2)
    catatan = models.TextField(blank=True, null=True)
    status = models.CharField(max_length=20, default="DRAFT")
    metode_bayar = models.CharField(max_length=20, choices=METODE_CHOICES, default="cash")
    laba = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)

    def __str__(self):
        return f"TransaksiLuarPenjualan #{self.id_transaksi} - {self.member} - {self.nominal}"
    
class TrackingPesanan(models.Model):
    STATUS_CHOICES = (
        ("dibuat", "Dibuat"),
        ("dikirim", "Dikirim"),
        ("selesai", "Selesai"),
    )

    transaksi = models.OneToOneField('TransaksiPenjualan', on_delete=models.CASCADE)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="dibuat")
    updated_by = models.ForeignKey('auth.User', on_delete=models.SET_NULL, null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.transaksi.id_transaksi} - {self.status}"