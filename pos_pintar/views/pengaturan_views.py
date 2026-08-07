
# Django
from django.shortcuts import render, redirect
from django.contrib import messages
from django.utils.translation import gettext_lazy as _
from django.utils import translation
from django.conf import settings
from django.contrib.auth.decorators import login_required

# Local application
from pos_pintar.models.pengaturan import PengaturanUmum
from pos_pintar.services import pengaturan_services

@login_required
def pengaturan_view(request):
    """
    Render the settings panel view.

    This view manages application settings including:
        - Receipt format (header, footer, font size, paper width).
        - USB printer configuration (default printer, test printing).
        - General settings (language, currency, font).
    
    Suppored POST actions:
        - "simpan_nota": Save receipt format configuration.
        - "preview_nota" : Generate a preview of receipt layout.
        - "simpan_printer": Save default USB printer.
        - "test_printer": Perform a test print on selected printer.
        - "simpan_umum": Save general settings (language, currency, font).
    
    Args:
        request (HttpRequest): The incoming HTTP request containing
            GET or POST parameters.
    
    Returns:
        HttpResponse: Rendered HTML page 'pengaturan/pengaturan_panel.html'
        with context including:
        - nota_config: Current receipt format configuration.
        - printer_list: Available USB printers.
        - preview_nota: Preview text for receipt.
        - font_size: Selected font size.
        - pengaturan: General settings object.
    """
    nota_config = pengaturan_services.ambil_format_nota()
    printer_list = pengaturan_services.get_usb_printer_list()
    pengaturan_umum, created = PengaturanUmum.objects.get_or_create(
        id=1,
        defaults={
            "bahasa": "id",
            "mata_uang": "IDR",
            "simbol_mata_uang": "Rp",
            "font_web": "default"
        }
    )

    if request.method == "POST":
        printer_id = request.POST.get("printer_usb")
        if "simpan_nota" in request.POST:
            data = {
                "header": request.POST.get("header", "").strip(),
                "footer": request.POST.get("footer", "").strip(),
                "font_size": int(request.POST.get("font_size", 12)),
                "margin_kiri": 5,
                "margin_kanan": 5,
                "lebar_kertas": "58mm"
            }
            pengaturan_services.simpan_format_nota(data)
            messages.success(request, "Format nota berhasil disimpan.")
        elif "preview_nota" in request.POST:
            header = request.POST.get("header", "").strip()
            footer = request.POST.get("footer", "").strip()
            font_size = int(request.POST.get("font_size", 12))
            lebar = 32
            isi_nota = f"""{header.center(32)}
    Produk A x2 Rp10.000
    Produk B x1 Rp5.000

    Total       Rp25.000

    {footer.center(32)}"""
            request.session["preview_nota"] = isi_nota
            request.session["font_size"] = font_size
        
        elif "simpan_printer" in request.POST:
            if printer_id:
                vendor, product = printer_id.split(":")
                pengaturan_services.simpan_printer_default(vendor, product)
                messages.success(request, "Printer default berhasil disimpan.")
            else:
                messages.error(request, "Pilih printer terlebih dahulu.")
        elif "test_printer" in request.POST:
            if printer_id:
                vendor, product = printer_id.split(":")
                vendor_id = int(vendor, 16)
                product_id = int(product, 16)
                success = pengaturan_services.test_cetak_usb(vendor_id, product_id)
                if success:
                    messages.success(request, "Tes cetak berhasil.")
                else:
                    messages.error(request, "Tes cetak gagal.")
            else:
                messages.error(request, "Pilih printer terlebih dahulu.")
        
        # simpan pengaturan umum (bahasa, mata uang, font)
        elif "simpan_umum" in request.POST:
            bahasa = request.POST.get("bahasa")
            pengaturan_umum.bahasa = bahasa
            pengaturan_umum.mata_uang = request.POST.get("mata_uang")
            pengaturan_umum.font_web = request.POST.get("font_web")
            pengaturan_umum.simbol_mata_uang = "$" if pengaturan_umum.mata_uang == "USD" else "Rp"
            pengaturan_umum.save()

            # aktifkan bahasa pilihan
            translation.activate(bahasa)

            # simpan ke session
            request.session["django_language"] = bahasa

            # simpan ke cookie agar LocaleMiddleware konsisten
            response = redirect("pengaturan")
            response.set_cookie(settings.LANGUAGE_COOKIE_NAME, bahasa)

            messages.success(request, _("Pengaturan umum berhasil disimpan."))
            return response

        return redirect("pengaturan")
    
    return render(request, "pengaturan/pengaturan_panel.html", {
        "nota_config": nota_config,
        "printer_list": printer_list,
        "preview_nota": request.session.pop("preview_nota", ""),
        "font_size": request.session.pop("font_size", nota_config.font_size),
        "pengaturan": pengaturan_umum,
    })

def cetak_nota_perayaan_view(request):
    """
    Deprecated: This function is no longer used.
    """
    if request.method == "POST":
        pengaturan_services.cetak_nota_perayaan()
        messages.success(request, "Nota perayaan berhasil dicetak.")
    return redirect("pengaturan")