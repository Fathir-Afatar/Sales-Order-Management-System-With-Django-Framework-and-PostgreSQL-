from django.shortcuts import render, get_object_or_404, redirect
from pos_pintar.models.produk import Produk
from pos_pintar.models.forms import ProdukGiziForm
from django.utils.translation import gettext_lazy as _
from django.contrib.auth.decorators import login_required

@login_required
def gizi_view(request):
    # ambil semua produk untuk ditampilkan kandungan gizinya
    produk_list = Produk.objects.all()
    context = {"produk_list": produk_list,}

    return render(request, "gizi/gizi.html", context)

@login_required
def edit_gizi(request, id_produk):
    produk = get_object_or_404(Produk, pk=id_produk)
    if request.method == "POST":
        form = ProdukGiziForm(request.POST, instance=produk)
        if form.is_valid():
            form.save()
            return redirect("gizi") # kembali ke modul gizi
    else:
        form = ProdukGiziForm(instance=produk)
    return render(request, "gizi/edit_gizi.html", {"form": form, "produk": produk})