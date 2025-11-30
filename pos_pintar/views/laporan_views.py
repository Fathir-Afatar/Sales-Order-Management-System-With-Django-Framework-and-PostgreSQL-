from django.shortcuts import render
from pos_pintar.services.laporan_services import get_ringkasan_laporan, get_histori_transaksi, get_nama_supplier, get_ringkasan_member, get_ringkasan_harian_penjualan
from datetime import datetime, date
import calendar
from pos_pintar.models.master import Supplier
from pos_pintar.models.transaksi import TransaksiPenjualan, DetailPenjualan, TransaksiPembelian
from pos_pintar.models.produk import Produk
from django.http import Http404
import openpyxl # type: ignore
from openpyxl.styles import Font # type: ignore
from django.http import HttpResponse
from dateutil.parser import parse
from django.db.models import Sum, Count


def laporan_view(request):
    tab = request.GET.get("tab", "ringkasan")
    subtab = request.GET.get("subtab", "ringkasan")
    tanggal_awal = parse_tanggal(request.GET.get("tanggal_awal"))
    tanggal_akhir = parse_tanggal(request.GET.get("tanggal_akhir"))
    
    if not tanggal_awal or not tanggal_akhir:
        today = datetime.today().date()
        tanggal_awal = tanggal_akhir = today

    TAB_HANDLERS = {
        "ringkasan": lambda t1, t2: {"ringkasan": get_ringkasan_laporan(t1, t2)},
        "penjualan": lambda t1, t2: get_penjualan_subtab(t1, t2, request.GET.get("subtab", "ringkasan")),
        "pengeluaran": lambda t1, t2: {"histori_pengeluaran": get_histori_transaksi("pengeluaran", t1, t2)},
        "member": lambda t1, t2: {"ringkasan_member": get_ringkasan_member(t1, t2)},
        "pembelian": lambda t1, t2: pembelian_handler(t1,t2)
        # Tambah tab baru disini
    }
    bulan_param = request.GET.get("bulan")
    if bulan_param:
        tahun, bulan = map(int, bulan_param.split("-"))
        tanggal_awal = date(tahun, bulan, 1)
        tanggal_akhir = tanggal_awal.replace(day=calendar.monthrange(tahun, bulan)[1])

    context = {
        "tab": tab,
        "subtab": subtab,
        "tanggal_awal": tanggal_awal,
        "tanggal_akhir": tanggal_akhir,
        "bulan": bulan_param,
    }
    
    if tab in TAB_HANDLERS:
        context.update(TAB_HANDLERS[tab](tanggal_awal, tanggal_akhir))
    print(tanggal_awal, tanggal_akhir)
    print(get_histori_transaksi("penjualan", tanggal_awal, tanggal_akhir))
    return render(request, "laporan/laporan_panel.html", context)

def pembelian_handler(t1, t2):
    supplier_map = {
        s.id_supplier: s.nama_supplier
        for s in Supplier.objects.all()
    }
    histori = TransaksiPembelian.objects.filter(
        tanggal__range=[t1, t2]
    ).values("supplier_id").annotate(
        total_harga_sum=Sum("total_harga"),
        frekuensi=Count("id_pembelian")
    ).order_by("supplier_id")

    hasil = []
    for row in histori:
        hasil.append({
            "supplier_id": row["supplier_id"],
            "supplier_nama": supplier_map.get(row["supplier_id"], f"ID {row['supplier_id']}"),
            "frekuensi": row["frekuensi"],
            "total_harga": row["total_harga_sum"],
        })
    return {"histori_pembelian": hasil}

def parse_tanggal(tanggal_str):
    try:
        return datetime.strptime(tanggal_str, "%Y-%m-%d").date()
    except (ValueError, TypeError):
        return None
    
def detail_penjualan(request, id_transaksi):
    try:
        detail = get_ringkasan_laporan(id_transaksi, "penjualan")
    except TransaksiPenjualan.DoesNotExist:
        raise Http404("Transaksi tidak ditemukan")
    return render(request, "laporan/detail_penjualan.html", {"detail": detail})

def get_penjualan_subtab(t1, t2, subtab):
    if subtab == "ringkasan":
        ringkasan_harian = get_ringkasan_harian_penjualan(t1, t2)

        total_penjualan = sum(row["total_harian"] for row in ringkasan_harian)
        total_transaksi = sum(row["jumlah_transaksi"] for row in ringkasan_harian)
        total_laba = sum(row["laba_harian"] for row in ringkasan_harian)
        jumlah_hari = len(ringkasan_harian)
        return {
            "ringkasan_harian": ringkasan_harian,
            "total_penjualan": total_penjualan,
            "total_transaksi": total_transaksi,
            "total_laba": total_laba,
            "jumlah_hari": jumlah_hari,
        }
    elif subtab == "produk":
        return {
            "produk_terjual": get_ringkasan_produk_terjual(t1, t2)
        }
    elif subtab == "member":
        return {
            "ringkasan_member": get_ringkasan_member_penjualan(t1, t2)
        }
    return {}

