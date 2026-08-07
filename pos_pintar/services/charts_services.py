# Standard library
import os

# Third-party
import bar_chart_race as bcr

# Django
from django.conf import settings

# Local application
from pos_pintar.services import laporan_services


"""
charts_services.py
-------------------
Service layer for the rendering the barc chart racing

Note:
- This is delayed project, because, to render barchart, 
    it is required a GPU server.
- Don't try this at VPS,  because can crash on VPS.
"""

def generate_produk_penjualan():
    df = laporan_services.top5_produk_penjualan()
    bcr.bar_chart_race(
        df=df.set_index('nama_produk'),
        filename=os.path.join(settings.MEDIA_ROOT, 'produk_penjualan.gif'),
        orientation='h',
        sort='desc',
        n_bars=5,
        steps_per_period=1000,
        period_length=5000
    )

def generate_produk_kategori():
    df = laporan_services.top5_produk_kategori()
    bcr.bar_chart_race(
        df=df.set_index('produk__kategori_produk'),
        filename=os.path.join(settings.MEDIA_ROOT, 'produk_kategori.gif'),
        orientation='h',
        sort='desc',
        n_bars=5,
        steps_per_period=1000,
        period_length=5000
    )

def generate_member_tipe():
    df = laporan_services.top5_member_tipe()
    bcr.bar_chart_race(
        df=df.set_index('kode_member__tipe'),
        filename=os.path.join(settings.MEDIA_ROOT, 'member_tipe.gif'),
        orientation='h',
        sort='desc',
        n_bars=5,
        steps_per_period=1000,
        period_length=5000
    )

def generate_member_ranting():
    df = laporan_services.top5_member_ranting()
    bcr.bar_chart_race(
        df=df.set_index('kode_member__ranting'),
        filename=os.path.join(settings.MEDIA_ROOT, 'member_ranting.gif'),
        orientation='h',
        sort='desc',
        n_bars=5,
        steps_per_period=1000,
        period_length=5000
    )

def generate_supplier_pembelian():
    df = laporan_services.top5_supplier_pembelian()
    bcr.bar_chart_race(
        df=df.set_index('supplier__nama_supplier'),
        filename=os.path.join(settings.MEDIA_ROOT, 'supplier_pembelian.gif'),
        orientation='h',
        sort='desc',
        n_bars=5,
        steps_per_period=1000,
        period_length=5000
    )