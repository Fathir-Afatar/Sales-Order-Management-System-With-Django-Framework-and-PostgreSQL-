from django.shortcuts import render
from django.contrib.auth.decorators import login_required

@login_required
def beranda_view(request):
    return render(request, 'beranda.html')