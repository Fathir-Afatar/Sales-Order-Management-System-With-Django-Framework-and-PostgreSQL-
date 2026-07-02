from django.shortcuts import render, redirect, get_object_or_404
from pos_pintar.models.transaksi import TransaksiPenjualan, DetailPenjualan
from pos_pintar.models.master import Member
from .penjualan_views import generate_flat_rows
from django.utils import timezone
from django.db.models import Count, Sum, Case, When, F, ExpressionWrapper, DecimalField, FloatField
from django.urls import reverse
from datetime import timedelta
import json
from django.utils.translation import gettext_lazy as _
from django.db.models import Case, When, Value
from django.db.models.functions import Coalesce
from django.contrib.auth.decorators import login_required

@login_required
def form_penjualan(request):
    query_id_manual = request.GET.get("id_transaksi_manual")
    query_id_dropdown = request.GET.get("id_transaksi_dropdown")

    # Bersihkan nilai "None" atau kosong
    if query_id_manual in [None, "", "None"]:
        query_id_manual = None
    if query_id_dropdown in [None, "", "None"]:
        query_id_dropdown = None
    
    # Ambil salah satu yang terisi
    query_id = query_id_manual or query_id_dropdown

    penjualan_list = TransaksiPenjualan.objects.none()
    if query_id and str(query_id).isdigit():
        penjualan_list = TransaksiPenjualan.objects.filter(id_transaksi=int(query_id))

    transaksi_terbaru = TransaksiPenjualan.objects.filter(status__in=["DRAFT", "SELESAI"]).order_by('-id_transaksi')[:50] # ambil 50 transaksi terakhir, selain status VOID

    selected_ids = request.session.get("selected_ids", [])
    selected_ids = [int(x) for x in selected_ids if str(x).isdigit()]
    produk_rows, hpp_rows = [], []

    mode = None

    if request.method == "POST":
        if "reset" in request.POST:
            request.session["selected_ids"] = []
            return redirect(request.path)
        
        elif "generate" in request.POST:
            mode = request.POST.get("generate")
            for tid in selected_ids:
                transaksi = TransaksiPenjualan.objects.filter(id_transaksi=tid).first()
                if not transaksi:
                    continue
                detail_list = DetailPenjualan.objects.filter(transaksi=transaksi)
                member = transaksi.kode_member

                if mode == "default":
                    flat_rows = generate_flat_rows(transaksi, detail_list)
                    produk_rows += flat_rows["produk"]
                    hpp_rows += flat_rows["hpp"]

                elif mode == "excel":
                    produk_rows = []
                    for tid in selected_ids:
                        transaksi = TransaksiPenjualan.objects.filter(id_transaksi=tid).first()
                        if not transaksi:
                            continue
                        detail_list = DetailPenjualan.objects.filter(transaksi=transaksi)
                        member = transaksi.kode_member

                        for d in detail_list:
                            if d.produk:
                                hpp = int(d.jumlah * d.produk.harga_beli)
                                kelompok = d.produk.kategori_produk
                                barang = d.nama_produk
                            elif d.paket:
                                # gunakan properti dari Paket
                                hpp = int(d.jumlah * d.paket.total_harga_beli)
                                kelompok = "Paket"
                                barang = d.paket.nama_paket
                            else:
                                hpp = 0
                                kelompok = None
                                barang = "Tidak diketahui"

                            produk_rows.append({
                                "tanggal": transaksi.tanggal.strftime("%Y-%m-%d"),
                                "empty": "",
                                "no_anggota": member.kode_member if member else None,
                                "nama": transaksi.nama_member,
                                "influencer": member.influencer.nama if member and member.influencer else None,
                                "ranting": getattr(member, "ranting", None),
                                "alamat": getattr(member, "alamat", None),
                                "no_hp": getattr(member, "no_hp", None),
                                "status": getattr(member, "tipe", None),
                                "kelompok": kelompok,
                                "barang": barang,
                                "hpp": hpp,
                                "qty": d.jumlah,
                                "jumlah": int(d.subtotal),
                                "laba": int(d.subtotal) - hpp
                            })
                        if transaksi.ongkos_kirim and transaksi.ongkos_kirim > 0:
                            produk_rows.append({
                                "tanggal": transaksi.tanggal.strftime("%Y-%m-%d"),
                                "empty": "",
                                "no_anggota": member.kode_member if member else None,
                                "nama": transaksi.nama_member,
                                "barang": "Ongkir",
                                "hpp": "",
                                "qty": 1,
                                "jumlah": int(transaksi.ongkos_kirim),
                                "laba": ""
                            })
                        if transaksi.voucher and transaksi.voucher > 0:
                            produk_rows.append({
                                "tanggal": transaksi.tanggal.strftime("%Y-%m-%d"),
                                "empty": "",
                                "no_anggota": member.kode_member if member else None,
                                "nama": transaksi.nama_member,
                                "barang": "Voucher",
                                "hpp": "",
                                "qty": 1,
                                "jumlah": int(-transaksi.voucher),
                                "laba": ""
                            })
                    hpp_rows = []

        elif "add" in request.POST:
            new_ids = request.POST.getlist("penjualan_id")
            new_ids = [int(x) for x in new_ids if str(x).isdigit()]
            for nid in new_ids:
                if nid not in selected_ids:
                    selected_ids.append(nid)
                    
            request.session["selected_ids"] = selected_ids
            return redirect(request.path)

    # preserve order sesuai selected_ids
    preserved = Case(*[When(id_transaksi=pk, then=pos) for pos, pk in enumerate(selected_ids)])
    selected_transaksi = (TransaksiPenjualan.objects.filter(id_transaksi__in=selected_ids).order_by(preserved))

    jumlah_terpilih = selected_transaksi.count()

    return render(request, "form/form_penjualan.html", {
        "penjualan_list": penjualan_list,
        "produk_rows": produk_rows,
        "hpp_rows": hpp_rows,
        "selected_transaksi": selected_transaksi,
        "jumlah_terpilih": jumlah_terpilih,
        "query_id_manual": query_id_manual,
        "query_id_dropdown": query_id_dropdown,
        "query_id": query_id,
        "transaksi_terbaru": transaksi_terbaru,
        "mode": mode,
    })

