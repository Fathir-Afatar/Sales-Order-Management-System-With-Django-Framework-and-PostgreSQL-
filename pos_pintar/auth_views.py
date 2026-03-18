from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from .models import Produk, Member

def login_view(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")

        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)  # simpan session Django
            if user.is_superuser or user.is_staff:
                return redirect("dashboard")
            else:
                return redirect("ringkasan")  # contoh redirect untuk user biasa
        else:
            messages.error(request, "Username atau password salah")
            return redirect("login")

    return render(request, "login.html")


def logout_view(request):
    logout(request)
    return redirect("login")
def guest_home(request):
    return render(request, "guest_home.html")

@login_required
def dashboard_view(request):
    context = {
        "user": request.user,
    }
    return render(request, "dashboard.html", context)


@login_required
def ringkasan_view(request):
    return render(request, "ringkasan.html")

def about_view(request):
    return render(request, "about.html")


def check_kode_produk(request):
    kode = request.GET.get("kode", "").strip()
    exists = Produk.objects.filter(kode_produk=kode).exists()
    return JsonResponse({"exists": exists})

def check_kode_member(request):
    kode = request.GET.get("kode", "").strip()
    exists = Member.objects.filter(kode_member=kode).exists()
    return JsonResponse({"exists": exists})
