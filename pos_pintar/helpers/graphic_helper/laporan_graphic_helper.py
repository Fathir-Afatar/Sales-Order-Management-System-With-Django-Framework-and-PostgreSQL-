# Standard library
import calendar
from decimal import Decimal
from datetime import timedelta

# Third-party
import plotly.express as px
import plotly.io as pio
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from plotly.offline import plot

# Django
from django.db.models import Sum, Count
from django.db.models.functions import TruncDate, TruncDay, TruncMonth


def decimal_to_float(val):
    if isinstance(val, Decimal):
        return float(val)
    return val

def build_ringkasan_charts(data, year):
    """
    Generate charts for transaction summary and void.

    Args:
        data (dict): Dictionary with totals for penjualan, pembelian, pengeluaran, void.

    Returns:
        dict: HTML strings for charts.
    """
    # Grafik utama: penjualan, pembelian, pengeluaran
    df_normal = []
    for i, month in enumerate(data["months"]):
        df_normal.append({"month": month, "jenis": "Penjualan", "total": decimal_to_float(data["penjualan"][i])})
        df_normal.append({"month": month, "jenis": "Pembelian", "total": decimal_to_float(data["pembelian"][i])})
        df_normal.append({"month": month, "jenis": "Pengeluaran", "total": decimal_to_float(data["pengeluaran"][i])})

    # Grafik VOID
    df_void = []
    for i, month in enumerate(data["months"]):
        df_void.append({"month": month, "jenis": "Penjualan VOID", "total": decimal_to_float(data["penjualan_void"][i])})
        df_void.append({"month": month, "jenis": "Pembelian VOID", "total": decimal_to_float(data["pembelian_void"][i])})

    return {"chart_normal": df_normal, "chart_void": df_void, "year": year}

def build_helper_member_charts_ringkasan(member_tipe, member_ranting, year):
    # --- Grafik per tipe ---
    df_tipe = []
    for tipe, values in member_tipe["tipe_data"].items():
        for i, month in enumerate(member_tipe["months"]):
            df_tipe.append({"month": month, "kategori": tipe, "total": decimal_to_float(values[i])})

    # --- Grafik per ranting ---
    df_ranting = []
    for ranting, values in member_ranting["ranting_data"].items():
        for i, month in enumerate(member_ranting["months"]):
            df_ranting.append({"month": month, "kategori": ranting, "total": decimal_to_float(values[i])})

    return {"chart_tipe": df_tipe, "chart_ranting": df_ranting, "year": year}


def build_helper_supplier_ringkasan_chart(data):
    df = []
    for supplier, values in data["supplier_data"].items():
        for i, month in enumerate(data["months"]):
            df.append({"month": month, "supplier": supplier, "total": decimal_to_float(values[i])})

    return df

def build_helper_produk_kategori_chart(data):
    df = []
    for kategori, values in data["kategori_data"].items():
        for i, month in enumerate(data["months"]):
            df.append({"month": month, "kategori": kategori, "total": decimal_to_float(values[i])})

    return df

def build_helper_pengeluaran_akun_chart(data):
    df = []
    for akun, info in data["akun_data"].items():
        for i, month in enumerate(data["months"]):
            df.append({"month": month, "akun": akun, "total": decimal_to_float(info["values"][i])})
    return df


def build_penjualan_charts(qs, daily_sales, periode_text):
    """
    Generate dict type of data, for rendering graphic using JS.

    Args:
        data (dict): Dictionary with totals for member based on type and branch
        payment method.
    Returns:
        dict: HTML strings for charts.
    """

    chart_labels = [d["hari"].strftime("%Y-%m-%d") for d in daily_sales]
    chart_penjualan = [float(d["total"]) for d in daily_sales]
    chart_jumlah = [int(d["jumlah"]) for d in daily_sales]

    # Tipe & ranting jumlah
    tipe_qs = qs.values("kode_member__tipe").annotate(jumlah=Count("id_transaksi"))
    ranting_qs = qs.values("kode_member__ranting").annotate(jumlah=Count("id_transaksi"))

    # Tipe & ranting total nilai
    tipe_qs_total = qs.values("kode_member__tipe").annotate(total=Sum("total_harga"))
    ranting_qs_total = qs.values("kode_member__ranting").annotate(total=Sum("total_harga"))

    # Metode pembayaran
    metode_qs = qs.values("metode_bayar").annotate(total=Sum("total_harga"))

    return {
        "labels": chart_labels,
        "penjualan": chart_penjualan,
        "jumlah": chart_jumlah,
        "periode_text": periode_text,
        "tipe_labels": [t["kode_member__tipe"] or "Non-Member" for t in tipe_qs],
        "tipe_jumlah": [t["jumlah"] for t in tipe_qs],
        "ranting_labels": [r["kode_member__ranting"] or "Tidak Ada" for r in ranting_qs],
        "ranting_jumlah": [r["jumlah"] for r in ranting_qs],
        "tipe_labels_total": [t["kode_member__tipe"] or "Non-Member" for t in tipe_qs_total],
        "tipe_total": [float(t["total"]) for t in tipe_qs_total],
        "ranting_labels_total": [r["kode_member__ranting"] or "Tidak Ada" for r in ranting_qs_total],
        "ranting_total": [float(r["total"]) for r in ranting_qs_total],
        "metode_labels": [m["metode_bayar"] or "Tidak Ada" for m in metode_qs],
        "metode_total": [float(m["total"]) for m in metode_qs],
    }

