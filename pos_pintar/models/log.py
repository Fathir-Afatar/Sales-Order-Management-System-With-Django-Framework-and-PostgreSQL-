from django.db import models
from .produk import Produk

class LogHargaBeliHargaJual(models.Model):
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
    id_log = models.AutoField(primary_key=True)
    produk = models.ForeignKey('Produk', on_delete=models.SET_NULL, blank=True, null=True)
    tanggal = models.DateField(blank=True, null=True)
    stok_awal = models.IntegerField(blank=True, null=True)
    stok_akhir = models.IntegerField(blank=True, null=True)
    jenis_perubahan = models.TextField(blank=True, null=True)

    class Meta:
        managed = True
        db_table = 'log_stok'

        