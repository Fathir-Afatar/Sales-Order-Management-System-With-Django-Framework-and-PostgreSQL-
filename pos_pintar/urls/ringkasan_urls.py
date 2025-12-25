from django.urls import path
from pos_pintar.views import ringkasan_views

urlpatterns = [
    # modul sampah
    path("ringkasan/", ringkasan_views.ringkasan_view, name="ringkasan"),
]