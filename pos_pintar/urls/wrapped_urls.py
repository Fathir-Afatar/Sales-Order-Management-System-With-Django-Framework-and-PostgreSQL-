from django.urls import path
from pos_pintar.views import wrapped_views

urlpatterns = [
    path("wrapped/", wrapped_views.wrapped_report, name="wrapped_report"),
]