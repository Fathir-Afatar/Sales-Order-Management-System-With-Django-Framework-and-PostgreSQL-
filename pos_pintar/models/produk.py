from django.db import models

class Kategori(models.Model):
    """
    Represents master categories for product classification.

    Used to group products into distinct types or departments for
    easier catalog management, filtering, and sales reporting.
    """
    id_kategori = models.AutoField(primary_key=True)
    nama_kategori = models.TextField(blank=True, null=True)

    class Meta:
        managed = True
        db_table = 'kategori'

class Produk(models.Model):
    """
    Represents an inventory item available in the system.

    This comprehensive model tracks core retail metrics (pricing, cost, and stock),
    product spesificatins (brand, weight, identity codes), nutritional profiles
    (carbohydrates, sugar, fats, salt), and enviromental waste contributions.
    """
    id_produk = models.AutoField(primary_key=True)
    nama_produk = models.TextField(blank=True, null=True)
    kode_produk = models.CharField(max_length=50, unique=True)
    merk = models.TextField(blank=True, null=True)
    harga_beli = models.FloatField(blank=True, null=True)
    harga_jual = models.FloatField(blank=True, null=True)
    stok = models.IntegerField(blank=True, null=True)
    berat = models.FloatField(blank=True, null=True)
    kategori_produk = models.CharField(max_length=100, blank=True, null=True)
    is_aktif = models.BooleanField(default=True)

    # field gizi (per produk, tidak terkait member)
    karbohidrat = models.FloatField(blank=True, null=True)
    gula = models.FloatField(blank=True, null=True)
    lemak = models.FloatField(blank=True, null=True)
    garam = models.FloatField(blank=True, null=True)

    # field sampah (produk + kontribusi member)
    jenis_sampah = models.CharField(max_length=50, blank=True, null=True, help_text="Jenis sampah: plastik, botol, kertas, organik")
    volume_sampah = models.FloatField(blank=True, null=True, help_text="Volume/pcs sampah per unit produk")

    class Meta:
        managed = True
        db_table = 'produk'

    @property
    def selisih(self):
        """
        Calculates the absolute nominal profit per product unit.
        """
        if self.harga_beli is not None and self.harga_jual is not None:
            return self.harga_jual - self.harga_beli
        return 0
    
    @property
    def margin(self):
        """
        Calculates the profit margin percentage based on the selling price
        """
        if self.harga_jual and self.harga_jual > 0:
            return (self.selisih / self.harga_jual) * 100
        return 0
    
    @property
    def info_gizi(self):
        """
        Returns a formatted summary strung of product's nutritional values.
        """
        return f"Karbohidrat: {self.karbohidrat or 0} g, Gula: {self.gula or 0} g, Lemak: {self.lemak or 0} g, Garam: {self.garam or 0} g"

    @property
    def info_sampah(self):
        """
        Returns a formatted summary string of the product's waste type and volume.
        """
        return f"{self.jenis_sampah or '-'}: {self.volume_sampah or 0}"

class Paket(models.Model):
    """
    Represents a bundled package containing multiple product items.

    This model manages dynamic pricing strategy for product bundles. It determines
    the final package price based on customizable modes: a fixed manual cost,
    the sum of individual selling prices, or cost prices combined with a percentage markup.
    """
    id_paket = models.AutoField(primary_key=True)
    nama_paket = models.CharField(max_length=100)
    kode_paket = models.CharField(max_length=50, unique=True)
    harga_manual = models.FloatField(blank=True, null=True)
    MODE_CHOICES = (
        ("jual", "Hitung dari harga jual produk"),
        ("beli", "Hitung dari harga beli produk"),
        ("manual", "Harga manual"),
        )
    mode_harga = models.CharField(max_length=10, choices=MODE_CHOICES, default="manual")
    #markup dalam persen, misal 20% atau pilihan sendiri
    markup_persen = models.FloatField(default=0)

    @property
    def total_harga_jual(self):
        """
        Calculates the aggregate selling price of all products in the bundle.
        """
        return sum(item.qty * item.produk.harga_jual for item in self.items.all())
    
    @property
    def total_harga_beli(self):
        """
        Calculates the aggregate cost price (purchase price) of all products in the bundle.
        """
        return sum(item.qty * item.produk.harga_beli for item in self.items.all())
    
    @property
    def harga_paket(self):
        """
        Evaluates the final bundle price dynamically based on the selected configuration mode.
        """
        if self.mode_harga == "manual" and self.harga_manual:
            return self.harga_manual
        elif self.mode_harga == "jual":
            return self.total_harga_jual
        elif self.mode_harga == "beli":
            return self.total_harga_beli  * (1 + (self.markup_persen / 100))
        return self.total_harga_jual
    
    @property
    def margin_paket(self):
        """
        Calculates the absolute net profit margin earned from the package bundle.
        """
        return self.harga_paket - self.total_harga_beli
    
    def margin_persen(self):
        """
        Calculates the profit margin percentage relative to the total cost price.
        """
        if self.total_harga_beli > 0:
            return (self.margin_paket / self.total_harga_beli ) * 100
        return 0

class PaketItem(models.Model):
    """
    Acts as a bridge table linking a specific product to a package bundle.

    Specifies the quantity (qty) of each individual item included within the
    parent package constellation
    """
    paket = models.ForeignKey(Paket, on_delete=models.CASCADE, related_name="items")
    produk = models.ForeignKey(Produk, on_delete=models.CASCADE)
    qty = models.IntegerField(default=1)
