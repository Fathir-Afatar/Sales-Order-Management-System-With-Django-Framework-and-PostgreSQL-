# Django
from django.urls import path, include
from django.shortcuts import redirect
from django.conf import settings
from django.conf.urls.static import static
from django.http import HttpResponse

# Local application
from pos_pintar.auth_views import dashboard_view
from pos_pintar.views.nota_views import nota_json
from . import views
from pos_pintar import auth_views
from pos_pintar.views.ringkasan_views import ringkasan_view
from pos_pintar.views.form_penjualan import form_penjualan
from pos_pintar.views import stok_views

def robots_txt(request):
    lines = [
        "User-agent: *",
        "Disallow: /",
    ]
    return HttpResponse("\n".join(lines), content_type="text/plain")

def home_redirect(requests):
    return redirect('/member/')
# url untuk semua modul, bukan fungsi atau link didalam modul
urlpatterns = [
    path("robots.txt", robots_txt),
    path('', auth_views.login_view, name='login'),
    path('dashboard/', dashboard_view, name='dashboard'),
    path('api/nota/<int:transaksi_id>/', nota_json, name='nota_json'),
    path('member/', include('pos_pintar.urls.member_urls')),
    path('member/check_kode/', auth_views.check_kode_member, name="check_kode_member"),
    path('supplier/', include('pos_pintar.urls.supplier_urls')),
    path('pengeluaran/', include('pos_pintar.urls.pengeluaran_urls')),
    path('produk/', include('pos_pintar.urls.produk_urls')),
    path('produk/check_kode/', auth_views.check_kode_produk, name="check_kode_produk"),
    path('pembelian/', include('pos_pintar.urls.pembelian_urls')),
    path('stok/', include('pos_pintar.urls.stok_urls')),
    path('penjualan/', include('pos_pintar.urls.penjualan_urls')),
    path('debug/', include('pos_pintar.urls.debug_urls')),
    path('pengaturan/', include('pos_pintar.urls.pengaturan_urls')),
    path('laporan/', include('pos_pintar.urls.laporan_urls')),
    path('login/', auth_views.login_view, name='login'),
    path('logout/', auth_views.logout_view, name='logout'),
    path('guest/', auth_views.guest_home, name='guest_home'),
    path("dashboard/", auth_views.dashboard_view, name="dashboard"),
    path('ringkasan/', include("pos_pintar.urls.ringkasan_urls")),
    path('about/', auth_views.about_view, name='about'),
    path("form/", include("pos_pintar.urls.form_urls")),
    path("gizi/", include("pos_pintar.urls.gizi_urls")),
    path("sampah/", include("pos_pintar.urls.sampah_urls")),
    path('ml/', include('pos_pintar.urls.ml_urls')),
    path('tracking/', include('pos_pintar.urls.tracking_urls')),
    path('wrapped/', include('pos_pintar.urls.wrapped_urls')),
    path("api/cari-produk/", stok_views.cari_produk_api, name="cari_produk_api"),
    path("preview-transaksi/", stok_views.preview_transaksi_view, name="preview_transaksi"),

] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)