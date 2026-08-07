# Standard library
import calendar
from datetime import date, timedelta

# Django
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db.models import Sum
from django.utils.translation import gettext_lazy as _
from django.contrib.auth.decorators import login_required

# Local application
from pos_pintar.services import pengeluaran_services
from pos_pintar.models.master import (ExpenseTransaction, 
                                      ExpenseCategory, ExpenseAccount)


@login_required
def pengeluaran_form(request, pk=None):
    """
    Render the expense form view.

    This view allows adding or editing an expense transaction.
    It processes POST data for date, category, nominal, and notes,
    then calls pengeluaran_services to save. On success, redirects
    to expense list.

    Args:
        request (HttpRequest): The incoming HTTP request.
        pk (int, optional): ExpenseTransaction ID for editing. If None,
            a new expense is created.

    Returns:
        HttpResponse: Rendered HTML page 'pengeluaran/form.html' with
        expense and category list, or redirect after save.
    """
    if pk:
        pengeluaran = get_object_or_404(ExpenseTransaction, pk=pk)
    else:
        pengeluaran = ExpenseTransaction()
    if request.method == "POST":
        data = {
            "date": request.POST.get("date"),
            "category_id": request.POST.get("category_id"),

            "nominal": request.POST.get("nominal"),
            "keterangan": request.POST.get("keterangan"),
        }
        try:
            if pk:  # ← kalau ada pk, berarti edit
                pengeluaran_services.edit_pengeluaran(pk, data)
                messages.success(request, _("Pengeluaran berhasil diupdate."))
            else:   # ← kalau tidak ada pk, berarti tambah
                pengeluaran_services.tambah_pengeluaran(data)
                messages.success(request, _("Pengeluaran berhasil ditambahkan."))
            return redirect("pengeluaran_list")
        
        except Exception as e:
            messages.error(request, _(
                "Gagal menyimpan: %(error)s") % {"error": e})
            
    kategori_list = ExpenseCategory.objects.select_related("account").all()
    return render(request, "pengeluaran/form.html",
                  {"pengeluaran": pengeluaran, 
                   "kategori_list": kategori_list})

@login_required
def pengeluaran_list(request):
    """
    Render the expense list view.

    This view retrieves expense transactions for a given month a year,
    optionally filtered by categrory. It calculates totals and prepares
    navigation for previous and next months.

    Args:
        request (HttpRequest): The incoming HTTP request containing
            GET parameters 'bulan', 'tahun', and 'category_id'.
    
    Returns:
        HttpResponse: Rendered HTML page 'pengeluaran/list.html', with
        expnse data, filters, totals, and navigation.
    """
    bulan_str = request.GET.get("bulan")   # format YYYY-MM
    tahun_str = request.GET.get("tahun")
    category_id = request.GET.get("category_id")

    try:
        selected_category_id = int(category_id) if category_id else None
    except (TypeError, ValueError):
        selected_category_id = None

    # --- Hitung range bulan aktif ---
    if bulan_str and "-" in bulan_str:
        tahun, bulan = map(int, bulan_str.split("-"))
    else:
        today = date.today()
        tahun, bulan = today.year, today.month
        bulan_str = f"{tahun}-{bulan:02d}"

    start_date = date(tahun, bulan, 1)
    last_day = calendar.monthrange(tahun, bulan)[1]
    end_date = date(tahun, bulan, last_day)

    # Navigasi bulan sebelumnya & berikutnya
    prev_month = (start_date - timedelta(days=1)).replace(day=1)
    next_month = (end_date + timedelta(days=1)).replace(day=1)
    prev_bulan = prev_month.strftime("%Y-%m")
    next_bulan = next_month.strftime("%Y-%m")

    # --- Ambil data pengeluaran sesuai filter ---
    if selected_category_id:
        data = pengeluaran_services.pengeluaran_bulan_kategori(
            start_date, end_date, selected_category_id)
    else:
        data = pengeluaran_services.pengeluaran_per_bulan(start_date, end_date)
    
    # Hitung jumlah transaksi & total pengeluaran
    jumlah_transaksi = data.count()
    total_pengeluaran = data.aggregate(total=Sum("amount"))["total"] or 0

    kategori_list = ExpenseCategory.objects.select_related("account").all()

    return render(request, "pengeluaran/list.html", {
        "pengeluaran": data,
        "bulan": bulan_str,
        "tahun": tahun_str,
        "category_id": category_id,
        "selected_category_id": selected_category_id,
        "kategori_list": kategori_list,
        "prev_bulan": prev_bulan,
        "next_bulan": next_bulan,
        "jumlah_transaksi": jumlah_transaksi,
        "total_pengeluaran": total_pengeluaran,
    })

