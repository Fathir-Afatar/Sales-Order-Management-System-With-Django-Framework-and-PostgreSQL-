from django.shortcuts import render
from pos_pintar.services import wrapped_services

def wrapped_report(request):
    # Jika tombol reset ditekan, kosongkan start_date & end_date
    if request.GET.get("reset"):
        start_date = None
        end_date = None
    else:
        start_date = request.GET.get("start_date")
        end_date = request.GET.get("end_date")

    context = wrapped_services.generate_wrapped(start_date, end_date)
    return render(request, "wrapped/wrapped_report.html", context)
