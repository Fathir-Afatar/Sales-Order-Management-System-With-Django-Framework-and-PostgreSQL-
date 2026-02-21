from django.core.management.base import BaseCommand
from pos_pintar.services.ml.stok.train_stok import train_stok
from pos_pintar.services.ml.penjualan.train_penjualan import train_penjualan
from pos_pintar.services.ml.pembelian.train_pembelian import train_pembelian, prediksi_restock
from pos_pintar.services.ml.member.train_member import train_member, train_member_spending
from pos_pintar.models import Produk
from pos_pintar.models.master import TrainingLog

class Command(BaseCommand):
    help = 'Train ML models for POS Pintar(stok, penjualan, pembelian, member)'

    def handle(self, *args, **kwargs):
        self.stdout.write(self.style.SUCCESS("=== Mulai training ML POS Pintar ==="))

        # 1. Train stok per produk
        self.stdout.write("Training stok per produk...")
        for produk in Produk.objects.all():
            train_stok(produk.id_produk)
        # Simpan log setelah training stok

        TrainingLog.objects.create(
            model_name="stok",
            status="sukses",
            notes=f"Training stok untuk {Produk.objects.count()} produk"
        )
        self.stdout.write(self.style.SUCCESS("Training stok selesai"))

        # 2. Train penjualan (total & laba)
        self.stdout.write("Training Penjualan...")
        train_penjualan()
        # Simpan log setelah training penjualan

        TrainingLog.objects.create(
            model_name="penjualan",
            status="sukses",
            notes=f"Training penjualan selesai"
        )
        self.stdout.write(self.style.SUCCESS("Training penjualan selesai."))

        # 3. Train Pembelian (total pembelian)
        self.stdout.write("Training pembelian")
        train_pembelian()
        # Simpan log setelah training pembelian

        TrainingLog.objects.create(
            model_name="pembelian",
            status="sukses",
            notes=f"Training pembelian selesai"
        )
        self.stdout.write(self.style.SUCCESS("Training pembelian selesai"))

        # 4. Train Restock Supplier
        self.stdout.write("Training restock supplier")
        prediksi_restock()
        # Simpan log setelah training Restok Supplier

        TrainingLog.objects.create(
            model_name="restok supplier",
            status="sukses",
            notes=f"Training restok supplier selesai"
        )
        self.stdout.write(self.style.SUCCESS("Training restock supplier selesai"))

        # 5. Train member (iapa belanja minggu depan)
        self.stdout.write("Training prediksi member belanja minggu depan...")
        train_member()
        # Simpan log setelah training member

        TrainingLog.objects.create(
            model_name="member",
            status="sukses",
            notes=f"Training member selesai"
        )
        self.stdout.write(self.style.SUCCESS("Training member minggu depan selesai..."))

        # 6. Train member spending (nilai belanja bulan depan)
        self.stdout.write("Training prediksi nilai belanja member bulan depan...")
        train_member_spending()
        # Simpan log setelah training member spending

        TrainingLog.objects.create(
            model_name="member spending",
            status="sukses",
            notes=f"Training member spending selesai"
        )
        self.stdout.write(self.style.SUCCESS("Training member bulan depan selesai."))

        self.stdout.write(self.style.SUCCESS("=== Semua model ML berhasil dilatih ==="))
        