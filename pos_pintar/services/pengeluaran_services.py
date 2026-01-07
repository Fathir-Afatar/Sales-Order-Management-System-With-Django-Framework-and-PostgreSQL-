from pos_pintar.models.master import ExpenseAccount, ExpenseCategory, ExpenseTransaction
from datetime import datetime, date
from django.db.models import Sum

def tambah_pengeluaran(data):
    try:
        nominal = float(data.get("nominal"))
    except (TypeError, ValueError):
        raise ValueError("Nominal harus berupa angka")
    if not data.get("category_id"):
        raise ValueError("Kategori tidak boleh kosong")
    tanggal = data.get("date") or datetime.now().date()
    category = ExpenseCategory.objects.get(id=data.get("category_id"))

    ExpenseTransaction.objects.create(
        category=category,
        amount=nominal,
        date=tanggal,
        note=data.get("keterangan")
    )
    return True

def semua_pengeluaran(limit = None):
    qs = ExpenseTransaction.objects.all().order_by("category__account")
    if limit:
        qs = qs[:limit]
    return list(qs)

def pengeluaran_per_bulan(start_date, end_date):
    return (ExpenseTransaction.objects
        .filter(date__gte=start_date, date__lte=end_date)
        .select_related("category__account")
        .order_by("-date"))

def pengeluaran_bulan_kategori(start_date, end_date, category_id):
    return (ExpenseTransaction.objects
        .filter(date__gte=start_date, date__lte=end_date, category_id=category_id)
        .select_related("category__account")
        .order_by("-date"))

def total_pengeluaran_kategori(category_id: str):
    total = ExpenseTransaction.objects.filter(category_id=category_id).aggregate(Sum("amount"))["amount__sum"]
    return total or 0

def get_pengeluaran_by_id(transaction_id: int):
    try:
        return ExpenseTransaction.objects.get(id=transaction_id)
    except ExpenseTransaction.DoesNotExist:
        return None

def hapus_pengeluaran(transaction_id: int):
    pengeluaran = get_pengeluaran_by_id(transaction_id)
    if pengeluaran:
        pengeluaran.delete()
        return True
    return False

def edit_pengeluaran(transaction_id: int, data):
    pengeluaran = get_pengeluaran_by_id(transaction_id)
    if not pengeluaran:
        raise ValueError("Data pengeluaran tidak ditemukan")
    
    pengeluaran.date = data.get("tanggal") or pengeluaran.date
    pengeluaran.amount = float(data.get("nominal")) or pengeluaran.amount
    pengeluaran.note = data.get("keterangan") or pengeluaran.note

    if data.get("category_id"):
        pengeluaran.category_id = data.get("category_id")

    pengeluaran.save()
    return True