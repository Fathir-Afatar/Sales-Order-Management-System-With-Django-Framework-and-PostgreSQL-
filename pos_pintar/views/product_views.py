from django.shortcuts import render, redirect
from django.contrib import messages
from pos_pintar.services import product_services
import pandas as pd
import openpyxl # type: ignore
from pos_pintar.models.produk import Produk
from django.http import HttpResponse

def produk_form(request, pk=None):

    produk = product_services.get_produk_by_id(pk) if pk else None
    
    if pk and not produk:
        messages.error(request, "Produk tidak ditemukan")
        return redirect("produk_list")

    if request.method == "POST":
        kategori_produk = request.POST.get("kategori_produk").strip()
        try:
            data = {
                "nama_produk": request.POST.get("nama_produk").strip(),
                "kode_produk": request.POST.get("kode_produk").strip(),
                "kategori_produk": kategori_produk,
                "merk": request.POST.get("merk").strip(),
                "harga_beli": product_services.bersihkan_angka(request.POST.get("harga_beli")),
                "harga_jual": product_services.bersihkan_angka(request.POST.get("harga_jual")),
                "stok": product_services.safe_int(request.POST.get("stok")),
                "berat": product_services.safe_float(request.POST.get("berat")),
            }
        except ValueError as e:
            messages.error(request, f"Pastikan semua angka valid. Detail: {e}")
            return render(request, "produk/form.html", {"produk": produk})
        try:
            if pk:
                product_services.update_produk(pk, data)
                messages.success(request, f"Produk '{data['nama_produk']}' berhasil diperbarui")
            else:
                product_services.tambah_produk(data)
                messages.success(request, f"Produk '{data['nama_produk']}' berhasil ditambahkan.")
            return redirect("produk_list")
        except Exception as e:
            messages.error(request, f"Gagal menyimpan produk: {e}")
    return render(request, "produk/form.html", {"produk": produk})

def produk_delete(request, pk):
    try:
        product_services.hapus_produk(pk)
        messages.success(request, "Produk berhasil dihapus.")
    except Exception as e:
        messages.error(request, f"Gagal menghapus produk: {e}")
    return redirect("produk_list")

def produk_import(request):
    if request.method == "POST" and request.FILES.get("file_excel"):
        file = request.FILES["file_excel"]
        try:
            df = pd.read_excel(file) if file.name.endswith(".xlsx") else pd.read_csv(file)
            required_columns = {"Nama", "Kode", "Kategori", "Merk", "Harga Beli", "Harga Jual", "Stok", "Berat"}
            if not required_columns.issubset(df.columns):
                messages.error(request, f"Kolom wajib: {', '.join(required_columns)}")
                return redirect("produk_list")
            count = 0
            for _, row in df.iterrows():
                try:
                    data = {
                        "nama_produk": row["Nama"],
                        "kode_produk": row["Kode"],
                        "kategori_produk": row["Kategori"].strip(),
                        "merk": row["Merk"],
                        "harga_beli": product_services.bersihkan_angka(row["Harga Beli"]),
                        "harga_jual": product_services.bersihkan_angka(row["Harga Jual"]),
                        "stok": int(row["Stok"]),
                        "berat": float(row["Berat"]),                        
                    }
                    product_services.tambah_produk(data)
                    count += 1
                except Exception as e:
                    print("[ERROR] Gagal tambah produk:", row["Nama"], "-", e)
            messages.success(request, f"{count} produk berhasil diimpor.")
            return redirect("produk_list")
        except Exception as e:
            messages.error(request, f"Gagal mengimpor: {e}")
            return redirect("produk_import")
    return render(request, "produk/import.html")

def produk_list(request):
    kategori = request.GET.get("kategori", "").strip().lower()
    keyword = request.GET.get("nama", "").strip().lower()

    produk_list = product_services.semua_produk()
    hasil = []

    for p in produk_list:
        nama_kategori = p.kategori_produk.lower() if p.kategori_produk else ""
        nama_produk = p.nama_produk.lower() if p.nama_produk else ""

        if kategori and kategori not in nama_kategori:
            continue
        if keyword and keyword not in nama_produk:
            continue
        hasil.append(p)
    jumlah_produk = len(hasil)
    total_stok = sum(p.stok for p in hasil)
    total_nilai_beli = sum(p.stok * p.harga_beli for p in hasil)
    total_nilai_jual = sum(p.stok * p.harga_jual for p in hasil)

    total_selisih = sum((p.harga_jual - p.harga_beli) * p.stok for p in hasil)
    total_berat = sum(p.berat for p in hasil if p.berat)

    return render(request, "produk/list.html", {
        "produk_list": hasil,
        "kategori_list": sorted(set(p.kategori_produk for p in produk_list if p.kategori_produk)),
        "filter_kategori": kategori,
        "filter_nama": keyword,
        "jumlah_produk": jumlah_produk,
        "total_stok": total_stok,
        "total_nilai_beli": total_nilai_beli,
        "total_nilai_jual": total_nilai_jual,
        "total_selisih": total_selisih,
        "total_berat": total_berat,
    })

def export_products_excel(request):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Products"

    # Header Kolom 

    ws.append(["Nama", "Kode", "Kategori", "Merk", "Harga Beli", "Harga Jual", "Selisih(Laba)","% Margin", "Stok", "Berat"])

    # Isi data dari database
    for produk in Produk.objects.all():
        ws.append([
            produk.nama_produk,
            produk.kode_produk,
            produk.kategori_produk,
            produk.merk,
            produk.harga_beli,
            produk.harga_jual,
            produk.selisih,
            produk.margin,
            produk.stok,
            produk.berat
        ])
    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response['Content-Disposition'] = 'attachment; filename=products.xlsx'
    wb.save(response)
    return response
