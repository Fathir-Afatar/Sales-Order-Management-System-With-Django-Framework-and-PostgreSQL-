from django.db import models

class LogHargaBeliHargaJual(models.Model):
    kode_produk = models.TextField(blank=True, null=True)
    harga_beli = models.IntegerField(blank=True, null=True)
    harga_jual = models.IntegerField(blank=True, null=True)
    tanggal = models.DateField(blank=True, null=True)
    id = models.BigAutoField(primary_key=True)

    class Meta:
        managed = True
        db_table = 'log_harga_beli_harga_jual'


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

        