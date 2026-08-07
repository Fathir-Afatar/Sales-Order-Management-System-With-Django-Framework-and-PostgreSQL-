# Standard library
from datetime import datetime, date, timedelta

# Django
from django.shortcuts import render
from django.contrib.auth.decorators import login_required

# Local application
from pos_pintar.services.wrapped_services import WrappedReports, REPORT_REGISTRY

@login_required
def wrapped_report(request):
    """
    Render the wrapped report view.

    This view generates a summary report of sales transaction using
    the WrappedReports service. It supports quick filters for today,
    current month, or current year, as well as manual start and end
    date input. Each registered report function in REPORT_REGISTRY is
    executed and results are collected.

    Args:
        request (HttpRequest): The incoming HTTP request containg
            GET parameters:
            - "start_date" (str, optional): Start date in "YYYY-MM-DD".
            - "end_date" (str, optional): End date in "YYYY-MM-DD".
            - "quik" (str, optional): Quick filter ("today", "month", "year").
    
    Returns:
        HttpResponse: Rendered HTML page 'wrapped/wrapped_report.html' with
        context including:
            - results: Dictionary of report results keyed by name.
            - periode: Human-readable string describing the selected period.
    """
    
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
        periode = f"{start_date.strftime('%d %B %Y')} s/d {
            end_date.strftime('%d %B %Y')}"
    elif start_date:
        periode = f"Mulai {start_date.strftime('%d %B %Y')}"
    elif end_date:
        periode = f"Sampai {end_date.strftime('%d %B %Y')}"
    else:
        periode = "Semua Periode"

    return render(request, "wrapped/wrapped_report.html", 
                  {"results":results, "periode": periode})