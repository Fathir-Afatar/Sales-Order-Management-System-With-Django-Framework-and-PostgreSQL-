from django.shortcuts import render

def beranda_view(request):
    return render(request, 'beranda.html')