def build_pembelian_charts(labels_harian, values_harian, periode_text, 
                           labels_mingguan, values_mingguan):
    """
    Generate charts for purchase report.

    Args:
        labels_harian (list[dict]): Label period daily for graphic title.
        values_harian (list[dict]): Annotated daily sales data.
        periode_text (str): Label period for graphic title.
        labels_mingguan (list[dict]): Label period weekly for graphic title.
        values_mingguan (list[dict]): Annotated weekly sales data.
    
    Returns:
        dict: HTML strings for charts.
    """

    return {
        "labels_harian": labels_harian,
        "values_harian": [float(v) for v in values_harian],
        "labels_mingguan": labels_mingguan,
        "values_mingguan": [float(v) for v in values_mingguan],
        "periode_text": periode_text
    }

def build_helper_pengeluaran_per_akun_charts(per_akun):
    """
    Generate pie chart for each account's categories.
    """
    for akun in per_akun:
        akun["labels"] = [k["nama_kategori"] for k in akun["kategori"]]
        akun["values"] = [float(k["total"]) for k in akun["kategori"]]
    return per_akun

def build_helper_pengeluaran_harian_charts(labels_harian, values_harian, periode_text, per_akun_harian):
    """
    Generate charts for purchase report.

    Args:
        labels_harian (list[dict]): Label period daily for graphic title.
        values_harian (list[dict]): Annotated daily sales data.
        periode_text (str): Label period for graphic title.
        labels_mingguan (list[dict]): Label period weekly for graphic title.
        values_mingguan (list[dict]): Annotated weekly sales data.
    
    Returns:
        dict: HTML strings for charts.
    """
    # Config toolbar seragam

    return {
        "labels_harian": labels_harian,
        "values_harian": [float(v) for v in values_harian],
        "periode_text": periode_text,
        "per_akun_harian": per_akun_harian
    }

def build_helper_sampah_charts(ringkasan_jenis, top_produk, top_member):
    """
    Deprecated: This function is no longer used.
    """

    return {
        "ringkasan_labels": [item["jenis_sampah"].title() for item in ringkasan_jenis],
        "ringkasan_values": [float(item["total_volume"]) for item in ringkasan_jenis],
        "produk_labels": [p["nama_produk"] for p in top_produk],
        "produk_values": [float(p["volume_sampah"]) for p in top_produk],
        "member_labels": [m["nama_member"] for m in top_member],
        "member_values": [float(m["total_sampah"]) for m in top_member],
    }

def build_helper_member_charts(data_tipe, periode_label, data_ranting, start_date, end_date):
    """
    Generate charts for member report.

    Args:
        data_tipe (list[dict]): Annotated type of member data.
        data_ranting (list[dict]): Annotated branch of member data.
        periode_label (list[dict]): Label period for graphic title.
    
    Returns:
        dict: HTML strings for charts.
    """
    # buat list semua tanggal dalam periode
    all_dates = []
    d = start_date
    while d <= end_date:
        all_dates.append(d)
        d += timedelta(days=1)

    ranting_dict = {}
    for item in data_ranting:
        ranting = item["kode_member__ranting"]
        if ranting not in ranting_dict:
            ranting_dict[ranting] = {}
        ranting_dict[ranting][item["tgl"]] = float(item["total"])

    # isi nilai 0 untuk tanggal yang tidak ada
    for ranting, values in ranting_dict.items():
        x = [d.strftime("%d/%m") for d in all_dates]
        y = [values.get(d, 0) for d in all_dates]
        ranting_dict[ranting] = {"x": x, "y": y}

    # tipe sama persis
    tipe_dict = {}
    for item in data_tipe:
        tipe = item["kode_member__tipe"]
        if tipe not in tipe_dict:
            tipe_dict[tipe] = {}
        tipe_dict[tipe][item["tgl"]] = float(item["total"])
    for tipe, values in tipe_dict.items():
        x = [d.strftime("%d/%m") for d in all_dates]
        y = [values.get(d, 0) for d in all_dates]
        tipe_dict[tipe] = {"x": x, "y": y}

    return {
        "tipe_traces": tipe_dict,
        "ranting_traces": ranting_dict,
        "periode_text": periode_label
    }

