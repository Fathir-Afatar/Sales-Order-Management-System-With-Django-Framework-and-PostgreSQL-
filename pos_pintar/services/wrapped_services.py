# Django
from django.db.models import Sum, Count, Max, F, Value, TextField
from django.db.models.functions import Coalesce

# Local application
from pos_pintar.models import TransaksiPenjualan, DetailPenjualan, Produk

class WrappedReports:
    """
    WrappedReports provides a collection of reporting methods
    for sales transactions and product details.

    This class supports filtering by date range (start_date, end_date)
    and exposes multiple methods to calculate totals, top products,
    spending patterns, and payment methods. It is designed to be
    registered in REPORT_REGISTRY for dynamic report execution.

    Args:
        start_date (date, optional): Start date for filtering transactions.
        end_date (date, optional): End date for filtering transactions.

    Methods:
        total_transaksi(): Count total completed transactions.
        total_qty(): Sum of product quantities sold.
        total_belanja(): Sum of total sales amount.
        rata_rata_belanja(): Average spending per transaction.
        belanja_per_tipe_member(): Spending grouped by member type.
        belanja_per_ranting(): Spending grouped by branch (ranting).
        top5_produk_qty(): Top 5 products by quantity sold.
        top5_produk_nilai(): Top 5 products by sales value.
        metode_bayar(): Count transactions by payment method.
        transaksi_tertinggi_per_hari(): Highest transaction value in a day.
        top5_produk_margin(): Top 5 products by margin value.
        top5_produk_stok(): Top 5 products with highest sales quantity.
        top_spender(): Top 5 members by spending.
        produk_favorit_per_tipe(): Favorite products grouped by member type.
        produk_favorit_per_ranting(): Favorite products grouped by branch.
        metode_bayar_per_tipe(): Payment methods grouped by member type.
        metode_bayar_per_ranting(): Payment methods grouped by branch.
        voucher_per_ranting(): Voucher usage grouped by branch.
        ongkir_per_ranting(): Shipping cost usage grouped by branch.
        top_member_voucher(): Top 5 members by voucher usage.
    """
    def __init__(self, start_date=None, end_date=None):
        self.start_date = start_date
        self.end_date = end_date
    
    def _filter_penjualan(self):
        qs = TransaksiPenjualan.objects.all()
        if self.start_date and self.end_date:
            qs = qs.filter(tanggal__range=[
                self.start_date, self.end_date], status="SELESAI")
        return qs
    
    def _filter_detail_penjualan(self):
        qs = DetailPenjualan.objects.select_related("produk")
        if self.start_date and self.end_date:
            qs = qs.filter(transaksi__tanggal__range=[
                self.start_date, self.end_date], transaksi__status="SELESAI")
        return qs
    
    # 1. Secara umum
    def total_transaksi(self):
        return self._filter_penjualan().count()
    
    def total_qty(self):
        return self._filter_detail_penjualan().aggregate(
            total=Sum("jumlah"))["total"]
    
    def total_belanja(self):
        return self._filter_penjualan().aggregate(
            total=Sum("total_harga"))["total"]
    
    def rata_rata_belanja(self):
        qs = self._filter_penjualan()
        return qs.aggregate(avg=Sum("total_harga")/Count("id_transaksi"))["avg"]
    
    # 2. Belanja dari tipe member
    def belanja_per_tipe_member(self):
        return self._filter_penjualan().values(
            "kode_member__tipe").annotate(total=Sum("total_harga"))
    
    # 3. Belanja dari ranting
    def belanja_per_ranting(self):
        return self._filter_penjualan().values(
            "kode_member__ranting").annotate(total=Sum("total_harga"))
    
    # 4. Top 5 produk terjual (qty)
    def top5_produk_qty(self):
        return self._filter_detail_penjualan().values(
            "nama_produk").annotate(total=Sum("jumlah")).order_by("-total")[:5]
    
    # 5. Top 5 produk terjual (nilai jual)
    def top5_produk_nilai(self):
        return self._filter_detail_penjualan().values(
            "nama_produk").annotate(total=Sum("subtotal")).order_by("-total")[:5]

    # 6 Metode bayar
    def metode_bayar(self):
        return self._filter_penjualan().values(
            "metode_bayar").annotate(total=Count("id_transaksi"))
    
    # 7. Transaksi paling tinggi pada 1 hari
    def transaksi_tertinggi_per_hari(self):
        return self._filter_penjualan().values("tanggal__date").annotate(
            max_harga=Max("total_harga")).order_by("-max_harga")[:1]
    
    # 8. Top 5 produk margin tertinggi
    def top5_produk_margin(self):
        qs =  Produk.objects.annotate(
            margin_value=F("harga_jual") - F(
                "harga_beli")).order_by("-margin_value")[:5]

        return [
            {"nama_produk" : p.nama_produk,
            "margin_value" : p.margin_value}
            for p in qs
        ]

    # 9. Top 5 produk stok habis
    def top5_produk_stok(self):
        qs = (DetailPenjualan.objects.filter(
            transaksi__status="SELESAI").values(
                "produk__nama_produk").annotate(total_qty=Sum(
                    "jumlah")).order_by("-total_qty")[:5])
        return [
            {"nama_produk": row["produk__nama_produk"], 
             "total_qty": row["total_qty"]} for row in qs
        ]
    
    # 10. Top spender
    def top_spender(self):
        return self._filter_penjualan(

        ).values("kode_member__nama", "kode_member__tipe", 
                 "kode_member__ranting").annotate(total=Sum(
                     "total_harga")).order_by("-total")[:5]
    
    # 11. Produk favorit berdasarkan tipe member
    def produk_favorit_per_tipe(self):
        return self._filter_detail_penjualan(
            
        ).values("transaksi__kode_member__tipe", 
                 "nama_produk").annotate(total=Sum(
                     "jumlah")).order_by("-total")[:5]
    
    # 12. Produk favorit berdasarkan ranting
    def produk_favorit_per_ranting(self):
        return self._filter_detail_penjualan(

        ).values("transaksi__kode_member__ranting", 
                 "nama_produk").annotate(total=Sum(
                     "jumlah")).order_by("-total")[:5]
    
    # 13. Metode bayar per tipe member
    def metode_bayar_per_tipe(self):
        return self._filter_penjualan(

        ).values("kode_member__tipe", 
                 "metode_bayar").annotate(total=Count("id_transaksi"))
    
    # 14. Metode bayar per ranting
    def metode_bayar_per_ranting(self):
        return self._filter_penjualan(

        ).values("kode_member__ranting", 
                 "metode_bayar").annotate(total=Count("id_transaksi"))
      
    # 15. Penggunaan voucher per ranting
    def voucher_per_ranting(self):
        return self._filter_penjualan(

        ).values("kode_member__ranting").annotate(total_voucher=Sum("voucher"))
    
    # 16. Penggunaan ongkir per ranting
    def ongkir_per_ranting(self):
        return self._filter_penjualan(

        ).values("kode_member__ranting").annotate(
            total_ongkir=Sum("ongkos_kirim"))
    
    # 17. Member dengan penggunaan voucher paling banyak
    def top_member_voucher(self):
        return self._filter_penjualan() \
            .annotate(
                member_name=Coalesce(
                    F("kode_member__nama"),
                    Value("Non-member"),
                    output_field=TextField()
                )
            ) \
            .values("member_name") \
            .annotate(total_voucher=Sum("voucher")) \
            .order_by("-total_voucher")[:5]

