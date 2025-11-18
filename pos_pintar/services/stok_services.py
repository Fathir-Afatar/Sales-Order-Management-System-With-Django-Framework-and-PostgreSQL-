# Untuk Audit perubahan stok (manual atau otomatis)
# Riwayat histori persediaan barang
# Integrasi nanti ke laporan mingguan/bulanan
from django.db.models import Sum, F
from calendar import monthrange
from datetime import datetime, date
from pos_pintar.models.log import LogStok
from pos_pintar.models.produk import Produk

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