def build_helper_member_detail_chart(qs_transaksi, start_date, end_date, pd, bulan_filter, mark_safe, tahun, bulan):
    """
    Generate charts for detail per member report.

    Args:
        qs_transaksi (QuerySet): TransaksiPenjualan queryset (filtered).
        start_date: Start date of transaction per member.
        end_date: Start date of transaction per member.
        pd : Pandas, excel package
        bulan_filter: month filter for display per month report
        mark_safe: Django built in mark safe for string.
        tahun: Year
        bulan: Month

    Returns:
        dict: HTML strings for charts.
    """
    # --- Line chart transaksi per hari ---
    transaksi_per_hari = (qs_transaksi
        .annotate(hari=TruncDay("tanggal"))
        .values("hari")
        .annotate(total=Sum("total_harga"))
        .order_by("hari"))

    labels = [t["hari"].strftime("%d/%m") for t in transaksi_per_hari]
    values = [float(t["total"]) for t in transaksi_per_hari]

    # --- Heatmap kalender ---
    tanggal_transaksi = [t.date() for t in qs_transaksi.values_list("tanggal", flat=True)]
    tanggal_set = {t.strftime("%Y-%m-%d"): True for t in tanggal_transaksi}
    cal = calendar.monthcalendar(tahun, bulan)
    tanggal_dict = {t.day: True for t in tanggal_transaksi}

    return {
        "labels": labels,
        "values": values,
        "periode_text": f"{start_date.strftime('%d %B %Y')} s/d {end_date.strftime('%d %B %Y')}",
        "tanggal_set": list(tanggal_set),
        "cal": cal,
        "tanggal_dict": tanggal_dict,
    }

def build_helper_produk_charts(qs,data_jual, data_qty, start_date, end_date):
    """
    Generate charts for produk report.

    Args:
        qs (QuerySet): TransaksiPenjualan queryset (filtered).
        data_jual: sales data from qs.
        data_qty: quantity data of produk from qs
        start_date: Start date of transaction per produk.

    Returns:
        dict: HTML strings for charts.
    """
    labels = [item["transaksi__tanggal__date"].strftime("%d/%m") for item in data_jual]
    values_jual = [float(item["total"]) for item in data_jual]

    labels_qty = [item["transaksi__tanggal__date"].strftime("%d/%m") for item in data_qty]
    values_qty = [float(item["total"]) for item in data_qty]

    return {
        "labels_jual": labels,
        "values_jual": values_jual,
        "labels_qty": labels_qty,
        "values_qty": values_qty,
        "periode_text": f"{start_date.strftime('%d %B %Y')} s/d {end_date.strftime('%d %B %Y')}",
    }

def build_helper_produk_detail_charts(qs_transaksi, start_date, end_date, pd, bulan_filter, mark_safe, tahun, bulan):
    """
    Generate charts for detail per produk report.

    Args:
        qs_transaksi (QuerySet): TransaksiPenjualan queryset (filtered).
        start_date: Start date of transaction per produk.
        end_date: Start date of transaction per produk.
        pd : Pandas, excel package
        bulan_filter: month filter for display per month report
        mark_safe: Django built in mark safe for string.
        tahun: Year
        bulan: Month

    Returns:
        dict: HTML strings for charts.
    """
    # --- Line chart jumlah transaksi per hari ---
    transaksi_per_hari = (qs_transaksi
        .annotate(hari=TruncDay("transaksi__tanggal"))
        .values("hari")
        .annotate(total=Sum("subtotal"))
        .order_by("hari"))

    labels = [t["hari"].strftime("%d/%m") for t in transaksi_per_hari]
    values = [float(t["total"]) for t in transaksi_per_hari]

    # --- Heatmap kalender ---
    tanggal_transaksi = [t.date() for t in qs_transaksi.values_list("transaksi__tanggal", flat=True)]
    tanggal_set = {t.strftime("%Y-%m-%d") for t in tanggal_transaksi}
    cal = calendar.monthcalendar(tahun, bulan)
    tanggal_dict = {t.day: True for t in tanggal_transaksi}

    return {
        "labels": labels,
        "values": values,
        "periode_text": f"{start_date.strftime('%d %B %Y')} s/d {end_date.strftime('%d %B %Y')}",
        "cal": cal,
        "tanggal_dict": tanggal_dict,
    }

