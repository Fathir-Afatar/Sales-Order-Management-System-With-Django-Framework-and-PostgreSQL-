from django.db import models

class Supplier(models.Model):
    """
    Represents a third-party vendor or supplier in the system

    This model store core profile details for each supplier, which
    are used for inventory procurement and supply chain tracking.
    """
    id_supplier = models.AutoField(primary_key=True)
    nama_supplier = models.TextField(blank=True, null=True)
    alamat = models.TextField(blank=True, null=True)
    no_hp = models.TextField(blank=True, null=True)
    kode_supplier = models.TextField(blank=True, null=True)

    class Meta:
        managed = True
        db_table = 'supplier'

class Member(models.Model):
    """
    Represents a registered customer or comunity member.

    Tracks personal profile data, geographic location, and membership type.
    Includes a self-referencing relationship to support referral or influencer-based marketing hierarchies.
    """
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
    """
    Represents a geo location, especially the sub-district that linked to Member addres. Highly suggested,
    do not store the pin point location, it is for 3D mapping. But it got suspended for now

    This model store about latitude and longitude of Member's Addres.
    """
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
    """
    Records general operational expenditures and costs.

    Stores independent expense entries, including the date, amount, 
    purpose, and general categorization for basic financial tracking.
    """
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
    """
    Represents a high-level financial account for budgeting and accounting.

    Acts as a primary ledger category to organize sub-categories and 
    group various business expenses under formal accounting structures.
    """
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True, null=True)

class ExpenseCategory(models.Model):
    """
    Defines specific expense classifications under a main financial account.

    Helps further break down budget allocations (e.g., 'Office Supplier'
    under an 'Operational' account) through Foreign relation.
    """
    account = models.ForeignKey(ExpenseAccount, on_delete=models.CASCADE, related_name="categories")
    name = models.CharField(max_length=100)

class ExpenseTransaction(models.Model):
    """
    Logs actial financial transaction records for specific expense categories.

    Tracks precise monetary values using DecimalField, timestamps, and
    audit notes for bookeping, compliance, and reporting purposes.
    """
    category = models.ForeignKey(ExpenseCategory, on_delete=models.CASCADE, related_name="transactions")
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    date = models.DateField()
    note = models.TextField(blank=True, null=True)

class TrainingLog(models.Model):
    """
    Audits the history and outcomes of background data training processes.
    
    Tracks automated syncs, machine learning updates, or batch processing
    runs per database entity, capturing performance status and error notes.
    """
    id_log = models.AutoField(primary_key=True)
    model_name = models.CharField(max_length=100)   # contoh: 'member', 'penjualan'
    tanggal_training = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=50, default="sukses")  # sukses/gagal
    notes = models.TextField(blank=True, null=True)

    class Meta:
        db_table = "training_log"
