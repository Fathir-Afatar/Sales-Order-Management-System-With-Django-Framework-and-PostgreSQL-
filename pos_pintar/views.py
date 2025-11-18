from django.shortcuts import render

# Create your views here.
from django.shortcuts import render
from .models import Produk

def produk_list(request):
    produk = Produk.objects.all()
    return render(request, 'produk_list.html', {'produk': produk})
