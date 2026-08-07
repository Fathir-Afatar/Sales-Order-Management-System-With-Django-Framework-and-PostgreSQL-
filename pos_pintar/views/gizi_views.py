# Django
from django.utils.translation import gettext_lazy as _
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, get_object_or_404, redirect

# Local application
from pos_pintar.models.produk import Produk
from pos_pintar.models.forms import ProdukGiziForm

@login_required
def gizi_view(request):
    """
    Render the nutrition overview view.

    Thus view retrieves all products from the database and passes them
    to the 'gizi/gizi.html' template for displaying their nutritional
    informations.

    Args:
        request (HttpRequest): The incoming HTTP request.
    
    Request:
        HttpResponse: Rendered HTML page showing product list with 
        nutritional data.
    """
    # ambil semua produk untuk ditampilkan kandungan gizinya
    produk_list = Produk.objects.all()
    context = {"produk_list": produk_list,}

    return render(request, "gizi/gizi.html", context)

@login_required
def edit_gizi(request, id_produk):
    """
    Render the nutrition edit view for a product.

    This view allows editing of nutritional information for a specific
    product using the ProdukGiziForm. If the form is submitted and valid,
    the product's nutrition data is updated and the user is redirected
    back to the main nutrition module.

    Args:
        request (HttpRequest): The incoming HTTP request containing
            GET or POST parameters.
        id_produk (int): Primary key of the product to edit.
    
    Returns:
        HttpResponse: Rendered HTML page 'gizi/edit_gizi.html' with
        the form and product context, or redirect to 'gizi' after
        successful update.
    """
    produk = get_object_or_404(Produk, pk=id_produk)
    if request.method == "POST":
        form = ProdukGiziForm(request.POST, instance=produk)
        if form.is_valid():
            form.save()
            return redirect("gizi") # kembali ke modul gizi
    else:
        form = ProdukGiziForm(instance=produk)
    return render(request, "gizi/edit_gizi.html", {
        "form": form,
        "produk": produk
        })