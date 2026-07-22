from django.db import models

class FormatNota(models.Model):
    """
    Defines the visual layout and text templates for receipt printing.

    Stores customization parameters for point-of-sale (POS) invoices, 
    including header/footer text, font metrics, page margins, and paper width.
    """
    header = models.TextField(default="Pos Pintar")
    footer = models.TextField(default="Terimakasih")
    font_size = models.IntegerField(default=12)
    margin_kiri = models.IntegerField(default=5)
    margin_kanan = models.IntegerField(default=5)
    lebar_kertas = models.CharField(max_length=10, default="58mm")
    id = models.BigAutoField(primary_key=True)

class PengaturanPrinter(models.Model):
    """
    Stores hardware connection configurations for POS thermal printers.

    Captures peripheral communication modes (USB or Bluetooth) and hardware identities 
    such as Vendor ID and Product ID to facilitate direct device printing.
    """
    mode = models.CharField(max_length=20, default="USB") # USB /Bluetooth
    vendor_id = models.CharField(max_length=10)
    product_id = models.CharField(max_length=10)
    nama_printer = models.CharField(max_length=100, blank=True, null=True)
    id = models.BigAutoField(primary_key=True)

class PengaturanUmum(models.Model):
    """
    Manages global application preferences and localization settings.

    Controls core user interface behavior, including system language, currency formats, 
    monetary symbol displays, and default web font configurations.
    """
    bahasa = models.CharField(
        max_length=10,
        choices=[('id', 'Indonesia'), ('en', "English")],
        default='id'
    )
    mata_uang = models.CharField(
        max_length=10,
        choices=[('Rp', 'Rupiah'), ('USD', 'Dollar')],
        default='Rp'
    )
    simbol_mata_uang = models.CharField(max_length=5, default='Rp')
    font_web = models.CharField(
        max_length=50,
        choices=[('Arial', 'Arial'), ('Poppins', 'Poppins'), ('Roboto', 'Roboto')],
        default='Arial'
    )
    id = models.BigAutoField(primary_key=True)

    def __str__(self):
        return f"Pengaturan Umum ({self.bahasa}, {self.mata_uang}, {self.font_web})"