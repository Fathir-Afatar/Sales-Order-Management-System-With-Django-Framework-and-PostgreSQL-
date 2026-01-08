from datetime import datetime, date
from dateutil.relativedelta import relativedelta
from django.db import transaction
from django.core.exceptions import ValidationError
from pos_pintar.models import TransaksiPembelian, DetailPembelian, Produk, Supplier
from pos_pintar.services.stok_services import catat_log_stok

def validasi_keranjang(daftar_barang):
    return bool(daftar_barang) and all(("qty" in item and "harga_beli" in item and item["qty"] > 0 and item["harga_beli"] > 0) for item in daftar_barang)

def hitung_total_keranjang(daftar_barang):
    return sum(item.get("subtotal", item["qty"] * item["harga_beli"]) for item in daftar_barang)

def tambah_pembelian(supplier_id, daftar_barang, subtotal, diskon_persen, nominal_diskon, total_akhir, nama_supplier=None):
    if not validasi_keranjang(daftar_barang):
        raise ValidationError("Daftar barang tidak valid.")
    try:
        with transaction.atomic():
            supplier = Supplier.objects.get(id_supplier=supplier_id)

            nama_supplier_final = (nama_supplier
                                   or getattr(supplier, "nama_supplier", None)
                                   or getattr(supplier, "nama", None)
                                   or "-")

            pembelian = TransaksiPembelian.objects.create(
                supplier = supplier,
                nama_supplier=nama_supplier_final,
                tanggal = datetime.today(),
                subtotal=subtotal,
                diskon_persen=diskon_persen,
                nominal_diskon=nominal_diskon,
                total_harga=total_akhir
            )
            for item in daftar_barang:
                total_item = item.get("subtotal", item["qty"] * item["harga_beli"])
                DetailPembelian.objects.create(
                    pembelian=pembelian,
                    kode_produk=item["kode_produk"],
                    nama_produk=item["nama_produk"],
                    qty=item["qty"],
                    harga_beli=item["harga_beli"],
                    total=total_item
                )
                produk = Produk.objects.filter(kode_produk=item["kode_produk"]).first()
                if produk:
                    stok_awal = produk.stok or 0
                    stok_akhir = stok_awal + item["qty"]
                    produk.stok = stok_akhir
                    produk.save()
                    catat_log_stok(
                        produk_id=produk.id_produk,
                        stok_awal=stok_awal,
                        stok_akhir=stok_akhir,
                        jenis_perubahan="MASUK"
                    )
                    
            return pembelian.id_pembelian
    except Exception as e:
        raise ValidationError(f"Gagal menyimpan pembelian: {e}")
    
def get_histori_pembelian(bulan_str=None):
    qs = TransaksiPembelian.objects.select_related("supplier").order_by("-id_pembelian")

    if bulan_str:
        try:
            year, month = map(int, bulan_str.split("-"))
            qs = qs.filter(tanggal__year=year, tanggal__month=month)
        except ValueError:
            pass
    return qs

def get_detail_pembelian(pembelian_id):
    detail_raw = DetailPembelian.objects.filter(pembelian=pembelian_id)
    detail = []
    for d in detail_raw:
        print("Kode dari detail:", repr(d.kode_produk))
        detail.append({
            "kode_produk": d.kode_produk,
            "nama_produk": d.nama_produk,
            "qty": d.qty,
            "harga_beli": d.harga_beli
        })
    return detail

def hapus_pembelian(pembelian_id):
    try:
        with transaction.atomic():
            detail = DetailPembelian.objects.filter(pembelian_id=pembelian_id)
            for item in detail:
                produk = Produk.objects.filter(kode_produk=item.kode_produk).first()
                if produk:
                    produk.stok = (produk.stok or 0) - item.qty
                    produk.save()
                detail.delete()
                TransaksiPembelian.objects.filter(id_pembelian=pembelian_id).delete()
                return True
    except Exception as e:
        raise ValidationError(f"Gagal menghapus pembelian: {e}")
    
def update_pembelian(pembelian_id, hasil_koreksi):
    try:
        with transaction.atomic():
            DetailPembelian.objects.filter(pembelian_id=pembelian_id).delete()
            total_baru = hitung_total_keranjang(hasil_koreksi)
            for item in hasil_koreksi:
                DetailPembelian.objects.create(
                    pembelian_id=pembelian_id,
                    kode_produk=item["kode_produk"],
                    qty=item["qty"],
                    harga_beli=item["harga_beli"],
                    total=item["qty"] * item["harga_beli"]
                )
            TransaksiPembelian.objects.filter(id_pembelian=pembelian_id).update(total_harga=total_baru)
    except Exception as e:
        raise ValidationError(f"Gagal update pembelian: {e}")

def ambil_supplier_nama(supplier_id):
    supplier = Supplier.objects.filter(id_supplier=supplier_id).first()
    return supplier.nama_supplier if supplier else "-"

def get_produk_nama(kode_produk):
    print("CARI:", kode_produk)
    if not kode_produk:
        return "-"
    produk = Produk.objects.filter(kode_produk__iexact=kode_produk.strip()).first()
    print("HASIL:", produk)
    return produk.nama_produk if produk else "-"

def get_pembelian_untuk_koreksi(pembelian_id):
    header = TransaksiPembelian.objects.select_related("supplier").filter(id_pembelian=pembelian_id).first()
    detail = get_detail_pembelian(pembelian_id)
    return {"header": header, "detail": list(detail)}

def generate_flat_nota_pembelian(pembelian_id):
    pembelian = TransaksiPembelian.objects.get(id_pembelian=pembelian_id)
    detail_list = DetailPembelian.objects.filter(pembelian=pembelian).select_related()

    rows = []
    # baris barang: qty + nama digabung di kolom pertama
    for idx, d in enumerate(detail_list):
        subtotal_item = d.qty * d.harga_beli
        # baris terakhir item → tambahkan total di col4
        if idx == len(detail_list) - 1:
            rows.append({
                "col1": f"{d.qty}{getattr(d, 'nama_produk', d.kode_produk)}",
                "col2": "",
                "col3": "",
                "col4": pembelian.subtotal  # total semua barang
            })
        else:
            rows.append({
                "col1": f"{d.qty}{getattr(d, 'nama_produk', d.kode_produk)}",
                "col2": "",
                "col3": "",
                "col4": subtotal_item
            })

    # diskon bila ada
    if pembelian.diskon_persen and pembelian.diskon_persen > 0:
        rows.append({
            "col1": f"Diskon ({pembelian.diskon_persen}%)",
            "col2": pembelian.nominal_diskon,
            "col3": "",
            "col4": pembelian.nominal_diskon
        })

    return rows
