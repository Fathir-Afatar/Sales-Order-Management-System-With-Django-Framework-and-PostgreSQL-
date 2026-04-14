from django.shortcuts import render, redirect
from django.contrib import messages
from datetime import date, datetime
from dateutil.relativedelta import relativedelta
from pos_pintar.services import pembelian_services
from pos_pintar.models import Produk, Supplier
from pos_pintar.models import TransaksiPembelian, Produk, Supplier
from django.db.models import Sum
from django.utils.translation import gettext_lazy as _

def pembelian_form(request):
    produk_list = Produk.objects.all()
    supplier_list = Supplier.objects.all()

    if request.method == "POST":
        supplier_id = request.POST.get("supplier_id")
        daftar_barang = []
        subtotal = 0.0

        for kode_produk in request.POST.getlist("kode_produk"):
            qty = int(request.POST.get(f"qty_{kode_produk}", 0))
            harga_beli = float(request.POST.get(f"harga_beli_{kode_produk}", 0))
            if qty > 0 and harga_beli > 0:
                total_item = qty * harga_beli
                subtotal += total_item
                produk = Produk.objects.filter(kode_produk=kode_produk).first()
                daftar_barang.append({
                    "kode_produk": kode_produk,
                    "nama_produk": produk.nama_produk if produk else "-",
                    "qty": qty,
                    "harga_beli": harga_beli,
                    "subtotal": total_item
                })
        # Ambil diskon persen dari form
        diskon_persen = float(request.POST.get("diskon_persen", 0))
        if diskon_persen < 0:
            diskon_persen = 0
        elif diskon_persen > 100:
            diskon_persen = 100
        nominal_diskon = subtotal * diskon_persen / 100
        total_akhir = subtotal - nominal_diskon

        supplier = Supplier.objects.filter(id_supplier=supplier_id).first()
        nama_supplier = (
            getattr(supplier, "nama_supplier", None)
            or getattr(supplier, "nama", None)
            or "-"
        )

        try:
            pembelian_services.tambah_pembelian(
                supplier_id,
                daftar_barang,
                subtotal=subtotal,
                diskon_persen=diskon_persen,
                nominal_diskon=nominal_diskon,
                total_akhir=total_akhir,
                nama_supplier=nama_supplier)
            messages.success(request, _("Pembelian berhasil disimpan."))
            return redirect("pembelian_list")
        except Exception as e:
            messages.error(request, _("Gagal menyimpan pembelian: %(error)s") % {"error": e})

    return render(request, "pembelian/form.html", {
        "produk_list": produk_list,
        "supplier_list": supplier_list
    })

def pembelian_konfirmasi(request):
    if request.method == "POST":
        supplier_id = request.POST.get("supplier_id")
        produk_terpilih = []

        for kode_produk in request.POST.getlist("kode_produk"):
            qty = int(request.POST.get(f"qty_{kode_produk}", 0))
            harga_beli = float(request.POST.get(f"harga_beli_{kode_produk}", 0))
            if qty > 0 and harga_beli > 0:
                produk_terpilih.append({
                    "kode_produk": kode_produk,
                    "qty": qty,
                    "harga_beli": harga_beli
                })

        if not produk_terpilih:
            messages.warning(request, _("Tidak ada produk yang dipilih."))
            return redirect("pembelian_form")

        supplier = Supplier.objects.filter(id_supplier=supplier_id).first()
        total_harga = sum(p["qty"] * p["harga_beli"] for p in produk_terpilih)

        return render(request, "pembelian/konfirmasi.html", {
            "supplier": supplier,
            "produk_terpilih": produk_terpilih,
            "total_harga": total_harga
        })
    
def pembelian_simpan(request):
    if request.method == "POST":
        supplier_id = request.POST.get("supplier_id")
        produk_terpilih = []

        for kode_produk in request.POST.getlist("kode_produk"):
            qty = int(request.POST.get(f"qty_{kode_produk}", 0))
            harga_beli = float(request.POST.get(f"harga_beli_{kode_produk}", 0))
            if qty > 0 and harga_beli > 0:
                produk_terpilih.append({
                    "kode_produk": kode_produk,
                    "qty": qty,
                    "harga_beli": harga_beli
                })

        supplier = Supplier.objects.filter(id_supplier=supplier_id).first()
        nama_supplier = supplier.nama if supplier else "-"

        try:
            pembelian_services.tambah_pembelian(
                supplier_id,
                produk_terpilih,
                subtotal=sum(p["qty"] * p["harga_beli"] for p in produk_terpilih),
                diskon_persen=0,
                nominal_diskon=0,
                total_akhir=sum(p["qty"] * p["harga_beli"] for p in produk_terpilih),
                nama_supplier=nama_supplier   # <-- kirim ke service
            )
            messages.success(request, _("Pembelian berhasil disimpan."))

        except Exception as e:
            messages.error(request, _("Gagal menyimpan pembelian: %(error)s") % {"error": e})
        return redirect("pembelian_list")

