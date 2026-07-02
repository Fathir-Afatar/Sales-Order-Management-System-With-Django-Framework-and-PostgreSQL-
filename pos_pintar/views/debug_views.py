from django.shortcuts import render
from pos_pintar.services import debug_services
from pos_pintar.services import pengaturan_services
from django.utils.translation import gettext_lazy as _
from django.contrib.auth.decorators import login_required

@login_required
def debug_view(request):
    log_list = debug_services.ambil_log_terakhir()
    status_db = debug_services.cek_status_database()
    status_printer = debug_services.cek_status_printer()
    hasil_simulasi = None

    if request.method == "POST" and "transaksi_id" in request.POST:
        transaksi_id = request.POST.get("transaksi_id")
        if transaksi_id.isdigit():
            hasil_simulasi = pengaturan_services.cetak_nota_thermal(int(transaksi_id))
        else:
            hasil_simulasi = {"error":"ID transaksi harus berupa angka."}
    
    context = {
        "log_list": log_list,
        "status_db": status_db,
        "status_printer": status_printer,
        "hasil_simulasi": hasil_simulasi
    }
    return render(request, "debug/debug_panel.html", context)