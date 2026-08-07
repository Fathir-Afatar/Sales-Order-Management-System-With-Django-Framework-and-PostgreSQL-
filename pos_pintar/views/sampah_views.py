# Django
from django.shortcuts import render, get_object_or_404, redirect
from django.utils.translation import gettext_lazy as _
from django.contrib.auth.decorators import login_required

# Local application
from pos_pintar.models.produk import Produk
from pos_pintar.models.forms import ProdukSampahForm

@login_required
def sampah_view(request):
    """
    Render the waste (sampah) management view.

    This view retrieves all active products (is_aktif=True) and passes
    them to the 'sampah/sampah.html' template for display. It serves as
    the entry point for managing product waste data.

    Args:
        request (HttpRequest): The incoming HTTP request.
    
    Returns:
        HttpResponse: Rendered HTML page with active product list.
    """
    # ambil semua produk aktif
    produk_list = Produk.objects.filter(is_aktif=True)

    context = {
        "produk_list": produk_list
    }
    return render(request, "sampah/sampah.html", context)

@login_required
def edit_sampah(request, id_produk):
    """
    Render the waste product edit view.

    This view allows editing of waste-related information for a specific
    product using the ProdukSampahForm. If the form is submitted and valid,
    the product data is ipdate and the user is redirected back to the
    sampah module.

    Args:
        request (HttpRequest): The incoming HTTP request containing
            GET or POST parameters.
        id_produk (int): Primary key of the product to edit.
    
    Returns:
        HttpResponse: Rendered HTML page 'sampah/edit_sampah.html' with
        form and product context, or redirect to 'sampah' after save.
    """
    produk = get_object_or_404(Produk, pk=id_produk)

    if request.method == "POST":
        form = ProdukSampahForm(request.POST, instance=produk)
        if form.is_valid():
            form.save()
            return redirect("sampah")  # kembali ke modul sampah
    else:
        form = ProdukSampahForm(instance=produk)

    return render(request, "sampah/edit_sampah.html", 
                  {"form": form, "produk": produk})