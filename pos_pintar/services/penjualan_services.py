# Django
from django.utils import timezone
from django.db import transaction

# Local application
from pos_pintar.models import (Produk, Member, TransaksiPenjualan, 
                               DetailPenjualan, LogStok)
from pos_pintar.models.produk import Paket
from pos_pintar.services import stok_services

def hitung_total_penjualan(daftar_barang):
    """
    Calculate total sales amount from a list of items.

    This function iterates through the provided items and sums their
    subtotals. If an item in marked as a package (`is_paket`), it retrieves
    the package price from the Paket model and multiplies by quantity.
    Otherwise, it uses the item's unit price.

    Args:
        daftar_barang (list[dict]): List of item dictionaries with keys:
            - "is_paket" (bool): Flag indicating if the item is a package.
            - "produk_id" (int): Product or package ID.
            - "harga_satuan" (float): Unit price of the product.
            - "jumlah" (qty): Quantity purchased.

    Returns:
        float: Total sales amount.
    """
    total = 0
    for item in daftar_barang:
        if item.get("is_paket"): # flag kalau item adalah paket
            paket = Paket.objects.get(pk=item["produk_id"])
            total += paket.harga_paket * item["jumlah"]
        else:
            total += item["harga_satuan"] * item["jumlah"]
    return total

# ── Proses Penjualan ──
def proses_penjualan(data):
    """
    Procrss a sales transaction and update stock.

    This function creates a TransaksiPenjualan records, adds DetailPenjualan
    entries for each item, adjusts stock levels, and logs stock changes.
    It supports both individual products and package items. If stock is
    insufficient, it raise a ValueError. The operation is wrapped in a
    database transaction for atomicity.

    Args:
        data (dict): Dictionary containing transaction details:
            - "tanggal_transaksi" (date, optional): Transaction date.
            - "daftar_barang" (list[dict]): List of items with keys:
                * "is_paket" (bool)
                * "produk_id" (int)
                * "jumlah" (int)
                * "harga_satuan" (float)
                * "subtotal" (float)
            - "member_id" (int, optional): ID of the member.
            - "nama_member" (str, optional): Fallback member name.
            - "ongkos_kirim" (float, optional). Shipping cost.
            - "voucher" (float, optional): Voucher discount.
            - "metode_bayar" (str, optional): Payment method.
            - "catatan" (str, optional): Notes.
            - "status" (str, optional): Transaction status. Defaults to "DRAFT".
    
    Returns:
        int: ID of the created TransasiPenjualan record.
    
    Raises:
        ValueError: If stock is insufficient for any product.
        Exception: Any other error during transaction creation.
    """
    try:
        with transaction.atomic():
            tanggal = data.get("tanggal_transaksi") or timezone.now().date()
            daftar_barang = data.get("daftar_barang", [])
            member_id = data.get("member_id")
            member_obj = Member.objects.filter(id_member=member_id).first()
            # fallback nama_member
            if member_obj:
                nama_member = member_obj.nama
            else:
                nama_member = data.get("nama_member", "Tanpa Member")
            ongkos_kirim = data.get("ongkos_kirim", 0)
            voucher = data.get("voucher", 0)
            metode_bayar = data.get("metode_bayar", "-")
            catatan = data.get("catatan", "-")
            status = data.get("status", "DRAFT")

            total = hitung_total_penjualan(daftar_barang) + ongkos_kirim
            transaksi = TransaksiPenjualan.objects.create(
                tanggal = tanggal,
                kode_member = member_obj,
                nama_member = nama_member,
                total_harga=total,
                ongkos_kirim=ongkos_kirim,
                voucher=voucher,
                metode_bayar=metode_bayar,
                catatan=catatan,
                status=status
            )
            items_for_nota = []
            # lopp daftar barang
            for item in daftar_barang:
                if item.get("is_paket"): # jika nanti item adalah paket
                    paket = Paket.objects.get(pk=item["produk_id"])
                    # Tambahkan baris paket di DetailPenjualan
                    DetailPenjualan.objects.create(
                        transaksi = transaksi,
                        produk=None, # paket bukan produk tunggal
                        nama_produk = f"Paket: {paket.nama_paket}",
                        jumlah= item["jumlah"],
                        harga_satuan= item["harga_satuan"],
                        harga_beli=paket.total_harga_beli,
                        subtotal=item["subtotal"],
                    )
                    isi_list = []

                    # expand isi paket
                    for paket_item in paket.items.all():
                        produk = paket_item.produk
                        qty = paket_item.qty * item["jumlah"]

                        if produk.stok < qty:
                            raise ValueError(
                                f"Stok produk {produk.nama_produk} tidak cukup.")
                        stok_awal = produk.stok
                        produk.stok -= qty
                        produk.save()
                        stok_akhir = stok_awal - qty
                        # baris detail untuk isi paket (transparansi di nota)
                        DetailPenjualan.objects.create(
                            transaksi=transaksi,
                            produk=produk,
                            paket=None,  # isi paket dicatat sebagai produk biasa
                            nama_produk=f"{produk.nama_produk} (isi paket)",
                            jumlah=qty,
                            harga_satuan=produk.harga_jual,
                            harga_beli=produk.harga_beli,
                            subtotal=qty * produk.harga_jual
                        )

                        LogStok.objects.create(
                            produk=produk,
                            transaksi=transaksi,
                            tanggal=tanggal,
                            stok_awal=stok_awal,
                            stok_akhir=stok_akhir,
                            jenis_perubahan="KELUAR",
                            jumlah=item["jumlah"],
                            keterangan="Penjualan"
                        )
                        stok_services.koreksi_stok_berantai(produk, tanggal)
                        # tambahkan ke isi_list untuk nota
                        
                        isi_list.append(
                            {"nama_produk": produk.nama_produk, "jumlah": qty})
                    # simpan baris paket + isi paket untuk nota
                    items_for_nota.append({
                        "is_paket": True,
                        "nama_produk": f"Paket: {paket.nama_paket}",
                        "jumlah": item["jumlah"],
                        "harga_satuan": item["harga_satuan"],
                        "subtotal": item["subtotal"],
                        "isi_paket": isi_list
                    })

                else: # produk biasa
                    produk = Produk.objects.get(pk=item["produk_id"])
                    if produk.stok < item["jumlah"]:
                        raise ValueError(
                            f"Stok produk {produk.nama_produk} tidak cukup.")

                    DetailPenjualan.objects.create(
                        transaksi=transaksi,
                        produk=produk,
                        nama_produk=produk.nama_produk,
                        jumlah=item["jumlah"],
                        harga_satuan=item["harga_satuan"],
                        harga_beli=produk.harga_beli,
                        subtotal=item["subtotal"]
                    )

                    stok_awal = produk.stok
                    produk.stok -= item["jumlah"]
                    produk.save()
                    stok_akhir = stok_awal - item["jumlah"]

                    LogStok.objects.create(
                        produk=produk,
                        transaksi=transaksi,
                        tanggal=tanggal,
                        stok_awal=stok_awal,
                        stok_akhir=stok_akhir,
                        jenis_perubahan="KELUAR",
                        jumlah=item["jumlah"],
                        keterangan="Penjualan"
                    )
                    stok_services.koreksi_stok_berantai(produk, tanggal)

            return transaksi.id_transaksi
    except Exception as e:
        print ("[ERROR] proses_penjualan", e)
        raise e

def get_daftar_member():
    """
    Deprecated: This function is no longer used.
    """
    return Member.objects.all().order_by("nama")
