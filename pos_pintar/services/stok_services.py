# Untuk Audit perubahan stok (manual atau otomatis)
# Riwayat histori persediaan barang
# Integrasi nanti ke laporan mingguan/bulanan
from django.db.models import Sum, F
from calendar import monthrange
from datetime import datetime, date
from pos_pintar.models.log import LogStok
from pos_pintar.models.produk import Produk
import pandas as pd
from django.http import HttpResponse
from openpyxl.styles import Font, Alignment # type:ignore
from openpyxl.styles.borders import Border, Side # type: ignore
from openpyxl.utils import get_column_letter # type: ignore

# Note Stock Changes

def catat_log_stok(produk_id, stok_awal, stok_akhir, jenis_perubahan):
    if stok_awal is None: stok_awal = 0
    if stok_akhir is None: stok_akhir = 0
    print(f"[LOG] {jenis_perubahan} | {produk_id} | {stok_awal} -> {stok_akhir}")
    LogStok.objects.create(
        produk_id=produk_id,
        tanggal=datetime.now(),
        stok_awal=stok_awal,
        stok_akhir=stok_akhir,
        jenis_perubahan=jenis_perubahan.strip().upper()
    )

def histori_stok(produk_id):
    return LogStok.objects.filter(produk_id=produk_id).order_by("-tanggal")

def ambil_log_stok_bulanan(produk_id, bulan, tahun): #Ambil log stok per bulan
    tanggal_awal = f"{tahun}-{bulan:02d}-01"
    tanggal_akhir = f"{tahun}-{bulan:02d}-{monthrange(tahun, bulan)[1]}"
    return LogStok.objects.filter(
        produk_id=produk_id,
        tanggal__range=(tanggal_awal, tanggal_akhir)
    ).order_by("tanggal").values("tanggal", "stok_awal", "stok_akhir", "jenis_perubahan")

def proses_stok_harian(logs, bulan, tahun): #Proses log menjadi stok harian

    hari_ini = datetime.now().day
    stok_harian = {
        str(i): {"awal": None, "akhir":None, "masuk":0, "keluar": 0,  "hari_ini": i == hari_ini} for i in range(1, monthrange(tahun, bulan)[1] + 1)
    }

    for tanggal_str, stok_awal, stok_akhir, jenis in logs:
        jenis =str(jenis).strip().upper()
        hari = str(tanggal_str.day) # Ambil tanggal (01-31)

        print(f"[DEBUG] Tanggal string: {tanggal_str}")
        print(f"[DEBUG] Hari yang diproses: {hari}")
        print("[DEBUG] Tipe tanggal:", type(tanggal_str))

        if jenis == "AWAL":
            stok_harian[hari]["awal"] = stok_akhir
            stok_harian[hari]["akhir"] = stok_akhir

        elif jenis == "MASUK":
            if stok_awal is not None and stok_akhir is not None:
                if stok_harian[hari]["awal"] is None:
                    stok_harian[hari]["awal"] = stok_awal
                stok_harian[hari]["masuk"] += stok_akhir - stok_awal
                stok_harian[hari]["akhir"] = stok_akhir
            else:
                print(f"[WARNING] stok_awal atau stok _akhir kosong pada hari {hari} | jenis: {jenis}")
        elif jenis == "KELUAR":
            if stok_awal is not None and stok_akhir is not None:
                if stok_harian[hari]["awal"] is None:
                    stok_harian[hari]["awal"] = stok_awal
                stok_harian[hari]["keluar"] += stok_awal - stok_akhir
                stok_harian[hari]["akhir"] = stok_akhir
        else:
            print(f"[DEBUG] Hari {hari} | Awal: {stok_awal} | Akhir: {stok_akhir} | Jenis: {jenis}")
            print(f"[DEBUG] Masuk: {stok_harian[hari]['masuk']} | Keluar : {stok_harian[hari]['keluar']}")
            print(f"[DEBUG] Jenis perubahan:", repr(jenis))
    return stok_harian

def bentuk_kartu_stok(stok_harian, bulan, tahun): # Bentuk kartu stok dari hasil proses
    kartu = []
    for hari in range(1, monthrange(tahun, bulan)[1] + 1):
        h = str(hari)
        kartu.append({
            "tanggal": h,
            "awal": stok_harian[h]["awal"] if stok_harian[h]["awal"] is not None else 0,
            "masuk": stok_harian[h]["masuk"],
            "keluar": stok_harian[h]["keluar"] if stok_harian[h]["keluar"] is not None else 0,
            "akhir": stok_harian[h]["akhir"] if stok_harian[h]["akhir"] is not None else stok_harian[h]["awal"]or 0,
            "hari_ini": stok_harian[h]["hari_ini"]
        })
    return kartu

def generate_kartu_stok(produk_id, bulan, tahun): # FUngsi utama pemanggil semua
    print("[DEBUG] Produk ID:", produk_id)
    tanggal_awal = date(tahun, bulan, 1)
    tanggal_akhir = date(tahun, bulan, monthrange(tahun, bulan)[1])

    logs = LogStok.objects.filter(
        produk_id=produk_id,
        tanggal__range=(tanggal_awal, tanggal_akhir)
    ).order_by("tanggal").values_list("tanggal", "stok_awal", "stok_akhir", "jenis_perubahan")

    print("[DEBUG] Jumlah log ditemukan:", len(logs))
    for log in logs:
        print("[DEBUG] Log:", log)
    stok_harian = proses_stok_harian(logs, bulan, tahun)
    return bentuk_kartu_stok(stok_harian, bulan, tahun)

