from django.shortcuts import render
from django.contrib import messages
from datetime import datetime, date, timedelta
from pos_pintar.services.stok_services import generate_kartu_stok, get_daftar_nama_barang, get_produk_id_by_nama, get_stok_akhir_semua_produk, cek_log_harian, export_kartu_stok_excel
from pos_pintar.models.produk import Produk
from django.db.models import Sum, Min, Max, F
from pos_pintar.models.log import LogStok
import openpyxl # type: ignore
from openpyxl.styles import Font # type: ignore
from django.http import HttpResponse
from django.utils.translation import gettext_lazy as _

def kartu_stok_view(request):
    daftar_nama_barang = get_daftar_nama_barang()
    tahun_sekarang = date.today().year
    daftar_tahun = list(range(tahun_sekarang - 3, tahun_sekarang + 4)) # fleksibel
    nama_bulan_map = {
        1: "Januari", 2: "Februari", 3: "Maret", 4: "April",
        5: "Mei", 6: "Juni", 7: "Juli", 8: "Agustus",
        9: "September", 10: "Oktober", 11: "November", 12: "Desember"
    }
    daftar_bulan = [(i, nama_bulan_map[i]) for i in range(1, 13)]

    kartu = []
    total_masuk = 0
    total_keluar = 0
    total_akhir = 0
    nama_barang = ""
    bulan = None
    tahun = None
    bulan_nama = ""

    if request.method == "POST":
        # tombol mana?
        is_export = "export_excel" in request.POST
        is_tampilkan = "tampilkan" in request.POST

        # ambil bulan/tahun dengan aman
        bulan_str = request.POST.get("bulan")
        tahun_str = request.POST.get("tahun")

        if not bulan_str or not tahun_str:
            messages.warning(request, _("Bulan dan tahun wajib diisi."))
        else:
            try:
                bulan = int(bulan_str)
                tahun = int(tahun_str)
                bulan_nama = nama_bulan_map.get(bulan, str(bulan))
            except ValueError:
                messages.warning(request, _("Format bulan/tahun tidak valid."))

            if is_export and bulan and tahun:
                return export_kartu_stok_excel(bulan, tahun)

            if is_tampilkan and bulan and tahun:
                nama_barang = request.POST.get("nama_barang")
                if not nama_barang:
                    messages.warning(request, _("Barang harus dipilih untuk menampilkan kartu stok."))
                else:
                    produk_id = get_produk_id_by_nama(nama_barang)
                    if produk_id:
                        hasil = generate_kartu_stok(produk_id, bulan, tahun)
                        kartu = hasil["kartu"]
                        total_masuk = hasil["total_masuk"]
                        total_keluar = hasil["total_keluar"]
                        total_akhir = hasil["total_akhir"]
                    else:
                        messages.warning(request, _("Produk tidak ditemukan."))

    return render(request, "stok/kartu_stok.html", {
        "daftar_nama_barang": daftar_nama_barang,
        "daftar_bulan": daftar_bulan,
        "daftar_tahun": daftar_tahun,
        "kartu": kartu,
        "total_masuk": total_masuk,
        "total_keluar": total_keluar,
        "total_akhir": total_akhir,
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

    # Hitung overview
    jumlah_produk = len(ringkasan)
    total_stok_akhir = sum(item["stok"] for item in ringkasan)

    return render(request, "stok/ringkasan_stok.html", {
        "tanggal": tanggal,
        "tanggal_label": tanggal_label,
        "ringkasan": ringkasan,
        "jumlah_produk": jumlah_produk,
        "total_stok_akhir": total_stok_akhir,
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
        nama_produk = _("(Produk tidak ditemukan)")

    # Tambahkan prev/next
    prev_date = (tanggal_obj - timedelta(days=1)).strftime("%Y-%m-%d")
    next_date = (tanggal_obj + timedelta(days=1)).strftime("%Y-%m-%d")

    return render(request, "stok/log_harian.html", {
        "produk_id": produk_id,
        "nama_produk": nama_produk,
        "tanggal": tanggal_obj,
        "logs": logs,
        "prev_date": prev_date,
        "next_date": next_date,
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

    # Ringkasan total
    jumlah_produk = len(hasil)
    total_awal = sum(item["stok_awal"] for item in hasil)
    total_masuk = sum(item["masuk"] for item in hasil)
    total_keluar = sum(item["keluar"] for item in hasil)
    total_akhir = sum(item["stok_akhir"] for item in hasil)

    tanggal_label = f"{tanggal_obj_awal.strftime('%d %B %Y')} - {tanggal_obj_akhir.strftime('%d %B %Y')}"

    return render(request, "stok/rekap_stok.html", {
        "tanggal_awal": tanggal_awal_str,
        "tanggal_akhir": tanggal_akhir_str,
        "tanggal_label": tanggal_label,
        "rekap": hasil,
        "jumlah_produk": jumlah_produk,
        "total_awal": total_awal,
        "total_masuk": total_masuk,
        "total_keluar": total_keluar,
        "total_akhir": total_akhir,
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
        #stok_awal_log = logs.first()
        stok_awal = 0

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

    # hitung ringkasan total
    hasil = []
    for produk in produk_list:
        logs = LogStok.objects.filter(produk=produk, tanggal__range=[tanggal_obj_awal, tanggal_obj_akhir])
        stok_awal = logs.aggregate(sa=Min("stok_awal"))["sa"] or 0
        stok_akhir = logs.aggregate(se=Max("stok_akhir"))["se"] or 0
        masuk = logs.filter(jenis_perubahan__iexact="MASUK").aggregate(
            total=Sum(F("stok_akhir") - F("stok_awal"))
        )["total"] or 0
        keluar = logs.filter(jenis_perubahan__iexact="KELUAR").aggregate(
            total=Sum(F("stok_awal") - F("stok_akhir"))
        )["total"] or 0
        hasil.append({"nama": produk.nama_produk, "stok_awal": stok_awal, "masuk": masuk, "keluar": keluar, "stok_akhir": stok_akhir})

    jumlah_produk = len(hasil)
    total_awal = sum(item["stok_awal"] for item in hasil)
    total_masuk = sum(item["masuk"] for item in hasil)
    total_keluar = sum(item["keluar"] for item in hasil)
    total_akhir = sum(item["stok_akhir"] for item in hasil)

    # tulis ringkasan di atas tabel
    ws.append([])
    ws.append([
        f"Total Product: {jumlah_produk}",
        f"Initial Stock: {total_awal}",
        f"Enter: {total_masuk}",
        f"Exit: {total_keluar}",
        f"Ending Stock: {total_akhir}"
    ])
    for cell in ws[3]:
        cell.font = Font(bold=True)

    ws.append([])

    # tulis header tabel
    ws.append(["Nama Produk", "Stok Awal", "Masuk", "Keluar", "Stok Akhir"])
    for cell in ws[5]:
        cell.font = Font(bold=True)

    # isi tabel detail
    for item in hasil:
        ws.append([item["nama"], item["stok_awal"], item["masuk"], item["keluar"], item["stok_akhir"]])

    response = HttpResponse(content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    filename = f"Rekap Perubahan Stok - Periode {tanggal_obj_awal.strftime('%d %B %Y')} - {tanggal_obj_akhir.strftime('%d %B %Y')}.xlsx"
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    wb.save(response)
    return response
