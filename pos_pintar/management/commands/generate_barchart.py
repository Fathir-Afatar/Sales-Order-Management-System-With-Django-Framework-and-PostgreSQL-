from django.core.management.base import BaseCommand
from pos_pintar.services import charts_services

class Command(BaseCommand):
    help = "Generate Bar Chart Racing GIFs"

    def handle(self, *args, **kwargs):
        self.stdout.write("Generating Bar Chart Racing GIFs...")

        charts_services.generate_produk_penjualan()
        self.stdout.write(self.style.SUCCESS("Produk Penjualan GIF generated."))

        charts_services.generate_produk_kategori()
        self.stdout.write(self.style.SUCCESS("Produk Kategori GIF generated."))

        charts_services.generate_member_tipe()
        self.stdout.write(self.style.SUCCESS("Member Tipe GIF generated."))

        charts_services.generate_member_ranting()
        self.stdout.write(self.style.SUCCESS("Member Ranting GIF generated."))

        charts_services.generate_supplier_pembelian()
        self.stdout.write(self.style.SUCCESS("Supplier Pembelian GIF generated."))

        self.stdout.write(self.style.SUCCESS("All GIFs generated successfully!"))