REPORT_REGISTRY = {
    "total_transaksi": WrappedReports.total_transaksi,
    "total_qty": WrappedReports.total_qty,
    "total_belanja": WrappedReports.total_belanja,
    "rata_rata_belanja": WrappedReports.rata_rata_belanja,
    "belanja_per_tipe_member": WrappedReports.belanja_per_tipe_member,
    "belanja_per_ranting": WrappedReports.belanja_per_ranting,
    "top5_produk_qty_terbanyak": WrappedReports.top5_produk_qty,
    "top5_produk_nilai": WrappedReports.top5_produk_nilai,
    "metode_bayar": WrappedReports.metode_bayar,
    "transaksi_tertinggi_per_hari": WrappedReports.transaksi_tertinggi_per_hari,
    "top5_produk_margin": WrappedReports.top5_produk_margin,
    "top5_produk_stok_terjual": WrappedReports.top5_produk_stok,
    "top_spender": WrappedReports.top_spender,
    "produk_favorit_per_tipe": WrappedReports.produk_favorit_per_tipe,
    "produk_favorit_per_ranting": WrappedReports.produk_favorit_per_ranting,
    "metode_bayar_per_tipe": WrappedReports.metode_bayar_per_tipe,
    "metode_bayar_per_ranting": WrappedReports.metode_bayar_per_ranting,
    "voucher_per_ranting": WrappedReports.voucher_per_ranting,
    "ongkir_per_ranting": WrappedReports.ongkir_per_ranting,
    "top_member_voucher": WrappedReports.top_member_voucher,
}
"""
REPORT_REGISTRY maps report names to WrappedReports methods.

This dictionary allows dynamic lookup and execution of reporting
functions by string key. For example, calling REPORT_REGISTRY["total_transaksi"]
will execute WrappedReports.total_transaksi.
"""