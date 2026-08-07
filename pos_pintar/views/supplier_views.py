# Third-party
import pandas as pd
import openpyxl # type: ignore

# Django
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db.models import ProtectedError
from django.http import HttpResponse
from django.utils.translation import gettext_lazy as _
from django.contrib.auth.decorators import login_required

# Local application
from pos_pintar.models.master import Supplier
from pos_pintar.services import supplier_services

@login_required
def supplier_list(request):
    """
    Render the supplier list view.

    This view retrieves all suppliers, optionally filtered by keyword
    (name contains). It also counts the total suppliers and renders
    them in 'supplier/list.html'

    Args:
        request (HttpRequest): The incoming HTTP request containing
            GET parameter 'q' (str, optional).
    
    Returns:
        HttpResponse: Rendered HTML page with supplier list and count.
    """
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

@login_required
def supplier_add(request):
    """
    Add a new supplier.

    This view handles POST requests to create a new Supplier record.
    It validates required fields and saves via supplier_services.
    On success, redirects to the supplier list.

    Args:
        request (HttpRequest): The incoming HTTP request.
    
    Returns:
        HttpResponse: Rendered HTML form or redirect to 'supplier_list'.
    """
    if request.method == "POST":
        data = {
            "kode_supplier": request.POST.get("kode_supplier"),
            "nama_supplier": request.POST.get("nama_supplier"),
            "alamat": request.POST.get("alamat"),
            "no_hp": request.POST.get("no_hp")

        }
        try:
            supplier_services.tambah_supplier(data)
            messages.success(request, _("Supplier berhasil ditambahkan."))
            return redirect("supplier_list")
        except Exception as e:
            messages.error(
                request, _("Gagal tambah supplier: %(error)s") % {"error": e})
    return render(request, "supplier/form.html", {"mode": "add"})

@login_required
def supplier_edit(request, pk):
    """
    Edit an existing supplier.

    Thus view retrieves a supplier by ID, allows editing of its details,
    and saves via supplier_services. On success, redirects to the 
    supplier list.

    Args:
        request (HttpRequest): The incoming HTTP request.
        pk (int): Supplier ID.
    
    Returns:
        HttpResponse: Rendered HTML form or redirect to 'supplier_list'.
    """
    supplier = get_object_or_404(Supplier, pk=pk)
    if request.method == "POST":
        data = {
            "nama_supplier": request.POST.get("nama_supplier"),
            "alamat": request.POST.get("alamat"),
            "no_hp": request.POST.get("no_hp"),
            "kode_supplier": request.POST.get("kode_supplier")
        }
        try:
            supplier_services.edit_supplier(pk, data)
            messages.success(request, _("Supplier berhasil diperbarui."))
            return redirect("supplier_list")
        except Exception as e:
            messages.error(
                request, _("Gagal edit supplier: %(error)s") % {"error": e})
    return render(request, "supplier/form.html", 
                  {"mode": "edit", "supplier": supplier})

def supplier_delete(request, pk):
    """
    Delete a supplier by ID.

    This view deletes a Supplier record. If deletion fails due to 
    ProtectedError (supplier still used in products/purchases),
    an error message is shown.

    Args:
        request (HttpRequest): The incoming HTTP request.
        pk (int): Supplier ID.
    
    Returns:
        HttpResponseRedirect: Redirect to 'supplier_list'.
    """
    supplier = get_object_or_404(Supplier, pk=pk)
    try:
        supplier.delete()
        messages.success(request, "Supplier berhasil dihapus.")
    except ProtectedError:
        messages.error(request, "Supplier tidak bisa dihapus karena " \
        "masih dipakai di produk/pembelian.")
    return redirect("supplier_list")

@login_required
def supplier_import(request):
    """
    Import suppliers from Excel or CSV file.

    This view supports two actions:
        - "preview": Load the uploaded file, validate required columns,
            and show a preview of the first 10 rows.
        - "import": Create Supplier records form the previewed data 
        stored in session, the clear the preview.
    
    Args:
        request (HttpRequest): The incoming HTTP request containing
            POST parameters and uploaded file.
        
    Returns:
        HttpResponse: Rendered HTML page 'supplier/import.html' 
        with preview,
        or redirect to 'supplier_lit' after import.
    """
    preview = None
    if request.method == "POST":
        action = request.POST.get("action")

        if action == "preview" and request.FILES.get("file"):
            file = request.FILES["file"]
            df = pd.read_excel(file) if file.name.endswith(".xlsx") \
                  else pd.read_csv(file)
            df.columns = [col.strip().replace(" ", "_") for col in df.columns]
            required = {"Nama", "Alamat", "No_HP", "Kode_Supplier"}
            if not required.issubset(df.columns):
                messages.error(request, _("Format kolom salah."))
                return redirect("supplier_import")

            preview = df.head(10).to_dict(orient="records")
            request.session["supplier_preview"] = df.to_dict(orient="records")
            return render(request, "supplier/import.html", 
                          {"preview": preview})

        elif action == "import":
            data_rows = request.session.get("supplier_preview", [])
            count = 0
            for row in data_rows:
                data = {
                    "nama_supplier": row["Nama"],
                    "alamat": row["Alamat"],
                    "no_hp": row["No_HP"],
                    "kode_supplier": row["Kode_Supplier"]
                }
                supplier_services.tambah_supplier(data)
                count += 1
            request.session.pop("supplier_preview", None)
            messages.success(request, _("%(count)s supplier berhasil diimport.") \
                              % {"count": count})
            return redirect("supplier_list")

    return render(request, "supplier/import.html")

def export_suppliers_excel(request):
    """
    Export all suppliers to an Excel file.

    This view generates an Excel workbook containing supplier data
    (code, name, address, phone) and returns it as a downloadable response.

    Returns:
        HttpResponse: Excel file response with supplier data.
    """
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

@login_required
def supplier_detail(request, pk):
    """
    Render the supplier detail view.

    This view retrieves a specific supplier by primary key and renders
    the 'supplier/detail.html' template with supplier information.

    Args:
        request (HttpRequest): The incoming HTTP request.
        pk (int): Supplier ID.
    
    Returns:
        HttpResponse: Rendered HTML page with supplier details.
    """
    suppliers = get_object_or_404(Supplier, pk=pk)
    return render(request, "supplier/detail.html", {"suppliers": suppliers})