MONTH_ID = ["Januari","Februari","Maret","April","Mei","Juni","Juli","Agustus","September","Oktober","November","Desember"]

def pembelian_list(request):
    bulan_str = request.GET.get("bulan")
    if not bulan_str:
        today = date.today()
        bulan_str = f"{today.year}-{today.month:02d}"

    year, month = map(int, bulan_str.split("-"))
    current_date = datetime(year, month, 1)

    prev_date = current_date - relativedelta(months=1)
    next_date = current_date + relativedelta(months=1)

    histori = pembelian_services.get_histori_pembelian(bulan_str)

    # Hitung jumlah transaksi dan total pembelian
    jumlah_transaksi = histori.count()
    total_pembelian = histori.aggregate(total=Sum("total_harga"))["total"] or 0

    context = {
        "pembelian_list": histori,
        "bulan": bulan_str,
        "prev_bulan": prev_date.strftime("%Y-%m"),
        "next_bulan": next_date.strftime("%Y-%m"),
        "prev_label": f"{MONTH_ID[prev_date.month-1]} {prev_date.year}",
        "next_label": f"{MONTH_ID[next_date.month-1]} {next_date.year}",
        "current_label": f"{MONTH_ID[current_date.month-1]} {current_date.year}",
        "jumlah_transaksi": jumlah_transaksi,
        "total_pembelian": total_pembelian,
    }
    return render(request, "pembelian/list.html", context)


def bersihkan_rupiah(rp_string):
    try:
        angka = rp_string.replace("Rp", "").replace(",", "").strip()
        return float(angka)
    except:
        return 0.0

def pembelian_koreksi(request, pembelian_id):
    pembelian = pembelian_services.get_pembelian_untuk_koreksi(pembelian_id)
    if not pembelian["detail"]:
        messages.warning(request, _("Detail transaksi tidak ditemukan."))
        return redirect("pembelian_list")

    if request.method == "POST":
        hasil_koreksi = []
        for item in pembelian["detail"]:
            kode = item["kode_produk"]
            qty = int(request.POST.get(f"qty_{kode}", 0))
            harga = float(request.POST.get(f"harga_beli_{kode}", 0))
            if qty > 0:
                hasil_koreksi.append({
                    "kode_produk": kode,
                    "qty": qty,
                    "harga_beli": harga
                })

        if not hasil_koreksi:
            messages.warning(request, _("Semua jumlah produk nol. Koreksi tidak disimpan."))
            return redirect("pembelian_koreksi", pembelian_id=pembelian_id)

        try:
            pembelian_services.update_pembelian(pembelian_id, hasil_koreksi)
            messages.success(request, _("Koreksi berhasil disimpan."))
            return redirect("pembelian_list")
        except Exception as e:
            messages.error(request, _("Gagal menyimpan koreksi: %(error)s") % {"error": e})

    return render(request, "pembelian/koreksi.html", {
        "pembelian_id": pembelian_id,
        "header": pembelian["header"],
        "detail": pembelian["detail"]
    })

def pembelian_detail(request, pembelian_id):
    pembelian = TransaksiPembelian.objects.select_related("supplier").filter(id_pembelian=pembelian_id).first()
    detail = pembelian_services.get_detail_pembelian(pembelian_id)
    subtotal = pembelian.subtotal or 0
    diskon_persen = pembelian.diskon_persen or 0
    nominal_diskon = pembelian.nominal_diskon or 0
    total_harga = pembelian.total_harga or subtotal
    
    return render(request, "pembelian/detail.html", {
        "header": pembelian,
        "detail": detail,
        "subtotal": subtotal,
        "diskon_persen": diskon_persen,
        "nominal_diskon": nominal_diskon,
        "total_harga": total_harga
    })

def pembelian_flat_nota(request, pembelian_id):
    pembelian = TransaksiPembelian.objects.get(id_pembelian=pembelian_id)
    rows = pembelian_services.generate_flat_nota_pembelian(pembelian_id)
    return render(request, "pembelian/flat_nota.html", {
        "header": pembelian,
        "rows": rows
    })
