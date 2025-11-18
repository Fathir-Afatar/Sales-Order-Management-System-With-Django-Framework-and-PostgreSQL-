from django.shortcuts import render
from django.contrib import messages
from datetime import datetime
from pos_pintar.services.stok_services import generate_kartu_stok, get_daftar_nama_barang, get_produk_id_by_nama, get_stok_akhir_semua_produk, cek_log_harian
from pos_pintar.models.produk import Produk
from django.db.models import Sum, Min, Max, F
from pos_pintar.models.log import LogStok
import openpyxl # type: ignore
from openpyxl.styles import Font # type: ignore
from django.http import HttpResponse

def kartu_stok_view(request):
    daftar_nama_barang = get_daftar_nama_barang()
    daftar_tahun = [2025, 2026, 2027]
    nama_bulan_map = {
        1: "Januari", 2: "Februari", 3: "Maret", 4: "April",
        5: "Mei", 6: "Juni", 7: "Juli", 8: "Agustus",
        9: "September", 10: "Oktober", 11: "November", 12: "Desember"
    }
    daftar_bulan = [(i, nama_bulan_map[i]) for i in range(1, 13)]
    print("[DEBUG] daftar_bulan:", daftar_bulan)
    kartu = []
    nama_barang = ""
    bulan = ""
    tahun = ""
    bulan_nama = ""

    if request.method == "POST":
        nama_barang = request.POST.get("nama_barang")
        bulan = int(request.POST.get("bulan"))
        tahun = int(request.POST.get("tahun"))
        produk_id = get_produk_id_by_nama(nama_barang)
        bulan_nama = nama_bulan_map.get(bulan, str(bulan))
        if produk_id:
            kartu = generate_kartu_stok(produk_id, bulan, tahun)
        else:
            messages.warning(request, "Produk tidak ditemukan.")

    return render(request, "stok/kartu_stok.html", {
        "daftar_nama_barang": daftar_nama_barang,
        "daftar_bulan": daftar_bulan,
        "daftar_tahun": daftar_tahun,
        "kartu": kartu,
        "nama_barang": nama_barang,
        "bulan": bulan,
        "tahun": tahun,
        "bulan_nama": bulan_nama
    })

def ringkasan_stok_view(request):
    tanggal = request.GET.get("tanggal") or datetime.now().strftime("%Y-%m-%d")
    if "/"  in tanggal:
        try:
            tanggal_obj = datetime.strptime(tanggal, "%d/%m/%Y")
            tanggal = tanggal_obj.strftime("%Y-%m-%d")
        except ValueError:
            tanggal_obj = datetime.now()
    else:
        try:
            tanggal_obj = datetime.strptime(tanggal, "%Y-%m-%d")
        except ValueError:
            tanggal_obj = datetime.now()
    tanggal_label = tanggal_obj.strftime("%d %B %Y")

    ringkasan = get_stok_akhir_semua_produk(tanggal)
    return render(request, "stok/ringkasan_stok.html", {
        "tanggal": tanggal,
        "tanggal_label": tanggal_label,
        "ringkasan": ringkasan
    })

def audit_log_harian_view(request, produk_id):
    tanggal_str = request.GET.get("tanggal") or datetime.now().strftime("%Y-%m-%d")
    try:
        tanggal_obj = datetime.strptime(tanggal_str.strip(), "%Y-%m-%d")
    except ValueError:
        tanggal_obj = datetime.now()
    logs = cek_log_harian(produk_id, tanggal_obj.strftime("%Y-%m-%d"))
    try:
        produk = Produk.objects.get(id_produk=produk_id)
        nama_produk = produk.nama_produk
    except Produk.DoesNotExist:
        nama_produk = "(Produk tidak ditemukan)"
    return render(request, "stok/log_harian.html", {
        "produk_id": produk_id,
        "nama_produk": nama_produk,
        "tanggal": tanggal_obj,
        "logs": logs
    })

