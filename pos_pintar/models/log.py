from django.db import models
from .produk import Produk
from .transaksi import TransaksiPenjualan, TransaksiPembelian

class LogHargaBeliHargaJual(models.Model):
    """
    Database model representing the historical changes about product prices.

    This table tracks every price movement, including purchasing price and also selling price, storing snapshot of price
    after the changes while linking to product on Produk Class.
    """
    produk = models.ForeignKey(Produk, on_delete=models.CASCADE, related_name="log_harga", null=True, blank=True)
    harga_beli = models.IntegerField(blank=True, null=True)
    harga_jual = models.IntegerField(blank=True, null=True)
    tanggal = models.DateField(blank=True, null=True)
    id = models.BigAutoField(primary_key=True)

    class Meta:
        managed = True
        db_table = 'log_harga_beli_harga_jual'

    def __str__(self):
        return f"{self.produk.nama_produk} ({self.tanggal})"
    
    @property
    def selisih(self):
        if self.harga_beli is not None and self.harga_jual is not None:
            return self.harga_jual - self.harga_beli
        return None

    @property
    def margin_persen(self):
        if self.harga_jual and self.harga_jual > 0:
            return "{:.1f}".format((self.selisih / self.harga_jual) * 100)
        return 0


class LogStok(models.Model):
    """
    Database model representing the historical audit trail of product stock changes.

    This table tracks every inventory transaction type defined in JENIS_CHOICES,
    storing snapshots of stock levels before and after adjustments, while linking
    them to specific sales or purchase orders if applicable.

    Attributes:
        JENIS_CHOICES (list): Available stock change categories:
            - 'AWAL': Initial Stock
            - 'MASUK': Inbound Stock
            - 'RUSAK': Damaged Goods
            - 'KANTOR': Internal Office Usage
            - 'RETURN': Return to Supplier
    """
    JENIS_CHOICES = [
        ("AWAL", "Stok Awal"),
        ("MASUK", "Stok Masuk"),
        ("RUSAK", "Barang Rusak"),
        ("KANTOR", "Dipakai Kantor"),
        ("RETURN", "Return ke Supplier"),
    ]
    id_log = models.AutoField(primary_key=True)
    produk = models.ForeignKey('Produk', on_delete=models.SET_NULL, blank=True, null=True)
    tanggal = models.DateField(blank=True, null=True)
    stok_awal = models.IntegerField(blank=True, null=True)
    stok_akhir = models.IntegerField(blank=True, null=True)
    jenis_perubahan = models.CharField(max_length=20, choices=JENIS_CHOICES, default="AWAL")
    jumlah = models.IntegerField(default=0)
    keterangan = models.TextField(blank=True, null=True)
    status = models.TextField(max_length=20, default="Confirmed")
    transaksi = models.ForeignKey(TransaksiPenjualan, on_delete=models.SET_NULL, blank=True, null=True)
    pembelian = models.ForeignKey(TransaksiPembelian, on_delete=models.SET_NULL, blank=True, null=True)

    class Meta:
        managed = True
        db_table = 'log_stok'

        