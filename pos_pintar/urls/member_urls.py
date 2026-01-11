from django.urls import path
from pos_pintar.views import member_views

urlpatterns = [
    path('', member_views.member_list, name='member_list'),
    path('form/', member_views.member_form, name='member_form'),
    path('form/<int:id_member>/', member_views.member_form, name='member_edit'),
    path('import/', member_views.import_member, name='import_member'),
    path('hapus/<int:id_member>/', member_views.hapus_member, name='hapus_member'),
    path('export/member/', member_views.export_member_excel_modul_member, name='export_member_excel_modul_member'),
]