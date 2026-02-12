from django.db.models.signals import pre_save
from django.dispatch import receiver
from datetime import date
from .models import Produk, LogHargaBeliHargaJual
from django.db.models.signals import post_save
from pos_pintar.models.transaksi import TransaksiPenjualan, TrackingPesanan

@receiver(post_save, sender=TransaksiPenjualan)
def create_tracking(sender, instance, created, **kwargs):
    if created:
        TrackingPesanan.objects.create(transaksi=instance, status="dibuat")


@receiver(pre_save, sender=Produk)
def log_harga_change(sender, instance, **kwargs):
    if not instance.pk:
        return

    try:
        old = Produk.objects.get(pk=instance.pk)
    except Produk.DoesNotExist:
        return

    if old.harga_beli != instance.harga_beli or old.harga_jual != instance.harga_jual:
        LogHargaBeliHargaJual.objects.create(
            produk=instance,
            harga_beli=instance.harga_beli,
            harga_jual=instance.harga_jual,
            tanggal=date.today()
        )
