from django import forms
from pos_pintar.models import Produk
from pos_pintar.models.transaksi import TransaksiLuarPenjualan

class ProdukGiziForm(forms.ModelForm):
    """
    Database model representing Nutrition inside the product, especially food if another product, it can be Ignore.
    """
    class Meta:
        model = Produk
        fields = ["karbohidrat", "gula", "lemak", "garam"]

class ProdukSampahForm(forms.ModelForm):
    """
    Database model representing the form of Waste from Product.

    This table stores every waste type defined in JENIS_CHOICES, and also have
    a unit measurement defined in SATUAN_CHOICES.

    Attributes:
        JENIS_CHOICES (list): Different of waste types:
            - 'plastik': Plastic
            - 'botol': Bottle
            - 'kertas': Paper
            - 'organik': Organic
            - 'lainnya': Another unspecified from above

        SATUAN_CHOICES (list): Different of unit measurement:
            - 'pcs': Pieces
            - 'g': gram
            - 'kg': Kilogram
    """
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
    """
    Database model representing the form of other Transaction between Sales and Procurement.

    This table stores every Transaction, but it outside the Sales and also Procurement.
    """
    tanggal = forms.DateField(
        widget=forms.DateInput(attrs={"type": "date"}),
        required=True,
        label="Tanggal Transaksi"
    )

    class Meta:
        model = TransaksiLuarPenjualan
        fields = ["member", "tipe_transaksi", "nominal", "tanggal", "metode_bayar", "catatan", "laba"]
