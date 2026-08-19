from django.urls import path
from pos_pintar.views import pengaturan_views

urlpatterns = [
        path("", pengaturan_views.pengaturan_view, name='pengaturan'),
        #path("pengaturan/cetak-perayaan/", pengaturan_views.cetak_nota_perayaan_view, name="cetak_nota_perayaan"),
]