def get_ringkasan_produk_terjual(tanggal_awal, tanggal_akhir):
    transaksi = get_histori_transaksi("penjualan", tanggal_awal, tanggal_akhir)
    produk_summary = {}

    for trx in transaksi:
        for item in trx.get("detail", []):
            produk_id = item.get("produk_id")
            nama = item["nama_produk"]
            jumlah = item["jumlah"]
            total = item["subtotal"]

            if produk_id not in produk_summary:
                try:
                    produk_obj = Produk.objects.get(id_produk=produk_id)
                    harga_beli = produk_obj.harga_beli or 0
                except Produk.DoesNotExist:
                    harga_beli = 0

                produk_summary[produk_id] = {
                    "nama_produk": nama,
                    "jumlah": 0,
                    "total": 0,
                    "harga_beli": harga_beli,
                    "laba": 0,
                }
            produk_summary[produk_id]["jumlah"] += jumlah
            produk_summary[produk_id]["total"] += total
            produk_summary[produk_id]["laba"] += total - (jumlah * produk_summary[produk_id]["harga_beli"])
        
    return list(produk_summary.values())

def get_ringkasan_member_penjualan(tanggal_awal, tanggal_akhir):
    transaksi = TransaksiPenjualan.objects.filter(
        tanggal__range=[tanggal_awal, tanggal_akhir]
    ).select_related("kode_member")

    ringkasan = {}

    for trx in transaksi:
        member_obj = trx.kode_member
        member_nama = member_obj.nama if member_obj else "Umum"
        tipe = member_obj.tipe if member_obj else "-"
        ranting =  member_obj.ranting if member_obj else "-"

        if member_nama not in ringkasan: 
            ringkasan[member_nama] = {
            "nama": member_nama,
            "tipe": tipe,
            "ranting": ranting,
            "total_belanja": 0,
            "frekuensi": 0,
            "kontribusi": 0,
            }
        ringkasan[member_nama]["total_belanja"] += trx.total_harga
        ringkasan[member_nama]["frekuensi"] += 1

        # Hitung laba dari detail
        detail_items = DetailPenjualan.objects.filter(transaksi=trx)
        for item in detail_items:
            try:
                produk = Produk.objects.get(id_produk=item.produk_id)
                harga_beli = produk.harga_beli or 0
            except Produk.DoesNotExist:
                harga_beli = 0
            laba = item.subtotal - (item.jumlah * harga_beli)
            ringkasan[member_nama]["kontribusi"] += laba
    return sorted(ringkasan.values(), key=lambda x: x["total_belanja"], reverse=True) 

def export_laporan_member_excel(request):
    t1 = request.GET.get("tanggal_awal")
    t2 = request.GET.get("tanggal_akhir")
    tanggal_awal = parse(t1)
    tanggal_akhir = parse(t2)

    data = get_ringkasan_member_penjualan(tanggal_awal, tanggal_akhir)

    bulan_tahun = tanggal_awal.strftime("%B %Y")
    judul = f"Laporan Penjualan Member ({bulan_tahun})"

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = f"Member_{tanggal_awal.strftime('%b_%Y')}"
    ws.merge_cells("A1:F1")
    ws["A1"] = judul
    ws["A1"].font = Font(size=14, bold=True)
    # Judul Besar

    headers = ["Nama", "Tipe Member", "Ranting", "Total Belanja", "Kontribusi", "Frekuensi"]
    ws.append(headers)
    for col_num, header in enumerate(headers):
        ws.cell(row=2, column=col_num + 1, value=header)

    # isi data, Data mulai bars ke-3    
    for row_num, row in enumerate(data, start=3):
        ws.cell(row=row_num, column=1, value=row["nama"])
        ws.cell(row=row_num, column=2, value=row["tipe"])
        ws.cell(row=row_num, column=3, value=row["ranting"])
        ws.cell(row=row_num, column=4, value=int(row["total_belanja"]))
        ws.cell(row=row_num, column=5, value=int(row["kontribusi"]))
        ws.cell(row=row_num, column=6, value=row["frekuensi"])

    # Format angka jadi ribuan
    for row in ws.iter_rows(min_row=3, min_col=4, max_col=5):
        for cell in row:
            cell.number_format = '#,##0'
    # response
    response = HttpResponse(content_type="application/vnd.openxmlformat-officedocument.spreadsheetml.sheet")
    filename = f"laporan_member_{tanggal_awal.strftime('%Y_%m')}.xlsx"
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    wb.save(response)
    return response