def stok_tab_view(request):
    daftar_nama_barang = get_daftar_nama_barang()
    nama_bulan_map = {
        1: "Januari", 2: "Februari", 3: "Maret", 4: "April",
        5: "Mei", 6: "Juni", 7: "Juli", 8: "Agustus",
        9: "September", 10: "Oktober", 11: "November", 12: "Desember"
    }
    daftar_bulan = [(i, nama_bulan_map[i]) for i in range(1, 13)]
    daftar_tahun = [2025, 2026, 2027]

    kartu = []
    ringkasan = []
    tanggal_ringkasan = request.GET.get("tanggal") or request.POST.get("tanggal") or None
    active_tab = request.GET.get("tab") or request.POST.get("tab") or "kartu"

    tanggal_awal = request.GET.get("tanggal_awal") or datetime.now().strftime("%Y-%m-%d")
    tanggal_akhir = request.GET.get("tanggal_akhir") or datetime.now().strftime("%Y-%m-%d")

    try:
        tanggal_obj_awal = datetime.strptime(tanggal_awal.strip(), "%Y-%m-%d").date()
        tanggal_obj_akhir = datetime.strptime(tanggal_akhir.strip(), "%Y-%m-%d").date()
    except Exception:
        today = datetime.now().date()
        tanggal_obj_awal = today
        tanggal_obj_akhir = today
        tanggal_awal = today.strftime("%Y-%m-%d")
        tanggal_akhir = today.strftime("%Y-%m-%d")

    rekap = []
    produk_list = Produk.objects.all().order_by("nama_produk")
    for produk in produk_list:
        rekap.append(hitung_rekap_stok(produk, tanggal_obj_awal, tanggal_obj_akhir))

    tanggal_label = ""
    if tanggal_ringkasan:
        try:
            if "/" in tanggal_ringkasan:
                tanggal_obj = datetime.strptime(tanggal_ringkasan, "%d/%m/%Y")
                tanggal_ringkasan = tanggal_obj.strftime("%Y-%m-%d")
            else:
                tanggal_obj = datetime.strptime(tanggal_ringkasan, "%Y-%m-%d")
            tanggal_label = tanggal_obj.strftime("%d %B %Y")
        except ValueError:
            tanggal_label = ""
    nama_barang = ""
    bulan = None
    tahun = None

    if request.method == "POST":
        nama_barang = request.POST.get("nama_barang")
        bulan_val = int(request.POST.get("bulan"))
        tahun_val = int(request.POST.get("tahun"))
        bulan = int(bulan_val) if bulan_val else None
        tahun = int(tahun_val) if tahun_val else None

        produk_id = get_produk_id_by_nama(nama_barang)
        if produk_id:
            kartu = generate_kartu_stok(produk_id, bulan, tahun)

    if tanggal_ringkasan:
        ringkasan = get_stok_akhir_semua_produk(tanggal_ringkasan)
    bulan_nama = nama_bulan_map.get(bulan, str(bulan)) if (request.method == "POST" and bulan is not None) else ""

    return render(request, "stok/stok_tab.html", {
        "daftar_nama_barang": daftar_nama_barang,
        "daftar_bulan": daftar_bulan,
        "daftar_tahun": daftar_tahun,
        "kartu": kartu,
        "ringkasan": ringkasan,
        "tanggal_ringkasan": tanggal_ringkasan or "",
        "tanggal_label": tanggal_label,
        "active_tab": active_tab,
        "nama_barang": nama_barang if request.method == "POST" else "",
        "bulan": bulan if request.method == "POST" else "",
        "tahun": tahun if request.method == "POST" else "",
        "bulan_nama": bulan_nama,
        "rekap": rekap,
        "tanggal_awal": tanggal_awal,
        "tanggal_akhir": tanggal_akhir,
        "tanggal_label_rekap": f"{tanggal_obj_awal.strftime('%d %B %Y')} - {tanggal_obj_akhir.strftime('%d %B %Y')}"
    })

def rekap_stok_view(request):
    tanggal_awal_str = request.GET.get("tanggal_awal") or datetime.now().strftime("%Y-%m-%d")
    tanggal_akhir_str = request.GET.get("tanggal_akhir") or datetime.now().strftime("%Y-%m-%d")
    try:
        tanggal_obj_awal = datetime.strptime(tanggal_awal_str.strip(), "%Y-%m-%d").date()
        tanggal_obj_akhir = datetime.strptime(tanggal_akhir_str.strip(), "%Y-%m-%d").date()
    except ValueError:
        tanggal_obj_awal = tanggal_obj_akhir = datetime.now().date()
    # Ambil semua produk

    produk_list = Produk.objects.all().order_by("nama_produk")
    hasil = [hitung_rekap_stok(produk, tanggal_obj_awal, tanggal_obj_akhir) for produk in produk_list]

    tanggal_label = f"{tanggal_obj_awal.strftime('%d %B %Y')} - {tanggal_obj_akhir.strftime('%d %B %Y')}"

    return render(request, "stok/rekap_stok.html", {
        "tanggal_awal": tanggal_awal_str,
        "tanggal_akhir": tanggal_akhir_str,
        "tanggal_label": tanggal_label,
        "rekap": hasil
    })

