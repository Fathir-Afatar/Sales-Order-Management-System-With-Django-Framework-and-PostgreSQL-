from django.shortcuts import render
from pos_pintar.services.wrapped_services import WrappedReports, REPORT_REGISTRY
from datetime import datetime, date, timedelta
from django.contrib.auth.decorators import login_required

@login_required
def wrapped_report(request):
    
    start_date = request.GET.get("start_date")
    end_date = request.GET.get("end_date")
    quick = request.GET.get("quick")

    today = date.today()

    if quick == "today":
        start_date, end_date = today, today
    elif quick == "month":
        start_date = today.replace(day=1)
        # akhir bulan: ambil bulan berikut -1 hari
        if today.month == 12:
            next_month = today.replace(year=today.year+1, month=1, day=1)
        else:
            next_month = today.replace(month=today.month+1, day=1)
        end_date = next_month - timedelta(days=1)
    elif quick == "year":
        start_date = date(today.year, 1, 1)
        end_date = date(today.year, 12, 31)
    else:
        # manual input
        if start_date:
            start_date = datetime.strptime(start_date, "%Y-%m-%d").date()
        else:
            start_date = None
        if end_date:
            end_date = datetime.strptime(end_date, "%Y-%m-%d").date()
        else:
            end_date = None

    reports = WrappedReports(start_date, end_date)

    results = {}
    for name, func in REPORT_REGISTRY.items():
        try:
            results[name] = func(reports)
        except Exception as e:
            results[name] = f"Error: {e}"
    
    # Buat periode string untuk judul
    if start_date and end_date:
        periode = f"{start_date.strftime('%d %B %Y')} s/d {end_date.strftime('%d %B %Y')}"
    elif start_date:
        periode = f"Mulai {start_date.strftime('%d %B %Y')}"
    elif end_date:
        periode = f"Sampai {end_date.strftime('%d %B %Y')}"
    else:
        periode = "Semua Periode"

    return render(request, "wrapped/wrapped_report.html", {"results":results, "periode": periode})