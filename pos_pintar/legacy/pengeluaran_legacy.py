
from pos_pintar.models.master import ExpenseTransaction
from django.db.models import Sum

def semua_pengeluaran(limit = None):
    """
    Deprecated: This function is no longer used.
    """
    qs = ExpenseTransaction.objects.all().order_by("category__account")
    if limit:
        qs = qs[:limit]
    return list(qs)

def total_pengeluaran_kategori(category_id: str):
    """
    Deprecated: This function is no longer used.
    """
    total = ExpenseTransaction.objects.filter(category_id=category_id).aggregate(Sum("amount"))["amount__sum"]
    return total or 0