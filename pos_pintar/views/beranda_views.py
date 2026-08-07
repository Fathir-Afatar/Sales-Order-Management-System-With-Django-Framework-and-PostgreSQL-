# Django
from django.shortcuts import render
from django.contrib.auth.decorators import login_required

@login_required
def beranda_view(request):
    """
    Deprecated: This function is no longer used.
    """
    return render(request, 'beranda.html')