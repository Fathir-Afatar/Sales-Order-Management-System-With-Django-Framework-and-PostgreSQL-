# Standard library
import json
from datetime import timedelta

# Django
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.db.models import (Count, Sum, Case, When, F, ExpressionWrapper, 
                              DecimalField, FloatField)
from django.urls import reverse
from django.utils.translation import gettext_lazy as _
from django.db.models import Case, When, Value
from django.db.models.functions import Coalesce
from django.contrib.auth.decorators import login_required

# Local application
from pos_pintar.views import penjualan_views
from pos_pintar.models.transaksi import TransaksiPenjualan, DetailPenjualan


@login_required
def form_penjualan(request):
    """
    Render the sales form view.

    This view allows users to select and manage sales transactions
    for reporting puposes. It supports manual or dropdown transaction
    ID queries, session-based selection of multiple transactions, and
    generation of product and HPP rows in either default or Excel mode.

    POST actions:
        - "reset": Clear selected transaction IDs from session.
        - "generate": Build product/HPP rows based on selected transactions.
            * mode="default": Use flat row generator.
            * mode="excel": Build detailed rows including product, package,
              shipping cost, and voucher.
        - "add": Add new transaction IDs to the session selection.
    
    Args:
        request (HttpRequest): The incoming HTTP request containing
            GET or POST parameters.
    
    Returns:
        HttpResponse: Rendered HTML page 'form/form_penjualan.html'
        with context including:
            - penjualan_list: Filtered transactions by query ID.
            - produk_rows: Product rows for reporting.
            - hpp_rows: HPP rows for reporting.
            - selected_transaksi: Transactions selected in session.
            - jumlah_terpilih: Count of selected transactions.
            - query_id_manual: query_id_dropdown, query_id: Query inputs.
            - transaksi_terbaru: Last 50 transactions (excluding VOID).
            - mode: Report generations mode.
    """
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
        penjualan_list = TransaksiPenjualan.objects.filter(
            id_transaksi=int(query_id))

    transaksi_terbaru = TransaksiPenjualan.objects.filter(
        status__in=["DRAFT", "SELESAI"]).order_by('-id_transaksi')[:50]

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
                transaksi = TransaksiPenjualan.objects.filter(
                    id_transaksi=tid).first()
                if not transaksi:
                    continue
                detail_list = DetailPenjualan.objects.filter(transaksi=transaksi)
                member = transaksi.kode_member

                if mode == "default":
                    flat_rows = penjualan_views.generate_flat_rows(
                        transaksi, detail_list)
                    produk_rows += flat_rows["produk"]
                    hpp_rows += flat_rows["hpp"]

                elif mode == "excel":
                    produk_rows = []
                    for tid in selected_ids:
                        transaksi = TransaksiPenjualan.objects.filter(
                            id_transaksi=tid).first()
                        if not transaksi:
                            continue
                        detail_list = DetailPenjualan.objects.filter(
                            transaksi=transaksi)
                        member = transaksi.kode_member

                        for d in detail_list:
                            if d.produk:
                                hpp = int(d.jumlah * (
                                    d.harga_beli if d.harga_beli is not None 
                                    else d.produk.harga_beli))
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
                                "influencer": member.influencer.nama if member and 
                                    member.influencer else None,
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
    preserved = Case(*[When(id_transaksi=pk, then=pos) for pos, 
                       pk in enumerate(selected_ids)])
    selected_transaksi = (TransaksiPenjualan.objects.filter(
        id_transaksi__in=selected_ids).order_by(preserved))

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
    """
    Render the transaction status view.

    This view displays sales transactions for a specific date,
    optionallu filtered by status. It annotates each transaction
    with original total and final total (after voucher deduction),
    and provides navigation to previous/next dates.

    Args:
        request (HttpRequest): The incoming HTTP request containing
            GET parameters:
            - "tanggal" (str, optional): Date string in "YYYY-MM-DD".
            - "status" (str, optional): Transaction status filter.
    
    Returns:
        HttpResponse: Rendered HTML page 'form/status_transaksi.html'
        with context including:
            - tanggal: Current date being viewed.
            - transaksi: QuerySet of filtered transactions.
            - status_filter: Applied status filter.
            - prev_date: Previous date for navigation.
            - next_date: Next date for navigation.
    """
    tanggal_str = request.GET.get("tanggal")
    status_filter = request.GET.get("status")

    if tanggal_str:
        try:
            tanggal = timezone.datetime.strptime(tanggal_str, "%Y-%m-%d").date()
        except ValueError:
            tanggal = timezone.now().date()
    else:
        tanggal = timezone.now().date()

    qs = TransaksiPenjualan.objects.filter(tanggal__date=tanggal).order_by(
        "-id_transaksi")

    if status_filter:
        qs = qs.filter(status=status_filter)

    qs = qs.annotate(
        total_asli=F("total_harga"),
        total_final=ExpressionWrapper(F("total_harga") - F("voucher"),
                                      output_field=DecimalField())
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
    """
    Update payment methid abd voucher for a transaction.

    This view allows editing of a sales transaction's payment method
    and voucher value, unless the transaction has already been marked
    as "SELESAI". If the transaction is completed, the update is rejected
    and redirected back to the status page.

    Args:
        request (HttpRequest): The incoming HTTP request containing
            POST parameters for 'metode_bayar' and 'voucher'.
        pk (int): Primary key of the transaction.
    
    Returns:
        HttpResponseRedirect: Redirect to the 'status_transaksi' view
        with the current date parameter.
    """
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
    """
    Mark a transaction as completed.

    This view updates the status of a sales transaction to "SELESAI"
    and records the action timestamp. It then redirects back to the
    status page for the given date, or to the default status page if
    no date is provided.

    Args:
        request (HttpRequest): The incoming HTTP request.
        pk (int): Primary key of the transaction.
    
    Returns:
        HttpResponseRedirect: Redirect to the 'status_transaksi' view.
    """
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
    """
    Render the transaction report view.

    Thus view generates a report of sales transaction filtered by
    date or month. It calculates totals, aggregates by status and
    payment method, and prepares data for charts. It also computes
    the difference in days between transaction date and action date.

    Args:
        request (HttpRequest): The incoming HTTP request containing
        GET parameters:
        - "tanggal" (str, optional): Date string in "YYYY-MM-DD".
        - "bulan" (str, optional): Month string in "YYYY-MM".
    
    Returns:
        HttpResponse: Rendered HTML page 'form/laporan_transaksi.html'
        with context including:
            - transaksi: QuerySet of filtered transactions.
            - rekap: Aggregated totals by status.
            - rekap_bayar: Aggregated totals by payment method.
            - chart_labes_json, chart_values_json: Chart data for status.
            - chart_bayar_labels_json, chart_bayar_values_json: Chart 
                data for payment.
            - laporan: List of transaction objects with day differences.
            - total_jumlah, total_harga: Overaal totals.
            - total_bayar_jumlah, total_bayar_total, total_bayar_voucher: 
                Payment totals.
    """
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
        total_final=ExpressionWrapper(F("total_harga") - F("voucher"),
                                      output_field=DecimalField()))

    laporan = []
    for trx in qs:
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
                 total=Coalesce(Sum("total_final"), Value(
                     0, output_field=DecimalField()))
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
            total=Coalesce(Sum(
                "total_final"), Value(0, output_field=DecimalField())),
            total_voucher=Coalesce(Sum(
                "voucher"), Value(0, output_field=FloatField()))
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