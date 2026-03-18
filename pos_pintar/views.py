from django.shortcuts import render, redirect
from django.contrib import messages
from .models import Produk, User
from django.apps import AppConfig
from django.http import JsonResponse
from .models import Produk

def produk_list(request):
    produk = Produk.objects.all()
    return render(request, 'list.html', {'produk': produk})

def login_view(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")

        try:
            user = User.objects.get(username=username, password_hash=password)
        except User.DoesNotExist:
            messages.error(request, "Username atau password salah")
            return redirect("login")
        
        # Simapn ke session
        
        request.session["user_id"] = user.id_user
        request.session["role"] = user.role

        #

        if user.role == "admin":
            return redirect("dashboard")
        elif user.role == "kurir":
            return redirect("ringkasan")
        elif user.role == "guest":
            return redirect("guest_home")
        else:
            return redirect("login")
    return render(request, "login.html")

def logout_view(request):
    request.session.flush()
    return redirect("login")

class ProdukConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'produk'

    def ready(self):
        import signals  # pastikan signal dimuat

def check_kode_produk(request):
    kode = request.GET.get("kode", "").strip()
    exists = Produk.objects.filter(kode_produk=kode).exists()
    return JsonResponse({"exists": exists})