def get_stok_terakhir(produk_id):
    # Ambil stok terakhir dari log, berguna saat validasi penjualan atau pembelian
    log = LogStok.objects.filter(produk_id=produk_id).order_by("-tanggal").first()
    return log.stok_akhir if log else 0

def rekalkulasi_stok(produk_id): 
    # untuk audit ulang stok berdasarkan log, bisa hitung ulang dari stok awal dan semua perubahan.
    log = LogStok.objects.filter(produk_id=produk_id).order_by("tanggal").last()
    return log.stok_akhir if log else 0

def hapus_log_stok(produk_id, tanggal = None):
    # untuk debugging atau rollback manual
    if tanggal:
        return LogStok.objects.filter(produk_id=produk_id, tanggal=tanggal).delete()
    return LogStok.objects.filter(produk_id=produk_id).delete()


def get_produk_id_by_nama(nama_produk):
    produk = Produk.objects.filter(nama_produk=nama_produk).first()
    return produk.id_produk if produk else None

def get_daftar_nama_barang():
    return list(Produk.objects.order_by("nama_produk").values_list("nama_produk", flat=True))

def get_stok_akhir_semua_produk(tanggal):
    try:
        tanggal_obj = datetime.strptime(str(tanggal).strip(), "%Y-%m-%d").date()
    except ValueError as e:
        print("[ERROR] Format tanggal tidak valid:", tanggal, e)
        return []
    hasil = []
    for produk in Produk.objects.all().order_by("nama_produk"):
        # Ambil log terakhir sampai tanggal itu (stok akhir sebenarnya)

        stok_log = LogStok.objects.filter(
            produk_id=produk.id_produk,
            tanggal__lte=tanggal_obj
        ).order_by("-tanggal", "id_log").last()
        stok_akhir = stok_log.stok_akhir if stok_log else 0

        hasil.append({
            "id": produk.id_produk,
            "nama": produk.nama_produk,
            "stok": stok_akhir
        })
    return hasil

def cek_log_harian(produk_id, tanggal):
    tanggal = datetime.strptime(tanggal.strip(), "%Y-%m-%d").date()
    return LogStok.objects.filter(
        produk_id=produk_id,
        tanggal=tanggal
    ).values("tanggal", "stok_awal", "stok_akhir", "jenis_perubahan")

def export_kartu_stok_excel(bulan, tahun):
    nama_bulan_map = {
        1: "Januari", 2: "Februari", 3: "Maret", 4: "April",
        5: "Mei", 6: "Juni", 7: "Juli", 8: "Agustus",
        9: "September", 10: "Oktober", 11: "November", 12: "Desember"
    }
    bulan_nama = nama_bulan_map.get(bulan, str(bulan))

    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = f'attachment; filename="kartu_stok_{bulan_nama}_{tahun}.xlsx"'

    with pd.ExcelWriter(response, engine="openpyxl") as writer:
        for produk in Produk.objects.order_by("nama_produk"):
            kartu = generate_kartu_stok(produk.id_produk, bulan, tahun)

            # DataFrame sesuai key dict
            df = pd.DataFrame(kartu)[["tanggal", "awal", "masuk", "keluar", "akhir"]]
            df = df.rename(columns={
                "tanggal": "Tanggal",
                "awal": "Stok Awal",
                "masuk": "Masuk",
                "keluar": "Keluar",
                "akhir": "Stok Akhir"
            })

            sheet_name = (produk.nama_produk or "Produk")[:31]
            # tulis data mulai baris ke-5 (header otomatis di baris 4)
            df.to_excel(writer, sheet_name=sheet_name, index=False, startrow=4)

            ws = writer.sheets[sheet_name]

            # Baris 1: Judul
            ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=5)
            cell1 = ws.cell(row=1, column=1)
            cell1.value = f"Kartu Stok {produk.nama_produk}"
            cell1.font = Font(bold=True, size=14)
            cell1.alignment = Alignment(horizontal="center")

            # Baris 2: Bulan & Tahun
            ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=5)
            cell2 = ws.cell(row=2, column=1)
            cell2.value = f"Bulan: {bulan_nama}, Tahun: {tahun}"
            cell2.font = Font(bold=False, size=12)
            cell2.alignment = Alignment(horizontal="center")

            # Baris 3: Kosong (biarkan kosong)

            # Auto-fit kolom (skip baris judul & periode)
            for i, col in enumerate(ws.columns, 1):
                max_length = 0
                col_letter = get_column_letter(i)
                for cell in col[3:]:  # mulai dari baris 4 (header + data)
                    if cell.value:
                        max_length = max(max_length, len(str(cell.value)))
                ws.column_dimensions[col_letter].width = max_length + 2

            # khusus kolom tanggal, pakai lebar tetap
            ws.column_dimensions["A"].width = 10

    return response


