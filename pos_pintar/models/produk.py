from django.db import models

class Kategori(models.Model):
    id_kategori = models.AutoField(primary_key=True)
    nama_kategori = models.TextField(blank=True, null=True)

    class Meta:
        managed = True
        db_table = 'kategori'

class Produk(models.Model):
    id_produk = models.AutoField(primary_key=True)
    nama_produk = models.TextField(blank=True, null=True)
    kode_produk = models.TextField(blank=True, null=True)
    merk = models.TextField(blank=True, null=True)
    harga_beli = models.FloatField(blank=True, null=True)
    harga_jual = models.FloatField(blank=True, null=True)
    stok = models.IntegerField(blank=True, null=True)
    berat = models.FloatField(blank=True, null=True)
    kategori_produk = models.CharField(max_length=100, blank=True, null=True)
    is_aktif = models.BooleanField(default=True)

    class Meta:
        managed = True
        db_table = 'produk'

    @property
    def selisih(self):
        if self.harga_beli is not None and self.harga_jual is not None:
            return self.harga_jual - self.harga_beli
        return 0
    
    @property
    def margin(self):
        if self.harga_jual and self.harga_jual > 0:
            return (self.selisih / self.harga_jual) * 100
        return 0
