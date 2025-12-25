from django.shortcuts import render, redirect, get_object_or_404
from pos_pintar.models.transaksi import TransaksiPenjualan, DetailPenjualan
from .penjualan_views import generate_flat_rows
from django.utils import timezone
from django.db.models import Count, Sum
from django.urls import reverse
from datetime import timedelta

def form_penjualan(request):
    query_id = request.GET.get("id_transaksi")
    query_nama = request.GET.get("nama_member")

    penjualan_list = TransaksiPenjualan.objects.none()
    if query_id and query_id.isdigit():
        penjualan_list = TransaksiPenjualan.objects.filter(id_transaksi=int(query_id))
    elif query_nama:
        penjualan_list = TransaksiPenjualan.objects.filter(nama_member__icontains=query_nama)

    selected_ids = request.session.get("selected_ids", [])
    selected_ids = [int(x) for x in selected_ids if str(x).isdigit()]
    final_rows = []

    if request.method == "POST":
        if "reset" in request.POST:
            request.session["selected_ids"] = []
            return redirect(request.path)
        
        elif "generate" in request.POST:
            mode = request.POST.get("generate")
            rows = []
            for tid in selected_ids:
                transaksi = TransaksiPenjualan.objects.filter(id_transaksi=tid).first()
                if not transaksi:
                    continue
                detail_list = DetailPenjualan.objects.filter(transaksi=transaksi)
                member = transaksi.kode_member

                if mode == "default":
                    flat_rows = generate_flat_rows(transaksi, detail_list)
                    rows += flat_rows

                elif mode == "excel":
                    for d in detail_list:
                        rows.append({
                            "tanggal": transaksi.tanggal.strftime("%Y-%m-%d"),
                            "empty": "",
                            "no_anggota": member.kode_member if member else None,
                            "nama": transaksi.nama_member,
                            "influencer": member.influencer.nama if member and member.influencer else None,
                            "ranting": getattr(member, "ranting", None),
                            "alamat": getattr(member, "alamat", None),
                            "no_hp": getattr(member, "no_hp", None),
                            "status": getattr(member, "tipe", None),
                            "kelompok": d.produk.kategori_produk if d.produk else None,
                            "barang": d.nama_produk,
                            "hpp": int(d.harga_satuan),
                            "qty": d.jumlah,
                            "jumlah": int(d.subtotal),
                            "laba": int(d.subtotal) - int((d.produk.harga_beli * d.jumlah if d.produk else 0))
                        })
            final_rows = rows

        elif "add" in request.POST:
            new_ids = request.POST.getlist("penjualan_id")
            new_ids = [int(x) for x in new_ids if str(x).isdigit()]
            selected_ids = list(set(selected_ids + new_ids))
            request.session["selected_ids"] = selected_ids
            return redirect(request.path)

    selected_transaksi = TransaksiPenjualan.objects.filter(id_transaksi__in=selected_ids)
    jumlah_terpilih = selected_transaksi.count()

    return render(request, "form/form_penjualan.html", {
        "penjualan_list": penjualan_list,
        "final_rows": final_rows,
        "selected_transaksi": selected_transaksi,
        "jumlah_terpilih": jumlah_terpilih,
        "query_id": query_id,
        "query_nama": query_nama,
    })


def status_transaksi(request):
    tanggal_str = request.GET.get("tanggal")
    status_filter = request.GET.get("status")

    if tanggal_str:
        try:
            tanggal = timezone.datetime.strptime(tanggal_str, "%Y-%m-%d").date()
        except ValueError:
            tanggal = timezone.now().date()
    else:
        tanggal = timezone.now().date()

    qs = TransaksiPenjualan.objects.filter(tanggal__date=tanggal)

    if status_filter:
        qs = qs.filter(status=status_filter)

    prev_date = tanggal - timedelta(days=1)
    next_date = tanggal + timedelta(days=1)

    context = {
        "tanggal": tanggal,
        "transaksi": qs,
        "status_filter": status_filter,
        "prev_date": prev_date,
        "next_date": next_date,
    }
    return render(request, "form/status_transaksi.html", context)


def tandai_selesai(request, pk):
    trx = get_object_or_404(TransaksiPenjualan, pk=pk)
    trx.status = "SELESAI"
    trx.tanggal_aksi = timezone.now() # simpan waktu aksi

    trx.save()

    tanggal = request.GET.get("tanggal")
    if tanggal:
        return redirect(f"{reverse('status_transaksi')}?tanggal={tanggal}")
    return redirect("status_transaksi")

def laporan_transaksi(request):
    # ambil parameter tanggal atau bulan
    tanggal_str = request.GET.get("tanggal")
    bulan_str = request.GET.get("bulan")

    qs = TransaksiPenjualan.objects.all()

    if tanggal_str:
        try:
            tanggal = timezone.datetime.strptime(tanggal_str, "%Y-%m-%d").date()
            qs = qs.filter(tanggal__date=tanggal)
        except ValueError:
            pass

    elif bulan_str:
        try:
            bulan = timezone.datetime.strptime(bulan_str, "%Y-%m").date()
            qs = qs.filter(tanggal__year=bulan.year, tanggal__month=bulan.month)
        except ValueError:
            pass

    # Rekap per status

    laporan = []
    for trx in qs:
        print(trx.id_transaksi, trx.tanggal, trx.tanggal_aksi)
        selisih_hari = None
        
        if trx.tanggal and trx.tanggal_aksi:
            # bandingkan hanya tanggal (tanpa jam)
            tgl_transaksi = trx.tanggal.date()
            tgl_aksi = trx.tanggal_aksi.date()
            selisih_hari = (tgl_aksi - tgl_transaksi).days

        laporan.append({
            "obj": trx,
            "selisih_hari": selisih_hari
        })

    rekap = qs.values("status").annotate(
        jumlah=Count("id_transaksi"),
        total=Sum("total_harga")
    )
    chart_labels = [r["status"] for r in rekap]
    chart_values = [r["jumlah"] for r in rekap]

    context = {
        "transaksi": qs,
        "rekap": rekap,
        "chart_labels": chart_labels,
        "chart_values": chart_values,
        "tanggal_str": tanggal_str,
        "laporan": laporan,
        "bulan_str": bulan_str,
    }
    return render(request, "form/laporan_transaksi.html", context)