from django.urls import path
from pos_pintar.views import member_views

urlpatterns = [
    path('', member_views.member_list, name='member_list'),
    path('form/', member_views.member_form, name='member_form'),
    path('form/<int:id_member>/', member_views.member_form, name='member_edit'),
    path('import/', member_views.import_member, name='import_member'),
    path('hapus/<int:id_member>/', member_views.hapus_member, name='hapus_member'),
    path('export/member/', member_views.export_member_excel_modul_member, name='export_member_excel_modul_member'),
    path('member/kelurahan/', member_views.list_kelurahan_member, name='list_kelurahan_member'),
    path('member/<int:id_member>/kelurahan/edit/', member_views.edit_kelurahan_member, name="edit_kelurahan_member"),
    path('member/<int:pk>/', member_views.member_detail, name="member_detail"),
    path('kelurahan/', member_views.list_kelurahan, name="list_kelurahan"),
    path("kelurahan/add/", member_views.add_kelurahan, name="add_kelurahan"),
    path('kelurahan/import/', member_views.import_kelurahan, name="import_kelurahan"),
    path('kelurahan/<int:id_kelurahan>/edit/', member_views.edit_kelurahan, name='edit_kelurahan'),
    path('kelurahan/<int:id_kelurahan>/delete/', member_views.delete_kelurahan, name="delete_kelurahan"),
]