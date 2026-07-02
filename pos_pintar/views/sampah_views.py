# sampah_views.py
from django.shortcuts import render, get_object_or_404, redirect
from pos_pintar.models.produk import Produk
from pos_pintar.models.forms import ProdukSampahForm
from django.utils.translation import gettext_lazy as _
from django.contrib.auth.decorators import login_required

@login_required
def sampah_view(request):
    # ambil semua produk aktif
    produk_list = Produk.objects.filter(is_aktif=True)

    context = {
        "produk_list": produk_list
    }
    return render(request, "sampah/sampah.html", context)

@login_required
def edit_sampah(request, id_produk):
    produk = get_object_or_404(Produk, pk=id_produk)

    if request.method == "POST":
        form = ProdukSampahForm(request.POST, instance=produk)
        if form.is_valid():
            form.save()
            return redirect("sampah")  # kembali ke modul sampah
    else:
        form = ProdukSampahForm(instance=produk)

    return render(request, "sampah/edit_sampah.html", {"form": form, "produk": produk})