def build_helper_supplier_charts(df_total, start_date, data_qty):
    """
    Generate charts for supplier report.

    Args:
        df_total (dict): list about transaction on Supplier 
        data_qty (dict): list about transaction qty by Supplier
        start_date: Start date of transaction per supplier.

    Returns:
        dict: HTML strings for charts.
    """
    labels_total = [row["hari"].strftime("%d/%m") for row in df_total]
    values_total = [float(row["total"]) for row in df_total]

    labels_qty = [row["hari"].strftime("%d/%m") for row in data_qty]
    values_qty = [float(row["qty"]) for row in data_qty]

    return {
        "labels_total": labels_total,
        "values_total": values_total,
        "labels_qty": labels_qty,
        "values_qty": values_qty,
        "periode_text": start_date.strftime("%B %Y")}

def build_helper_supplier_detail_charts(qs_transaksi, start_date, end_date, pd, bulan_filter, mark_safe, tahun, bulan):
    """
    Generate charts for detail per supplier report.

    Args:
        qs_transaksi (QuerySet): TransaksiPembelian queryset (filtered).
        start_date: Start date of transaction per supplier.
        end_date: Start date of transaction per supplier.
        pd : Pandas, excel package
        bulan_filter: month filter for display per month report
        mark_safe: Django built in mark safe for string.
        tahun: Year
        bulan: Month

    Returns:
        dict: HTML strings for charts.
    """
    # --- Line chart total pembelian per hari ---
    transaksi_per_hari = (qs_transaksi
        .annotate(hari=TruncDay("pembelian__tanggal"))
        .values("hari")
        .annotate(total=Sum("total"))
        .order_by("hari"))

    labels = [t["hari"].strftime("%d/%m") for t in transaksi_per_hari]
    values = [float(t["total"]) for t in transaksi_per_hari]

    # --- Heatmap kalender ---
    tanggal_transaksi = list(qs_transaksi.values_list("pembelian__tanggal", flat=True))
    tanggal_set = {t.strftime("%Y-%m-%d") for t in tanggal_transaksi}
    cal = calendar.monthcalendar(tahun, bulan)
    tanggal_dict = {t.day: True for t in tanggal_transaksi}

    return {
        "labels": labels,
        "values": values,
        "periode_text": f"{bulan_filter}",
        "cal": cal,
        "tanggal_dict": tanggal_dict,
    }

def build_helper_stok_charts(top10, periode_text, top10_rusak, top10_kantor, top10_return):
    """
    Generate charts for stock movement.

    Args:
        top10 (dict): Filtered the most top 10 stock movement.
        top10_rusak (dict): Filtered the most top 10 stock movement by "broken".
        top10_kantor (dict): Filtered the most top 10 stock movement by "office use".
        top10_return (dict): Filtered the most top 10 stock movement by "return to supplier".
        periode_text (str): Label period for graphic title.
    
    Returns:
        dict: HTML strings for charts.
    """

    labels_top10 = [d["produk__nama_produk"] for d in top10]
    data_masuk = [d["total_masuk"] for d in top10]
    data_keluar = [d["total_keluar"] for d in top10]


    labels_rusak = [d["produk__nama_produk"] for d in top10_rusak]
    data_rusak = [d["total_rusak"] for d in top10_rusak]

    labels_kantor = [d["produk__nama_produk"] for d in top10_kantor]
    data_kantor = [d["total_kantor"] for d in top10_kantor]

    labels_return = [d["produk__nama_produk"] for d in top10_return]
    data_return = [d["total_return"] for d in top10_return]

    return {
        "labels_top10": labels_top10,
        "data_masuk": data_masuk,
        "data_keluar": data_keluar,
        "labels_rusak": labels_rusak,
        "data_rusak": data_rusak,
        "labels_kantor": labels_kantor,
        "data_kantor": data_kantor,
        "labels_return": labels_return,
        "data_return": data_return,
        "periode_text": periode_text,
    }