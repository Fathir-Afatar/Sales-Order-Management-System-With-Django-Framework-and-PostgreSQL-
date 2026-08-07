# Standard library
from datetime import datetime

# Local application
from pos_pintar.models.master import ExpenseCategory, ExpenseTransaction

def tambah_pengeluaran(data):
    """
    Add a new expense transaction

    This function validates input data, ensures nominal is numeric and
    category is provided, then creates a new ExpenseTransaction record.

    Args:
        data (dict): Dictionary containing expense details:
            - "nominal" (float/str): Expense amount.
            - "category_id" (int): ID of the expense category.
            - "date" (date, optional): Transaction date. Defaults to today.
            - "keterangan" (str, optional): Note or description.

    Returns:
        bool: true if the expense was successfully created.
    Raises:
        ValueError: If nominal is not numeric or category_is is missing.
    """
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
    """
    Retrieve expense transaction within a date range.

    Args:
        start_date (date): Start date of the range.
        end_date (date): End date of the range.
    
    Returns:
        QuerySet: ExpenseTransaction objects ordered by date descending,
        with related category and account preloaded
    """
    return (ExpenseTransaction.objects
        .filter(date__gte=start_date, date__lte=end_date)
        .select_related("category__account")
        .order_by("-date"))

def pengeluaran_bulan_kategori(start_date, end_date, category_id):
    """
    Retrieve expense transactions for a specific category within a date range.

    Args:
        start_date (date): Start date of the range.
        end_date (date): End date of the range.
        category_id (int): ID of the expense category.
    
    Returns:
        QuertSet: ExpenseTransaction objects filtered by category,
        ordered by date descending.
    """
    return (ExpenseTransaction.objects
        .filter(date__gte=start_date, date__lte=end_date, 
                category_id=category_id)
        .select_related("category__account")
        .order_by("-date"))

def get_pengeluaran_by_id(transaction_id: int):
    """
    Retrieve a single expense transaction by ID

    Args:
        transaction_id (int): ID of the expense transaction.

    Returns:
        ExpenseTransaction or None: The transaction object if found,
        otherwise None.
    """
    try:
        return ExpenseTransaction.objects.get(id=transaction_id)
    except ExpenseTransaction.DoesNotExist:
        return None

def hapus_pengeluaran(transaction_id: int):
    """
    Delete an expense transaction by ID.

    Args:
        transaction_id (int): ID of the expense transaction.

    Returns:
        bool: True if the transaction was deleted, False if not found.
    """
    pengeluaran = get_pengeluaran_by_id(transaction_id)
    if pengeluaran:
        pengeluaran.delete()
        return True
    return False

def edit_pengeluaran(transaction_id: int, data):
    """
    Edit an existing expense transaction.

    This function updates date, amount, note, and category if provided.
    Raises an error if the transaction does not exist.

    Args:
        transaction_id (int): ID of the expense transaction.
        data (dict): Dictionary containing updated fields:
            - "tanggal" (date, optional): New transaction date.
            - "nominal" (float/str, optional): New amount.
            - "keterangan" (str, optional): New note.
            - "category_id (int, optional): New category ID.
    
    Returns:
        bool: True if the transaction was successfully updated.
    Raises:
        ValueError: If the transaction does not exist.
    """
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