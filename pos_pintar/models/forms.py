from django import forms
from pos_pintar.models import Produk
from pos_pintar.models.transaksi import TransaksiLuarPenjualan

class ProdukGiziForm(forms.ModelForm):
    class Meta:
        model = Produk
        fields = ["karbohidrat", "gula", "lemak", "garam"]

class ProdukSampahForm(forms.ModelForm):
    JENIS_CHOICES = [
        ("plastik", "Plastik"),
        ("botol", "Botol"),
        ("kertas", "Kertas"),
        ("organik", "Organik"),
        ("lainnya", "Lainnya"),
    ]

    SATUAN_CHOICES = [
        ("pcs", "pcs"),
        ("g", "gram"),
        ("kg", "kilogram"),
    ]

    jenis_sampah = forms.ChoiceField(choices=JENIS_CHOICES, required=True)
    volume_sampah = forms.FloatField(required=True, label="Volume Sampah")
    satuan = forms.ChoiceField(choices=SATUAN_CHOICES, required=True)

    class Meta:
        model = Produk
        fields = ["jenis_sampah", "volume_sampah"]

class TransaksiLuarPenjualanForm(forms.ModelForm):
    tanggal = forms.DateField(
        widget=forms.DateInput(attrs={"type": "date"}),
        required=True,
        label="Tanggal Transaksi"
    )

    class Meta:
        model = TransaksiLuarPenjualan
        fields = ["member", "tipe_transaksi", "nominal", "tanggal", "metode_bayar", "catatan", "laba"]
