from pos_pintar.models.master import ExpenseCategory, ExpenseTransaction
from datetime import datetime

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

def get_pengeluaran_by_id(transaction_id: int): #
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