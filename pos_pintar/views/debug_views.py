# Django
from django.utils.translation import gettext_lazy as _
from django.contrib.auth.decorators import login_required
from django.shortcuts import render

# Local application
from pos_pintar.services import debug_services
from pos_pintar.services import pengaturan_services


@login_required
def debug_view(request):
    """
    Render the debug panel view.

    Thus view retrieves the latest system logs, database status,
    and printer status from debug_services. It also handle POST
    requests to simulate printing a thermal receipt from a given
    transaction ID. The results are apssed to the 'debug/debug_panel.html'
    template for rendering.

    Args:
        request (HttpRequest): The incoming HTTP request. If method is POST
            and contains 'transaksi_id', a simulation of receipt printing
            will be performed.
    
    Returns:
        HttpResponse: Rendered HTML page displaying:
            - log_list: Latest system logs.
            - status_db : Database connection status.
            - status_printer: Printer status.
            - hasil_simulasi: Result of receipt simulation (dict or None).
    """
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