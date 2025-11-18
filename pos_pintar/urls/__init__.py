from django.urls import path, include

urlpatterns = [
    path('member/', include('pos_pintar.urls.member_urls')),
]