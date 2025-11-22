from django.db import models

class FormatNota(models.Model):
    header = models.TextField(default="Pos Pintar")
    footer = models.TextField(default="Terimakasih")
    font_size = models.IntegerField(default=12)
    margin_kiri = models.IntegerField(default=5)
    margin_kanan = models.IntegerField(default=5)
    lebar_kertas = models.CharField(max_length=10, default="58mm")
    id = models.BigAutoField(primary_key=True)

class PengaturanPrinter(models.Model):
    mode = models.CharField(max_length=20, default="USB") # USB /Bluetooth
    vendor_id = models.CharField(max_length=10)
    product_id = models.CharField(max_length=10)
    nama_printer = models.CharField(max_length=100, blank=True, null=True)
    id = models.BigAutoField(primary_key=True)