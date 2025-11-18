from django.urls import path
from pos_pintar.views import debug_views

urlpatterns = [
    path('debug/', debug_views.debug_view, name='debug_view')
]