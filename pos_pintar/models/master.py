from django.db import models

class Supplier(models.Model):
    id_supplier = models.AutoField(primary_key=True)
    nama_supplier = models.TextField(blank=True, null=True)
    alamat = models.TextField(blank=True, null=True)
    no_hp = models.TextField(blank=True, null=True)
    kode_supplier = models.TextField(blank=True, null=True)

    class Meta:
        managed = True
        db_table = 'supplier'

class Member(models.Model):
    id_member = models.AutoField(primary_key=True)
    nama = models.TextField()
    alamat = models.TextField(blank=True, null=True)
    no_hp = models.TextField(blank=True, null=True)
    koordinat = models.TextField(blank=True, null=True)
    ranting = models.TextField(blank=True, null=True)
    tipe = models.TextField(blank=True, null=True)
    kode_member = models.CharField(max_length=50, unique=True, blank=True, null=True)

    influencer = models.ForeignKey(
        'self',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='referrals'
    )

    kelurahan = models.ForeignKey('Kelurahan', on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        managed = True
        db_table = 'member'

class Kelurahan(models.Model):
    nama = models.CharField(max_length=200, unique=True)
    latitude = models.FloatField()
    longitude = models.FloatField()

    @property
    def latitude_fixed(self):
        return self.latitude / 1e6 if abs(self.latitude) > 180 else self.latitude

    @property
    def longitude_fixed(self):
        return self.longitude / 1e6 if abs(self.longitude) > 180 else self.longitude


class Pengeluaran(models.Model):
    id_pengeluaran = models.AutoField(primary_key=True)
    tanggal = models.DateField(blank=True, null=True)
    nama_pengeluaran = models.TextField(blank=True, null=True)
    nominal = models.FloatField(blank=True, null=True)
    keterangan = models.TextField(blank=True, null=True)
    kategori = models.TextField(blank=True, null=True)

    class Meta:
        managed = True
        db_table = 'pengeluaran'

class ExpenseAccount(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True, null=True)

class ExpenseCategory(models.Model):
    account = models.ForeignKey(ExpenseAccount, on_delete=models.CASCADE, related_name="categories")
    name = models.CharField(max_length=100)

class ExpenseTransaction(models.Model):
    category = models.ForeignKey(ExpenseCategory, on_delete=models.CASCADE, related_name="transactions")
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    date = models.DateField()
    note = models.TextField(blank=True, null=True)

class TrainingLog(models.Model):
    id_log = models.AutoField(primary_key=True)
    model_name = models.CharField(max_length=100)   # contoh: 'member', 'penjualan'
    tanggal_training = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=50, default="sukses")  # sukses/gagal
    notes = models.TextField(blank=True, null=True)

    class Meta:
        db_table = "training_log"