def hitung_rekap_stok(produk, tanggal_awal, tanggal_akhir, mode="kumulatif"):
    logs = LogStok.objects.filter(
        produk=produk,
        tanggal__range=[tanggal_awal, tanggal_akhir]
    ).order_by("tanggal", "id_log")

    # stok awal sebelum periode
    stok_awal_log = LogStok.objects.filter(
        produk=produk,
        tanggal__lt=tanggal_awal
    ).order_by("tanggal", "id_log").last()

    if stok_awal_log:
        stok_awal = stok_awal_log.stok_akhir
    else:
        stok_awal_log = logs.first()
        stok_awal = stok_awal_log.stok_akhir if stok_awal_log else 0

    # transaksi dalam periode
    masuk = logs.filter(jenis_perubahan="MASUK") \
                .annotate(delta=F("stok_akhir") - F("stok_awal")) \
                .aggregate(total=Sum("delta"))["total"] or 0

    keluar = logs.filter(jenis_perubahan="KELUAR") \
                 .annotate(delta=F("stok_awal") - F("stok_akhir")) \
                 .aggregate(total=Sum("delta"))["total"] or 0

    # stok akhir kumulatif
    if mode == "kumulatif":
        stok_akhir = stok_awal + masuk - keluar
    else : # snapshot
        stok_akhir_log = logs.last()
        stok_akhir = stok_akhir_log.stok_akhir if stok_akhir_log else stok_awal

    return {
        "nama": produk.nama_produk,
        "stok_awal": stok_awal,
        "masuk": masuk,
        "keluar": keluar,
        "stok_akhir": stok_akhir
    }

def export_rekap_excel(request):
    tanggal_awal = request.GET.get("tanggal_awal")
    tanggal_akhir = request.GET.get("tanggal_akhir")

    try:
        tanggal_obj_awal = datetime.strptime(tanggal_awal.strip(), "%Y-%m-%d").date()
        tanggal_obj_akhir = datetime.strptime(tanggal_akhir.strip(), "%Y-%m-%d").date()
    except:
        tanggal_obj_awal = tanggal_obj_akhir = datetime.now().date()

    produk_list = Produk.objects.all().order_by("nama_produk")
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Rekap Stok"
    
    judul = f"Rekap Perubahan Stok - Periode {tanggal_obj_awal.strftime('%d %B %Y')} - {tanggal_obj_akhir.strftime('%d %B %Y')}"
    ws.append([judul])
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=5)
    ws["A1"].font = Font(bold=True, size=12)

    ws.append(["Nama Produk", "Stok Awal", "Masuk", "Keluar", "Stok Akhir"])
    for cell in ws[2]:
        cell.font = Font(bold=True)

    for produk in produk_list:
        logs = LogStok.objects.filter(produk=produk, tanggal__range=[tanggal_obj_awal, tanggal_obj_akhir])
        stok_awal = logs.aggregate(sa=Min("stok_awal"))["sa"] or 0
        stok_akhir = logs.aggregate(se=Max("stok_akhir"))["se"] or 0
        masuk = logs.filter(jenis_perubahan__iexact="MASUK").aggregate(total=Sum("stok_akhir") - Sum("stok_awal"))["total"] or 0
        keluar = logs.filter(jenis_perubahan__iexact="KELUAR").aggregate(total=Sum("stok_awal") - Sum("stok_akhir"))["total"] or 0
        
        ws.append([produk.nama_produk, stok_awal, masuk, keluar, stok_akhir])

    response = HttpResponse(content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    filename = f"Rekap Perubahan Stok - Periode {tanggal_obj_awal.strftime('%d %B %Y')} - {tanggal_obj_akhir.strftime('%d %B %Y')}.xlsx"
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    wb.save(response)
    return response