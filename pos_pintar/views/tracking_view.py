# Standard library
import calendar
from datetime import timedelta, datetime, date

# Django
from django.shortcuts import render, redirect , get_object_or_404
from django.contrib.auth.decorators import login_required 
from django.utils import timezone 
from django.db.models import Count, Sum
from django.urls import reverse
from django.contrib import messages
from django.contrib.auth.decorators import login_required

# Local application
from pos_pintar.services import tracking_services
from pos_pintar.models.transaksi import TrackingPesanan

# -- Dashboard (Admin) --
@login_required
def dashboard_view(request):
    """
    Render the tracking dashboard view (Admin).

    This view display tracking data for a given month and year,
    filtered by transaction status ("DRAFT" or "SELESAI"). It summarizes
    counts per status and prepares navigation for previous and next months.

    Args:
        request (HttpRequest): The incoming HTTP request containing
            GET parameters 'month' and 'year'.
    
    Returns:
        HttpResponse: Rendered HTML page 'tracking/dashboard.html' with
        tracking list, summary, and navigation context.
    """
    # ambil bulan dari query param, default bulan sekarang
    month = int(request.GET.get("month", timezone.now().month))
    year = int(request.GET.get("year", timezone.now().year))

    # filter data tracking berdasarkan bulan & tahun
    all_tracking = TrackingPesanan.objects.select_related("transaksi").filter(
        updated_at__year=year,
        updated_at__month=month,
        transaksi__status__in=["DRAFT", "SELESAI"]

    )

    # Ringkasan jumlah per status
    summary = all_tracking.values("status").annotate(total=Count("id"))

    # Siapkan dict agar mudah dipakai di template
    summary_dict = {
        "dibuat": 0,
        "dikirim": 0,
        "selesai": 0,
    }
    for s in summary:
        summary_dict[s["status"]] = s["total"]

    # info untuk navigasi
    prev_month = month -1 if month > 1 else 12
    prev_year = year if month > 1 else year - 1
    next_month = month + 1 if month < 12 else 1
    next_year = year if month < 12 else year + 1
    months = [(i, calendar.month_name[i]) for i in range(1, 13)]

    context = {
        "tracking_list": all_tracking,
        "month": month,
        "year": year,
        "month_name": calendar.month_name[month],
        "prev_month": prev_month,
        "summary": summary_dict,
        "next_month": next_month,
        "prev_year": prev_year,
        "next_year": next_year,
        "months": months,
    }
    return render(request, "tracking/dashboard.html", context)

# -- Kurir --
@login_required
def kurir_list_view(request):
    """
    Render the courier tracking list view.

    Thus view retrieves tracking data for a specific date (default: today),
    calculates totals, and aggregates transactions per typpe and branch.
    It prepares navigation for previous and next dates.

    Args:
        request (HttpRequest): The incoming HTTP request containg
            GET parameter 'date' (str, optional) in "YYYY-MM-DD" format.
    
    Returns:
        HttpResponse: Renderd HTML page 'tracking/kurir_list.html' with
        tracking list, totals, and navigation context.
    """
    # ambil tanggal dari query param, default hari ini
    date_str = request.GET.get("date")
    if date_str:
        try:
            target_date = datetime.strptime(date_str, "%Y-%m-%d").date()
        except ValueError:
            target_date = date.today()
    else:
        target_date = date.today()
    
    tracking_list = tracking_services.get_tracking_for_kurir(target_date)

    # Jumlah transaksi hari itu
    total_transaksi = tracking_list.count()

    # Total belanja hari itu
    total_belanja = tracking_list.aggregate(
        Sum("transaksi__total_harga"))["transaksi__total_harga__sum"] or 0

    # Jumlah transaksi per tipe
    transaksi_per_tipe = tracking_list.values(
        "transaksi__kode_member__tipe").annotate(jumlah=Count("id"))

    # Jumlah transaksi per ranting
    transaksi_per_ranting = tracking_list.values(
        "transaksi__kode_member__ranting").annotate(jumlah=Count("id"))


    context = {
        "tracking_list": tracking_list,
        "current_date": target_date,
        "prev_date": target_date - timedelta(days=1),
        "next_date": target_date + timedelta(days=1),
        "total_transaksi": total_transaksi,
        "total_belanja": total_belanja,
        "transaksi_per_tipe": transaksi_per_tipe,
        "transaksi_per_ranting": transaksi_per_ranting,
    }

    return render(request, "tracking/kurir_list.html", context)

def tracking_kurir_update(request, transaksi_id):
    """
    Update courier tracking status.

    This view handles POST requests to update the status of a specific
    transaction in TrackingPesanan. It records the update time and user,
    then redirects back to the courier list for the same date.

    Args:
        request (HttpRequest): The incoming HTTP request containing
            POST parameters 'status' and 'date'.
        transaksi_id (int): Transaction ID.
    
    Returns:
        HttpResponseRedirect: Redirect to 'kurir_list' with the same date.
    """
    if request.method == "POST":
        new_status = request.POST.get("status")
        current_date = request.POST.get("date") # Ambil tanggal aktif dari form
        tracking = get_object_or_404(TrackingPesanan, 
                                     transaksi__id_transaksi=transaksi_id)

        # update status
        tracking.status = new_status
        tracking.updated_at = timezone.now()
        tracking.updated_by = request.user
        tracking.save()

        # Pesan sukses
        messages.success(request, f"Status transaksi{tracking.transaksi.id_transaksi} berhasil diperbarui menjadi {new_status}.")

        # redirect ke halaman kurir dengan tanggal yang sama
        return redirect(f"{reverse('kurir_list')}?date={current_date}")

# -- Pelanggan --
@login_required
def pelanggan_list_view(request):
    """
    Render the customer tracking list view.

    This view retrieves tracking data for transactions on today  and
    yesterday, filtered by status ("DRAFT" or "SELESAI"). It prepares
    context for comparison between the two days.

    Args:
        request (HttpRequest): The incoming HTTP request.

    Returns:
        HttpResponse: Rendered HTML page 'tracking/pelanggan_list.html'
        with tracking data for today and yesterday.
    """
    today = date.today()
    yesterday = today - timedelta(days=1)

    # Transaksi hari ini
    tracking_today = TrackingPesanan.objects.filter(
        transaksi__tanggal=today, transaksi__status__in=[
            "DRAFT", "SELESAI"])

    # Transaksi kemarin
    tracking_yesterday = TrackingPesanan.objects.filter(
        transaksi__tanggal=yesterday, transaksi__status__in=[
            "DRAFT", "SELESAI"])

    context = {
        "tracking_today": tracking_today,
        "tracking_yesterday": tracking_yesterday,
        "today": today,
        "yesterday": yesterday
    }
    return render(request, "tracking/pelanggan_list.html", context)