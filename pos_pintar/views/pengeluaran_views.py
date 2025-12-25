from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from datetime import datetime
from django.db.models import Sum
from pos_pintar.services.pengeluaran_services import tambah_pengeluaran, semua_pengeluaran, pengeluaran_per_bulan, pengeluaran_bulan_kategori, hapus_pengeluaran, edit_pengeluaran
from pos_pintar.models.master import ExpenseTransaction, ExpenseCategory, ExpenseAccount

def pengeluaran_form(request, pk=None):
    if pk:
        pengeluaran = get_object_or_404(ExpenseTransaction, pk=pk)
    else:
        pengeluaran = ExpenseTransaction()
    if request.method == "POST":
        data = {
            "tanggal": request.POST.get("tanggal"),
            "category_id": request.POST.get("category_id"),

            "nominal": request.POST.get("nominal"),
            "keterangan": request.POST.get("keterangan"),
        }
        print("Data POST:", data)
        try:
            if pk:  # ← kalau ada pk, berarti edit
                edit_pengeluaran(pk, data)
                messages.success(request, "Pengeluaran berhasil diupdate.")
            else:   # ← kalau tidak ada pk, berarti tambah
                tambah_pengeluaran(data)
                messages.success(request, "Pengeluaran berhasil ditambahkan.")
            return redirect("pengeluaran_list")
        
        except Exception as e:
            messages.error(request, f"Gagal menyimpan: {e}")
    kategori_list = ExpenseCategory.objects.select_related("account").all()
    return render(request, "pengeluaran/form.html", {"pengeluaran": pengeluaran, "kategori_list": kategori_list})

def pengeluaran_list(request):
    bulan =request.GET.get("bulan")
    tahun = request.GET.get("tahun")
    category_id = request.GET.get("category_id")

    try:
        selected_category_id = int(category_id) if category_id else None
    except (TypeError, ValueError):
        selected_category_id = None

    bulan_list = [
        "01 - Januari", "02 - Februari", "03 - Maret", "04 - April",
        "05 - Mei", "06 - Juni", "07 - Juli", "08 - Agustus",
        "09 - September", "10 - Oktober", "11 - November", "12 - Desember"
    ]
    tahun_list = [str(datetime.now().year - i) for i in range(2)]
    
    kategori_list = ExpenseCategory.objects.select_related("account").all()

    if bulan and selected_category_id:
        data = pengeluaran_bulan_kategori(bulan, int(tahun), selected_category_id)
    elif bulan and not selected_category_id:
        data = pengeluaran_per_bulan(bulan, int(tahun))
    elif not bulan and selected_category_id:
        data = pengeluaran_bulan_kategori(selected_category_id)
    else:
        data = semua_pengeluaran()

    print("Jumlah pengeluaran:", len(data))
    return render(request, "pengeluaran/list.html", {
        "pengeluaran": data,
        "bulan": bulan,
        "tahun": tahun,
        "category_id": category_id,
        "selected_category_id": selected_category_id,
        "bulan_list": bulan_list,
        "tahun_list": tahun_list,
        "kategori_list": kategori_list,
    })

def pengeluaran_delete(request, pk):
    try:
        hapus_pengeluaran(pk)
        messages.success(request, "Pengeluaran berhasil dihapus.")
    except Exception as e:
        messages.error(request, f"Gagal menghapis pengeluaran: {e}")
    return redirect("pengeluaran_list")

# Daftar Akun

def account_list(request):
    accounts = ExpenseAccount.objects.annotate(total_amount=Sum('categories__transactions__amount')).order_by('name')

    return render(request, "pengeluaran/account_list.html", {"accounts": accounts})

# Tambah Akun

def add_account(request):
    if request.method == "POST":
        name = request.POST.get("name")
        description = request.POST.get("description")

        if not name: # validasi nama
            messages.error(request, "Nama akun wajib diisi.")
            return redirect("add_account")
        
        if ExpenseAccount.objects.filter(name=name).exists(): # Cek duplikat nama akun
            messages.error(request, "Nama akun sudah digunakan.")
            return redirect("add_account")
        
        ExpenseAccount.objects.create( 
            name=name, description=description) # Simpan akun baru
        
    return render(request, "pengeluaran/add_account.html")

# Detail akun + kategori

def account_detail(request, pk):
    account = get_object_or_404(ExpenseAccount, pk=pk)
    categories = account.categories.all()
    return render(request, "pengeluaran/account_detail.html", {"account": account, "categories": categories,})

# Tambah Kategori

def add_category(request):
    if request.method == "POST":
        account_id = request.POST.get("account_id")
        name = request.POST.get("name")

        if not account_id or not name:
            messages.error(request, "Akun dan nama kategori wajib diisi.")
            return redirect("add_category")

        account = get_object_or_404(ExpenseAccount, id=account_id)

        if ExpenseCategory.objects.filter(account=account, name=name).exists(): # Cek duplikat kategori dalam akun yang sama
            messages.error(request, "Kategori dengan nama ini sudah ada di akun tersebut.")
            return redirect("add_category")
        
        ExpenseCategory.objects.create(account=account, name=name)
        messages.success(request, "kategori berhasil ditambahkan.")
        return redirect("account_detail", pk=account.id)
    accounts = ExpenseAccount.objects.all()
    return render(request, "pengeluaran/add_category.html", {"accounts": accounts})

def edit_account(request, id_account):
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
    account = ExpenseAccount.objects.filter(id=id_account).first()
    if account:
        account.delete()
    return redirect('account_list')