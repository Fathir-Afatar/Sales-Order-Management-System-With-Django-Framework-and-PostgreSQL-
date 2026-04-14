from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from pos_pintar.models.master import Supplier
from pos_pintar.services.supplier_services import tambah_supplier, edit_supplier
import pandas as pd
from django.db.models import ProtectedError
import openpyxl # type: ignore
from django.http import HttpResponse
from django.utils.translation import gettext_lazy as _

def supplier_list(request):
    keyword = request.GET.get("q", "")
    if keyword:
        supplier = Supplier.objects.filter(nama_supplier__icontains=keyword)
    else:
        supplier = Supplier.objects.all()

    jumlah_supplier = supplier.count()

    return render(request, "supplier/list.html", {
        "suppliers": supplier, 
        "keyword": keyword,
        "jumlah_supplier": jumlah_supplier,
        })

def supplier_add(request):
    if request.method == "POST":
        data = {
            "kode_supplier": request.POST.get("kode_supplier"),
            "nama_supplier": request.POST.get("nama_supplier"),
            "alamat": request.POST.get("alamat"),
            "no_hp": request.POST.get("no_hp")

        }
        print("Data POST:", data)
        try:
            tambah_supplier(data)
            messages.success(request, _("Supplier berhasil ditambahkan."))
            return redirect("supplier_list")
        except Exception as e:
            messages.error(request, _("Gagal tambah supplier: %(error)s") % {"error": e})
    return render(request, "supplier/form.html", {"mode": "add"})

def supplier_edit(request, pk):
    supplier = get_object_or_404(Supplier, pk=pk)
    if request.method == "POST":
        data = {
            "nama_supplier": request.POST.get("nama_supplier"),
            "alamat": request.POST.get("alamat"),
            "no_hp": request.POST.get("no_hp"),
            "kode_supplier": request.POST.get("kode_supplier")
        }
        try:
            edit_supplier(pk, data)
            messages.success(request, _("Supplier berhasil diperbarui."))
            return redirect("supplier_list")
        except Exception as e:
            messages.error(request, _("Gagal edit supplier: %(error)s") % {"error": e})
    return render(request, "supplier/form.html", {"mode": "edit", "supplier": supplier})

def supplier_delete(request, pk):
    supplier = get_object_or_404(Supplier, pk=pk)
    try:
        supplier.delete()
        messages.success(request, "Supplier berhasil dihapus.")
    except ProtectedError:
        messages.error(request, "Supplier tidak bisa dihapus karena masih dipakai di produk/pembelian.")
    return redirect("supplier_list")

def supplier_import(request):
    if request.method == "POST":
        file = request.FILES.get("file")
        if not file:
            messages.error(request, _("File tidak ditemukan."))
            return redirect("supplier_import")
        
        try:
            df = pd.read_excel(file) if file.name.endswith(".xlsx") else pd.read_csv(file)
            required = {"Nama", "Alamat", "No HP", "Kode Supplier"}
            if not required.issubset(df.columns):
                messages.error(request, _("Format kolom salah."))
                return redirect("supplier_import")
            
            count = 0
            for _, row in df.iterrows():
                data = {
                    "nama_supplier": row["Nama"],
                    "alamat": row["Alamat"],
                    "no_hp": row["No HP"],
                    "kode_supplier": row["Kode Supplier"]
                }
                try:
                    tambah_supplier(data)
                    count += 1
                except Exception as e:
                    print("[ERROR]", row["Nama Supplier"], e)
            
            messages.success(request, _("%(count)s supplier berhasil diimport.") % {"count": count})
            return redirect("supplier_list")
        except Exception as e:
            messages.error(request, _("Gagal import: %(error)s") % {"error": e})
    return render(request, "supplier/import.html")

def export_suppliers_excel(request):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Supplier"

    # Header Kolom

    ws.append(["Kode Supplier", "Nama", "Alamat", "No HP"])

    # isi data dari database

    for supplier in Supplier.objects.all():
        ws.append([
            supplier.kode_supplier,
            supplier.nama_supplier,
            supplier.alamat,
            supplier.no_hp
        ])
    
    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response['Content-Disposition'] = 'attachment; filname=suppliers.xlsx'
    wb.save(response)
    return response