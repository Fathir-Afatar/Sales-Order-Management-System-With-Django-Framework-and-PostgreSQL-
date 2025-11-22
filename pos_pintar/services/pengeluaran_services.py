from pos_pintar.models.master import Pengeluaran
from datetime import datetime
from django.db.models import Sum

def tambah_pengeluaran(data):
    try:
        nominal = float(data.get("nominal"))
    except (TypeError, ValueError):
        raise ValueError("Nominal harus berupa angka")
    if not data.get("kategori"):
        raise ValueError("Kategori tidak boleh kosong")
    tanggal = data.get("tanggal") or datetime.now().date()

    Pengeluaran.objects.create(
        tanggal=tanggal,
        nama_pengeluaran=data.get("nama_pengeluaran"),
        nominal=nominal,
        keterangan=data.get("keterangan"),
        kategori=data.get("kategori")
    )
    return True

def semua_pengeluaran(limit = None):
    qs = Pengeluaran.objects.all().order_by("-tanggal")
    if limit:
        qs = qs[:limit]
    return list(qs)

def pengeluaran_per_bulan(bulan: str, tahun: int):
    return Pengeluaran.objects.filter(
        tanggal__month=int(bulan),
        tanggal__year=tahun
    ).order_by("-tanggal")

def pengeluaran_per_kategori(kategori: str):
    return Pengeluaran.objects.filter(
        kategori=kategori
    ).order_by("-tanggal")

def pengeluaran_bulan_kategori(bulan: str, tahun: int, kategori:str):
    return Pengeluaran.objects.filter(
        tanggal__month=int(bulan),
        tanggal__year=tahun,
        kategori=kategori
    ).order_by("-tanggal")

def total_pengeluaran_kategori(kategori: str):
    total = Pengeluaran.objects.filter(kategori=kategori).aggregate(Sum("nominal"))["nominal__sum"]
    return total or 0

def get_pengeluaran_by_id(id_pengeluaran):
    try:
        return Pengeluaran.objects.get(id_pengeluaran=id_pengeluaran)
    except Pengeluaran.DoesNotExist:
        return None

def hapus_pengeluaran(id_pengeluaran: int):
    pengeluaran = get_pengeluaran_by_id(id_pengeluaran)
    if pengeluaran:
        pengeluaran.delete()
        return True
    return False

def edit_pengeluaran(id_pengeluaran, data):
    pengeluaran = get_pengeluaran_by_id(id_pengeluaran)
    if not pengeluaran:
        raise ValueError("Data pengeluaran tidak ditemukan")
    pengeluaran.tanggal = data.get("tanggal") or pengeluaran.tanggal
    pengeluaran.nama_pengeluaran = data.get("nama_pengeluaran")
    pengeluaran.kategori = data.get("kategori")
    pengeluaran.nominal = float(data.get("nominal"))
    pengeluaran.keterangan = data.get("keterangan")
    pengeluaran.save()
    return True