from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from datetime import datetime
from pos_pintar.services.pengeluaran_services import tambah_pengeluaran, semua_pengeluaran, pengeluaran_per_bulan, pengeluaran_bulan_kategori, pengeluaran_per_kategori, hapus_pengeluaran, edit_pengeluaran
from pos_pintar.models.master import Pengeluaran

def pengeluaran_form(request, pk=None):
    if pk:
        pengeluaran = get_object_or_404(Pengeluaran, pk=pk)
    else:
        pengeluaran = Pengeluaran()
    if request.method == "POST":
        data = {
            "tanggal": request.POST.get("tanggal"),
            "nama_pengeluaran": request.POST.get("nama_pengeluaran"),
            "kategori": request.POST.get("kategori"),
            "nominal": request.POST.get("nominal"),
            "keterangan": request.POST.get("keterangan"),
        }
        print("Data POST:", data)
        try:
            if pk:  # ← kalau ada pk, berarti edit
                edit_pengeluaran(pk, data)
                messages.success(request, "Pengeluaran berhasil diupdate.")
            else:   # ← kalau tidak ada pk, berarti tambah
                tambah_pengeluaran(data)
                messages.success(request, "Pengeluaran berhasil ditambahkan.")
            return redirect("pengeluaran_list")
        
        except Exception as e:
            messages.error(request, f"Gagal menyimpan: {e}")
    return render(request, "pengeluaran/form.html", {"pengeluaran": pengeluaran})

def pengeluaran_list(request):
    bulan =request.GET.get("bulan")
    tahun = request.GET.get("tahun")
    kategori = request.GET.get("kategori")

    bulan_list = [
        "01 - Januari", "02 - Februari", "03 - Maret", "04 - April",
        "05 - Mei", "06 - Juni", "07 - Juli", "08 - Agustus",
        "09 - September", "10 - Oktober", "11 - November", "12 - Desember"
    ]
    tahun_list = [str(datetime.now().year - i) for i in range(2)]
    kategori_list = Pengeluaran.objects.values_list("kategori", flat=True).distinct()

    if bulan and kategori and kategori.lower() != "semua":
        data = pengeluaran_bulan_kategori(bulan, int(tahun), kategori)
    elif bulan and (not kategori or kategori.lower() == "semua"):
        data = pengeluaran_per_bulan(bulan, int(tahun))
    elif not bulan and kategori and kategori.lower() != "semua":
        data = pengeluaran_per_kategori(kategori)
    else:
        data = semua_pengeluaran()
    print("Jumlah pengeluaran:", len(data))
    return render(request, "pengeluaran/list.html", {
        "pengeluaran": data,
        "bulan": bulan,
        "tahun": tahun,
        "kategori": kategori,
        "bulan_list": bulan_list,
        "tahun_list": tahun_list,
        "kategori_list": kategori_list,
    })

def pengeluaran_delete(request, pk):
    try:
        hapus_pengeluaran(pk)
        messages.success(request, "Pengeluaran berhasil dihapus.")
    except Exception as e:
        messages.error(request, f"Gagal menghapis pengeluaran: {e}")
    return redirect("pengeluaran_list")
