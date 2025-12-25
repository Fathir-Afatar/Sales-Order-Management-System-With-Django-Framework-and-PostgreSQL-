from django import forms
from pos_pintar.models import Produk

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