@login_required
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

    qs = TransaksiPenjualan.objects.filter(tanggal__date=tanggal).order_by("-id_transaksi")

    if status_filter:
        qs = qs.filter(status=status_filter)

    qs = qs.annotate(
        total_asli=F("total_harga"),
        total_final=ExpressionWrapper(F("total_harga") - F("voucher"), output_field=DecimalField())
    )
    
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

def update_transaksi(request, pk):
    trx = get_object_or_404(TransaksiPenjualan, pk=pk)

    # Jika sudah selesai, langsung tolak update
    if trx.status == "SELESAI":
        # Bisa redirect dengan pesan atau abaikan update
        tanggal = request.GET.get("tanggal")
        return redirect(f"{reverse('status_transaksi')}?tanggal={tanggal}")

    if request.method == "POST":
        metode_bayar = request.POST.get("metode_bayar")
        voucher = request.POST.get("voucher")

        trx.metode_bayar = metode_bayar
        trx.voucher = float(voucher) if voucher else None
        trx.save()

        tanggal = request.GET.get("tanggal")
        return redirect(f"{reverse('status_transaksi')}?tanggal={tanggal}")
    
def tandai_selesai(request, pk):
    trx = get_object_or_404(TransaksiPenjualan, pk=pk)
    trx.status = "SELESAI"
    trx.tanggal_aksi = timezone.now() # simpan waktu aksi

    trx.save()

    tanggal = request.GET.get("tanggal")
    if tanggal:
        return redirect(f"{reverse('status_transaksi')}?tanggal={tanggal}")
    return redirect("status_transaksi")

@login_required
def laporan_transaksi(request):
    # ambil parameter tanggal atau bulan
    tanggal_str = request.GET.get("tanggal")
    bulan_str = request.GET.get("bulan")

    qs = TransaksiPenjualan.objects.all().order_by("-id_transaksi")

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

    qs = qs.annotate(
        total_asli=F("total_harga"),
        total_final=ExpressionWrapper(F("total_harga") - F("voucher"), output_field=DecimalField()))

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
            "selisih_hari": selisih_hari,
            "total_final": trx.total_final
        })

    rekap = (qs.order_by()
             .values("status")
             .annotate(
                 jumlah=Count("id_transaksi"),
                 total=Coalesce(Sum("total_final"), Value(0, output_field=DecimalField()))
             )
    )
    total_jumlah = sum(r["jumlah"] for r in rekap)
    total_harga = sum(r["total"] for r in rekap)

    chart_labels = [r["status"] for r in rekap]
    chart_values = [r["jumlah"] for r in rekap]

    rekap_bayar = (
        qs.order_by()
        .values("metode_bayar")
        .annotate(
            jumlah=Count("id_transaksi"),
            total=Coalesce(Sum("total_final"), Value(0, output_field=DecimalField())),
            total_voucher=Coalesce(Sum("voucher"), Value(0, output_field=FloatField()))
        )
    )

    chart_bayar_labels = [r["metode_bayar"] or "-" for r in rekap_bayar]
    chart_bayar_values = [r["jumlah"] for r in rekap_bayar]


    total_bayar_jumlah = sum(r["jumlah"] for r in rekap_bayar)
    total_bayar_total = sum(r["total"] for r in rekap_bayar)
    total_bayar_voucher = sum(r["total_voucher"] or 0 for r in rekap_bayar)

    context = {
        "transaksi": qs,
        "rekap": rekap,
        "rekap_bayar": rekap_bayar,
        "chart_labels_json": json.dumps(chart_labels),
        "chart_values_json": json.dumps(chart_values),
        "chart_bayar_labels_json": json.dumps(chart_bayar_labels),
        "chart_bayar_values_json": json.dumps(chart_bayar_values),
        "tanggal_str": tanggal_str,
        "laporan": laporan,
        "bulan_str": bulan_str,
        "total_jumlah": total_jumlah,
        "total_harga": total_harga,
        "total_bayar_jumlah": total_bayar_jumlah,
        "total_bayar_total": total_bayar_total,
        "total_bayar_voucher": total_bayar_voucher,
    }
    return render(request, "form/laporan_transaksi.html", context)