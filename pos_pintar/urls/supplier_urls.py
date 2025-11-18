from django.urls import path
from pos_pintar.views import supplier_views

urlpatterns = [
    path('', supplier_views.supplier_list, name='supplier_list'),
    path('add/', supplier_views.supplier_add, name='supplier_add'),
    path('edit/<int:pk>/', supplier_views.supplier_edit, name='supplier_edit'),
    path('delete/<int:pk>/', supplier_views.supplier_delete, name='supplier_delete'),
    path('import/', supplier_views.supplier_import, name='supplier_import'),
]