def pengeluaran_delete(request, pk):
    """
    Delete and expense transaction.

    This view deletes an expense by ID using pengeluaran_serives.
    On success, shows a success message; on failure, shows an error.

    Args:
        request (HttpRequest): The incoming HTTP request.
        pk (int): ExpenseTransaction ID.
    
    Returns:
        HttpResponseRedirect: Redirect to 'pengeluaran_list'.
    """
    try:
        pengeluaran_services.hapus_pengeluaran(pk)
        messages.success(request, _("Pengeluaran berhasil dihapus."))
    except Exception as e:
        messages.error(request, (
            "Gagal menghapus pengeluaran: %(error)s") % {"error": e})
    return redirect("pengeluaran_list")

# Daftar Akun
@login_required
def account_list(request):
    """
    Render the expense account list view.

    This view retrieves all ExpenseAccount records with aggregated
    total amounts from related categories and transactions.

    Args:
        request (HttpRequest): The incoming HTTP request.
    
    Returns:
        HttpResponse: Rendered HTML page 'pengeluaran/account_list.html'
        with account data.
    """
    accounts = ExpenseAccount.objects.annotate(total_amount=Sum(
        'categories__transactions__amount')).order_by('name')

    return render(request, "pengeluaran/account_list.html", {
        "accounts": accounts})

# Tambah Akun
@login_required
def add_account(request):
    """
    Add a new expense account.

    This view handels POST requests to create a new ExpenseAccount.
    It validates required fields and checks for duplicate names.
    On success, saves the account and redirects to the account list.

    Args:
        request (HttpRequest): The incoming HTTP request.

    Returns:
        HttpResponse: Rendered HTML form or redirect to 'account_list'.
    """
    if request.method == "POST":
        name = request.POST.get("name")
        description = request.POST.get("description")

        if not name: # validasi nama
            messages.error(request, _("Nama akun wajib diisi."))
            return redirect("add_account")
        
        if ExpenseAccount.objects.filter(name=name).exists():
            messages.error(request, _("Nama akun sudah digunakan."))
            return redirect("add_account")
        
        ExpenseAccount.objects.create( 
            name=name, description=description) # Simpan akun baru
        
    return render(request, "pengeluaran/add_account.html")

# Detail akun + kategori
@login_required
def account_detail(request, pk):
    """
    Render the expense account details view.

    This view retrieves a specific Expense Account and its categories,
    then renders them in 'pengeluaran/account_detail.html'.

    Args:
        request (HttpRequest): The incoming HTTP request.
        pk (int): ExpenseAccount ID.

    Returns:
        HttpResponse: Rendered HTML page with account and categories.
    """
    account = get_object_or_404(ExpenseAccount, pk=pk)
    categories = account.categories.all()
    return render(request, "pengeluaran/account_detail.html", {
        "account": account, 
        "categories": categories,})

# Tambah Kategori
@login_required
def add_category(request):
    """
    Add a new expense category.

    This view handles POST requests to create a new ExpenseCategory
    under a specific account. It validates required fields and checks
    for duplicates. On success, saves and redirects to account detail.

    Args:
        request (HttpRequest): The incoming HTTP request.
    
    Returns:
        HttpResponse: Rendered HTML form or redirect to 'account_detail'.
    """
    if request.method == "POST":
        account_id = request.POST.get("account_id")
        name = request.POST.get("name")

        if not account_id or not name:
            messages.error(request, _("Akun dan nama kategori wajib diisi."))
            return redirect("add_category")

        account = get_object_or_404(ExpenseAccount, id=account_id)

        if ExpenseCategory.objects.filter(account=account, name=name).exists():
            messages.error(request, _(
                "Kategori dengan nama ini sudah ada di akun tersebut."))
            return redirect("add_category")
        
        ExpenseCategory.objects.create(account=account, name=name)
        messages.success(request, _("Kategori berhasil ditambahkan."))
        return redirect("account_detail", pk=account.id)
    accounts = ExpenseAccount.objects.all()
    return render(request, "pengeluaran/add_category.html",
                  {"accounts": accounts})

@login_required
def edit_account(request, id_account):
    """
    Edit an expense account.

    This view allows editing of an ExpenseAccount's name and description.
    On success, saves and redirects to the account list.
    
    Args:
        request (HttpRequest): The incoming HTTP request.
        id_account (int): ExpenseAccoung ID.
    
    Returms:
        HttpResponse: Rendered HTML form or redirect to 'account_list'.
    """
    account = ExpenseAccount.objects.filter(id=id_account).first()
    if not account:
        return redirect('account_list')

    if request.method == "POST":
        name = request.POST.get("name")
        description = request.POST.get("description")

        account.name = name
        account.description = description
        account.save()

        return redirect('account_list')

    # kalau GET, tampilkan halaman edit dengan data lama
    return render(request, "pengeluaran/edit_account.html", {"account": account})

def hapus_account(request, id_account):
    """
    Delete an expense account.

    This view deletes an ExpenseAccount by ID and redirects to the
    account list.

    Args:
        request (HttpRequest): The incoming HTTP request.
        id_account (int): ExpenseAccount ID.
    
    Returns:
        HttpResponseRedirect: Redirect to 'account_list'.
    """
    account = ExpenseAccount.objects.filter(id=id_account).first()
    if account:
        account.delete()
    return redirect('account_list')