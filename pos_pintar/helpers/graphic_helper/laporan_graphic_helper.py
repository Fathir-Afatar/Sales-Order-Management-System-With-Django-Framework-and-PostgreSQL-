import calendar

import plotly.express as px
import plotly.io as pio
import plotly.graph_objects as go

from plotly.subplots import make_subplots
from plotly.offline import plot

from django.db.models import Sum, Count
from django.db.models.functions import TruncDate, TruncDay, TruncMonth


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
        df_normal.append({"month": month, "jenis": "Penjualan", "total": data["penjualan"][i]})
        df_normal.append({"month": month, "jenis": "Pembelian", "total": data["pembelian"][i]})
        df_normal.append({"month": month, "jenis": "Pengeluaran", "total": data["pengeluaran"][i]})

    fig_normal = px.line(df_normal, x="month", y="total", color="jenis", line_shape="spline",
                         title=f"Ringkasan Transaksi Tahun {year}")
    chart_normal = pio.to_html(fig_normal, full_html=False, include_plotlyjs='cdn')

    # Grafik VOID
    df_void = []
    for i, month in enumerate(data["months"]):
        df_void.append({"month": month, "jenis": "Penjualan VOID", "total": data["penjualan_void"][i]})
        df_void.append({"month": month, "jenis": "Pembelian VOID", "total": data["pembelian_void"][i]})

    fig_void = px.line(df_void, x="month", y="total", color="jenis", line_shape="spline",
                       title=f"Transaksi VOID Tahun {year}")
    chart_void = pio.to_html(fig_void, full_html=False, include_plotlyjs='cdn')

    return {"chart_normal": chart_normal, "chart_void": chart_void}

def build_helper_member_charts_ringkasan(member_tipe, member_ranting, year):
    # --- Grafik per tipe ---
    df_tipe = []
    for tipe, values in member_tipe["tipe_data"].items():
        for i, month in enumerate(member_tipe["months"]):
            df_tipe.append({"month": month, "kategori": tipe, "total": values[i]})

    fig_tipe = px.line(df_tipe, x="month", y="total", color="kategori",
                       markers=True, line_shape="spline",
                       title=f"Belanja Member per Tipe Tahun {year}")
    chart_tipe = pio.to_html(fig_tipe, full_html=False, include_plotlyjs='cdn')

    # --- Grafik per ranting ---
    df_ranting = []
    for ranting, values in member_ranting["ranting_data"].items():
        for i, month in enumerate(member_ranting["months"]):
            df_ranting.append({"month": month, "kategori": ranting, "total": values[i]})

    fig_ranting = px.line(df_ranting, x="month", y="total", color="kategori",
                          markers=True, line_shape="spline",
                          title=f"Belanja Member per Ranting Tahun {year}")
    chart_ranting = pio.to_html(fig_ranting, full_html=False, include_plotlyjs='cdn')

    return {"chart_tipe": chart_tipe, "chart_ranting": chart_ranting}


def build_helper_supplier_ringkasan_chart(data):
    df = []
    for supplier, values in data["supplier_data"].items():
        for i, month in enumerate(data["months"]):
            df.append({"month": month, "supplier": supplier, "total": values[i]})

    fig = px.line(df, x="month", y="total", color="supplier",
                  markers=True, line_shape="spline",
                  title=f"Total Pembelian per Supplier Tahun {data['year']}")
    chart = pio.to_html(fig, full_html=False, include_plotlyjs='cdn')
    return chart

def build_helper_produk_kategori_chart(data):
    df = []
    for kategori, values in data["kategori_data"].items():
        for i, month in enumerate(data["months"]):
            df.append({"month": month, "kategori": kategori, "total": values[i]})

    fig = px.line(df, x="month", y="total", color="kategori",
                  markers=True, line_shape="spline",
                  title=f"Total Penjualan per Kategori Tahun {data['year']}")
    chart = pio.to_html(fig, full_html=False, include_plotlyjs='cdn')
    return chart

def build_helper_pengeluaran_akun_chart(data):
    df = []
    for akun, info in data["akun_data"].items():
        for i, month in enumerate(data["months"]):
            df.append({"month": month, "akun": akun, "total": info["values"][i]})

    fig = px.line(df, x="month", y="total", color="akun",
                  markers=True, line_shape="spline",
                  title=f"Pengeluaran per Akun Tahun {data['year']}")
    chart = pio.to_html(fig, full_html=False, include_plotlyjs='cdn')
    return chart


def build_penjualan_charts(qs, daily_sales, periode_text):
    """
    Generate charts for sales report.

    Args:
        qs (QuerySet): TransaksiPenjualan queryset (filtered).
        daily_sales (list[dict]): Annotated daily sales data.
        periode_text (str): Label period for graphic title.
    
    Returns:
        dict: HTML strings for charts.
    """
    # Config umum untuk semua grafik
    plotly_config = {
        "displaylogo": False,  # hilangkan logo Plotly
        "modeBarButtonsToRemove": [
            "select2d", "lasso2d", "hoverCompareCartesian", "hoverClosestCartesian",
            "toggleSpikelines", "autoScale2d", "resetScale2d"
        ],
        "toImageButtonOptions": {
            "format": "png",       # format export
            "filename": "grafik_laporan",  # nama file default
            "height": 600,
            "width": 1000,
            "scale": 2             # resolusi lebih tajam
        }
    }

    chart_labels = [d["hari"].strftime("%Y-%m-%d") for d in daily_sales]
    chart_penjualan = [d["total"] for d in daily_sales]
    chart_jumlah = [d["jumlah"] for d in daily_sales]

    # Grafik 1: Trend Transaksi Harian
    fig_trend = go.Figure()
    fig_trend.add_trace(go.Scatter(
        x=chart_labels, y=chart_penjualan,
        mode="lines+markers", name="Total Penjualan",
    line=dict(shape="spline", smoothing=1.3, color="royalblue", width=2),
    marker=dict(color="darkblue")
    ))
    fig_trend.update_layout(
        yaxis=dict(tickformat=","),
        title=None,
        annotations=[
            dict(
                text="<b>Trend Transaksi Harian</b>",
                x=0.5, y=1.15, xref="paper", yref="paper",
                showarrow=False, font=dict(size=18, color="black")
            ),
            dict(
                text=periode_text,
                x=0.5, y=1.08, xref="paper", yref="paper",
                showarrow=False, font=dict(size=14, color="gray")
            )
        ],
        autosize=True,
        margin=dict(l=40, r=40, t=100, b=40), # tambah margin atas biar tidak mepet grid
        height=400,
        xaxis_title="Tanggal",
        yaxis_title="Total Penjualan (Rp)"
    )
    grafik_trend = plot(fig_trend, output_type="div", include_plotlyjs="cdn", config=plotly_config)

    # Grafik 2: Jumlah Transaksi Harian
    fig_jumlah = go.Figure()
    fig_jumlah.add_trace(go.Scatter(
        x=chart_labels, y=chart_jumlah,
        mode="lines+markers", name="Jumlah Transaksi",
        line=dict(shape="spline", smoothing=1.3, color="seagreen", width=2),
        marker=dict(color="darkgreen")
    ))
    fig_jumlah.update_layout(
        yaxis=dict(tickformat=","),
        title=None,
        annotations=[
            dict(
                text="<b>Jumlah Transaksi Harian</b>",
                x=0.5, y=1.15, xref="paper", yref="paper",
                showarrow=False, font=dict(size=18, color="black")
            ),
            dict(
                text=periode_text,
                x=0.5, y=1.08, xref="paper", yref="paper",
                showarrow=False, font=dict(size=14, color="gray")
            )
        ],
        autosize=True,
        margin=dict(l=40, r=40, t=100, b=40),
        height=400,
        xaxis_title="Tanggal",
        yaxis_title="Jumlah Transaksi"
    )
    grafik_jumlah = plot(fig_jumlah, output_type="div", include_plotlyjs='cdn', config=plotly_config)
    
    # Grafik 3, Jumlah Transaksi berdasarkan Tipe dan Ranting

    tipe_qs = qs.values("kode_member__tipe").annotate(jumlah=Count("id_transaksi"))
    chart_tipe_labels = [t["kode_member__tipe"] or "Non-Member" for t in tipe_qs]
    chart_tipe_data = [t["jumlah"] for t in tipe_qs]

    ranting_qs = qs.values("kode_member__ranting").annotate(jumlah=Count("id_transaksi"))
    chart_ranting_labels = [r["kode_member__ranting"] or "Tidak Ada" for r in ranting_qs]
    chart_ranting_data = [r["jumlah"] for r in ranting_qs]

    # buat pie chart
    fig_pie_duo = make_subplots(
        rows=1, cols=2,
        specs=[[{'type':'domain'}, {'type':'domain'}]],
        subplot_titles=("Tipe Member", "Ranting Member")
    )

    fig_pie_duo.add_trace(go.Pie(labels=chart_tipe_labels, values=chart_tipe_data, name="Tipe Member", textinfo="label+percent+value"), 1, 1)
    fig_pie_duo.add_trace(go.Pie(labels=chart_ranting_labels, values=chart_ranting_data, name="Ranting Member", textinfo="label+percent+value"), 1, 2)

    fig_pie_duo.update_layout(
        title=None,
        annotations=[
            dict(
                text="<b>Jumlah Transaksi Berdasarkan Tipe & Ranting Member</b>",
                x=0.5, y=1.18, xref="paper", yref="paper",
                showarrow=False, font=dict(size=18, color="black")
            ),
            dict(
                text=periode_text,
                x=0.5, y=1.10, xref="paper", yref="paper",
                showarrow=False, font=dict(size=14, color="gray")
            )
        ],
        autosize=True,
        margin=dict(l=40, r=40, t=120, b=40),
        height=400
    )

    grafik_pie_duo = plot(fig_pie_duo, output_type="div", include_plotlyjs='cdn', config=plotly_config)

    # Grafik 4 Jumlah transaksi berdasarkan Tipe dan Ranting

    tipe_qs_total = qs.values("kode_member__tipe").annotate(total=Sum("total_harga"))
    chart_tipe_labels_total = [t["kode_member__tipe"] or "Non-Member" for t in tipe_qs_total]
    chart_tipe_data_total = [t["total"] for t in tipe_qs_total]

    ranting_qs_total = qs.values("kode_member__ranting").annotate(total=Sum("total_harga"))
    chart_ranting_labels_total = [r["kode_member__ranting"] or "Tidak Ada" for r in ranting_qs_total]
    chart_ranting_data_total = [r["total"] for r in ranting_qs_total]

    fig_pie_duo_total = make_subplots(
        rows=1, cols=2,
        specs=[[{'type':'domain'}, {'type':'domain'}]],
        subplot_titles=("Tipe Member (Total Nilai)", "Ranting Member (Total Nilai)")
    )

    fig_pie_duo_total.add_trace(go.Pie(
        labels=chart_tipe_labels_total,
        values=chart_tipe_data_total,
        name="Tipe Member",
        textinfo="label+percent+value"
    ), 1, 1)

    fig_pie_duo_total.add_trace(go.Pie(
        labels=chart_ranting_labels_total,
        values=chart_ranting_data_total,
        name="Ranting Member",
        textinfo="label+percent+value"
    ), 1, 2)

    fig_pie_duo_total.update_layout(
        title=None,
        annotations=[
            dict(
                text="<b>Total Nilai Transaksi Berdasarkan Tipe & Ranting Member</b>",
                x=0.5, y=1.18, xref="paper", yref="paper",
                showarrow=False, font=dict(size=18, color="black")
            ),
            dict(
                text=periode_text,
                x=0.5, y=1.10, xref="paper", yref="paper",
                showarrow=False, font=dict(size=14, color="gray")
            )
        ],
        autosize=True,
        margin=dict(l=40, r=40, t=120, b=40),
        height=400
    )

    grafik_pie_duo_total = plot(fig_pie_duo_total, output_type="div", include_plotlyjs='cdn', config=plotly_config)

    # Grafik 5 Metode pembayaran
    metode_qs = qs.values("metode_bayar").annotate(total=Sum("total_harga"))
    chart_metode_labels = [m["metode_bayar"] or "Tidak Ada" for m in metode_qs]
    chart_metode_data = [m["total"] for m in metode_qs]

    fig_metode = go.Figure(data=[go.Pie(
        labels=chart_metode_labels,
        values=chart_metode_data,
        textinfo="label+percent+value",
        hole=0.3
    )])

    # Dorong chart ke bawah
    fig_metode.update_traces(
        textinfo="label+percent+value",
        rotation=90,
        domain=dict(y=[0,0.8])
    )

    fig_metode.update_layout(
        annotations=[
            dict(
                text="<b>Total Transaksi Berdasarkan Metode Pembayaran</b>",
                x=0.5, y=1.15, xref="paper", yref="paper",
                showarrow=False, font=dict(size=18, color="black")
            ),
            dict(
                text=periode_text,
                x=0.5, y=1.08, xref="paper", yref="paper",
                showarrow=False, font=dict(size=14, color="gray")
            )
        ],
        margin=dict(l=40, r=40, t=100, b=40),
        height=420
    )

    
    grafik_metode = plot(fig_metode, output_type="div", include_plotlyjs='cdn', config=plotly_config)

    return {
        "grafik_trend": grafik_trend,
        "grafik_jumlah": grafik_jumlah,
        "grafik_pie_duo": grafik_pie_duo,
        "grafik_pie_duo_total": grafik_pie_duo_total,
        "grafik_metode": grafik_metode
    }

def build_pembelian_charts(labels_harian, values_harian, periode_text, labels_mingguan, values_mingguan):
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
    plotly_config = {
        "displaylogo": False,
        "modeBarButtonsToRemove": [
            "select2d", "lasso2d", "hoverCompareCartesian", "hoverClosestCartesian",
            "toggleSpikelines", "autoScale2d", "resetScale2d"
        ],
        "toImageButtonOptions": {
            "format": "png",
            "filename": "grafik_pembelian",
            "height": 600,
            "width": 1000,
            "scale": 2
        }
    }

    # Grafik Total Pembelian Harian
    fig_harian = go.Figure()
    fig_harian.add_trace(go.Scatter(
        x=labels_harian, y=values_harian,
        mode="lines+markers", name="Total Pembelian",
        line=dict(shape="spline", smoothing=1.3, color="firebrick", width=2),
        marker=dict(color="darkred")
    ))
    fig_harian.update_layout(
        yaxis=dict(tickformat=","),
        title=None,
        annotations=[
            dict(text="<b>Total Pembelian Harian</b>", x=0.5, y=1.15, xref="paper", yref="paper",
                 showarrow=False, font=dict(size=18, color="black")),
            dict(text=periode_text, x=0.5, y=1.08, xref="paper", yref="paper",
                 showarrow=False, font=dict(size=14, color="gray"))
        ],
        margin=dict(l=40, r=40, t=100, b=40),
        height=400,
        xaxis_title="Tanggal",
        yaxis_title="Total Pembelian (Rp)"
    )
    grafik_harian = plot(fig_harian, output_type="div", include_plotlyjs="cdn", config=plotly_config)

    # Grafik Tren Mingguan
    fig_tren = go.Figure()
    fig_tren.add_trace(go.Scatter(
        x=labels_mingguan, y=values_mingguan,
        mode="lines+markers", name="Total Pembelian Mingguan",
        line=dict(shape="spline", smoothing=1.3, color="royalblue", width=2),
        marker=dict(color="darkblue")
    ))
    fig_tren.update_layout(
        yaxis=dict(tickformat=","),
        title=None,
        annotations=[
            dict(text="<b>Tren Pembelian Mingguan</b>", x=0.5, y=1.15, xref="paper", yref="paper",
                 showarrow=False, font=dict(size=18, color="black")),
            dict(text=periode_text, x=0.5, y=1.08, xref="paper", yref="paper",
                 showarrow=False, font=dict(size=14, color="gray"))
        ],
        margin=dict(l=40, r=40, t=100, b=40),
        height=400,
        xaxis_title="Periode",
        yaxis_title="Total Pembelian (Rp)"
    )
    grafik_tren = plot(fig_tren, output_type="div", include_plotlyjs='cdn', config=plotly_config)

    return {
        "grafik_harian": grafik_harian,
        "grafik_tren": grafik_tren,
    }

def build_helper_pengeluaran_per_akun_charts(per_akun):
    """
    Generate pie chart for each account's categories.
    """
    for akun in per_akun:
        labels = [k["nama_kategori"] for k in akun["kategori"]]
        values = [k["total"] for k in akun["kategori"]]
        fig = go.Figure(data=[go.Pie(
            labels=labels,
            values=values,
            textinfo="label+percent",
            hoverinfo="label+value+percent",
            marker=dict(line=dict(color="#fff", width=2))
        )])
        fig.update_layout(
            title=dict(text="Komposisi Kategori", x=0.5),
            margin=dict(t=40, b=20)
        )
        akun["grafik"] = plot(fig, output_type="div", include_plotlyjs='cdn')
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
    plotly_config = {
        "displaylogo": False,
        "modeBarButtonsToRemove": [
            "select2d","lasso2d","hoverCompareCartesian","hoverClosestCartesian",
            "toggleSpikelines","autoScale2d","resetScale2d"
        ],
        "toImageButtonOptions": {
            "format":"png","filename":"grafik_pengeluaran","height":600,"width":1000,"scale":2
        }
    }

    # Grafik line pengeluaran harian
    fig_pengeluaran = go.Figure()
    fig_pengeluaran.add_trace(go.Scatter(
        x=labels_harian, y=values_harian,
        mode="lines+markers",
        name="Per Hari",
        line=dict(color="blue", width=2, shape="spline", smoothing=1.3),
        marker=dict(color="darkblue"),
        text=values_harian,
        textposition="top center"
    ))
    fig_pengeluaran.update_layout(
        title=None,
        annotations=[
            dict(text="<b>Total Pengeluaran Harian</b>", x=0.5, y=1.15, xref="paper", yref="paper",
                 showarrow=False, font=dict(size=18, color="black")),
            dict(text=periode_text, x=0.5, y=1.07, xref="paper", yref="paper",
                 showarrow=False, font=dict(size=14, color="gray"))
        ],
        margin=dict(l=40, r=40, t=100, b=40),
        height=400,
        xaxis_title="Tanggal",
        yaxis_title="Total Pengeluaran (Rp)",
        yaxis=dict(tickformat=",")
    )
    grafik_pengeluaran = plot(fig_pengeluaran, output_type="div", include_plotlyjs="cdn", config=plotly_config)

    # Grafik per akun
    fig_per_akun = go.Figure()
    akun_map = {}
    for row in per_akun_harian:
        akun = row["category__account__name"]
        tanggal = row["tanggal"].strftime("%d/%m")
        total = row["total"]
        akun_map.setdefault(akun, {"x": [], "y": []})
        akun_map[akun]["x"].append(tanggal)
        akun_map[akun]["y"].append(total)

    for akun, series in akun_map.items():
        fig_per_akun.add_trace(go.Scatter(
            x=series["x"], y=series["y"], mode="lines+markers", name=akun
        ))

    fig_per_akun.update_layout(
        title=dict(text=f"📈 Total Pengeluaran Per Akun<br><span style='font-size:14px; color:gray'>{periode_text}</span>", x=0.5),
        xaxis_title="Tanggal",
        yaxis_title="Total Pengeluaran (Rp)",
        yaxis=dict(tickformat=","),
        height=400
    )
    grafik_per_akun = plot(fig_per_akun, output_type="div", include_plotlyjs='cdn')

    return {
        "grafik_pengeluaran": grafik_pengeluaran,
        "grafik_per_akun": grafik_per_akun
    }

def build_helper_sampah_charts(ringkasan_jenis, top_produk, top_member):
    """
    Deprecated: This function is no longer used.
    """
    if ringkasan_jenis:
        labels_jenis = [item["jenis_sampah"].title() for item in ringkasan_jenis]
        values_jenis = [item["total_volume"] for item in ringkasan_jenis]
        fig_ringkasan = go.Figure(data=[go.Pie(
            labels=labels_jenis,
            values=values_jenis,
            textinfo="label+percent+value",
            hoverinfo="label+value+percent",
            marker=dict(colors=[
                'rgba(255, 99, 132, 0.7)',
                'rgba(54, 162, 235, 0.7)',
                'rgba(255, 205, 86, 0.7)',
                'rgba(75, 192, 192, 0.7)',
                'rgba(153, 102, 255, 0.7)'
            ])
        )])
        fig_ringkasan.update_layout(
            title=dict(text="Komposisi Sampah per Jenis", x=0.5, font=dict(size=16, color="black")),
            legend=dict(orientation="h", y=-0.2),
            margin=dict(t=60, b=40)
        )
        grafik_ringkasan = plot(fig_ringkasan, output_type="div", include_plotlyjs="cdn")
    else:
        grafik_ringkasan = None

    # Bar chart produk
    colors = [
        'rgba(255, 99, 132, 0.7)',
        'rgba(54, 162, 235, 0.7)',
        'rgba(255, 205, 86, 0.7)',
        'rgba(75, 192, 192, 0.7)',
        'rgba(153, 102, 255, 0.7)',
        'rgba(255, 159, 64, 0.7)',
        'rgba(199, 199, 199, 0.7)',
        'rgba(255, 99, 71, 0.7)',
        'rgba(0, 128, 0, 0.7)',
        'rgba(0, 0, 128, 0.7)',
    ]

    fig_produk = go.Figure()

    produk_names = [p["nama_produk"] for p in top_produk]
    produk_volumes = [p["volume_sampah"] for p in top_produk]

    fig_produk.add_trace(go.Bar(
        x=produk_names,
        y=produk_volumes,
        text=produk_volumes,
        textposition="outside",
        marker=dict(color=[
            'rgba(255, 99, 132, 0.7)',
            'rgba(54, 162, 235, 0.7)',
            'rgba(255, 205, 86, 0.7)',
            'rgba(75, 192, 192, 0.7)',
            'rgba(153, 102, 255, 0.7)',
            'rgba(255, 159, 64, 0.7)',
            'rgba(199, 199, 199, 0.7)',
            'rgba(255, 99, 71, 0.7)',
            'rgba(0, 128, 0, 0.7)',
            'rgba(0, 0, 128, 0.7)',
        ][:len(produk_names)])
    ))

    fig_produk.update_layout(
        title=dict(text="Top 10 Produk Penyumbang Sampah", x=0.5, font=dict(size=16)),
        xaxis_title="Produk",
        yaxis_title="Volume Sampah",
        yaxis=dict(tickformat=","),
        margin=dict(t=60, b=40),
        height=500
    )

    grafik_produk = plot(fig_produk, output_type="div", include_plotlyjs='cdn')

    # Bar chart member
    fig_member = go.Figure()

    member_names = [m["nama_member"] for m in top_member]
    member_volumes = [m["total_sampah"] for m in top_member]

    fig_member.add_trace(go.Bar(
        x=member_names,
        y=member_volumes,
        text=member_volumes,
        textposition="outside",
        marker=dict(color="gold")
    ))

    fig_member.update_layout(
        title=dict(text="Top 10 Member Penyumbang Sampah", x=0.5, font=dict(size=16)),
        xaxis_title="Member",
        yaxis_title="Total Sampah",
        yaxis=dict(tickformat=","),
        margin=dict(t=60, b=40),
        height=500
    )
    grafik_member = plot(fig_member, output_type="div", include_plotlyjs='cdn')

    return {
        "grafik_ringkasan": grafik_ringkasan,
        "grafik_member": grafik_member,
        "grafik_produk": grafik_produk
    }

def build_helper_member_charts(data_tipe, periode_label, data_ranting):
    """
    Generate charts for member report.

    Args:
        data_tipe (list[dict]): Annotated type of member data.
        data_ranting (list[dict]): Annotated branch of member data.
        periode_label (list[dict]): Label period for graphic title.
    
    Returns:
        dict: HTML strings for charts.
    """
    # --- Line Chart per Tipe ---
    fig_tipe = go.Figure()
    tipe_list = set(d["kode_member__tipe"] for d in data_tipe)
    for tipe in tipe_list:
        data = [d for d in data_tipe if d["kode_member__tipe"] == tipe]
        fig_tipe.add_trace(go.Scatter(
            x=[d["tgl"].strftime("%Y-%m-%d") for d in data],
            y=[d["jumlah_transaksi"] for d in data],
            mode="lines+markers",
            line_shape="spline",
            name=f"Tipe {tipe}"
        ))

    fig_tipe.update_layout(
        title=dict(
            text=f"📈 Jumlah Transaksi per Tipe Member ({periode_label})",
            x=0.5 
        ),
        xaxis_title="Tanggal",
        yaxis_title="Jumlah Transaksi (Rp)"
    )

    grafik_tipe = plot(fig_tipe, output_type="div", include_plotlyjs='cdn')

    # --- Line Chart per Ranting ---
    fig_ranting = go.Figure()
    ranting_list = set(d["kode_member__ranting"] for d in data_ranting)
    for ranting in ranting_list:
        data = [d for d in data_ranting if d["kode_member__ranting"] == ranting]
        fig_ranting.add_trace(go.Scatter(
            x=[d["tgl"].strftime("%Y-%m-%d") for d in data],
            y=[d["jumlah_transaksi"] for d in data],
            mode="lines+markers",
            line_shape="spline",
            name=f"Ranting {ranting}"
        ))
    fig_ranting.update_layout(
        title=dict(
            text=f"📊 Jumlah Transaksi per Ranting Member ({periode_label})",
            x=0.5
        ),
        xaxis_title="Tanggal",
        yaxis_title="Jumlah Transaksi (Rp)"
    )
    grafik_ranting = plot(fig_ranting, output_type="div", include_plotlyjs='cdn')

    return{
        "grafik_tipe": grafik_tipe,
        "grafik_ranting": grafik_ranting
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

    all_days = pd.date_range(start=start_date, end=end_date, freq="D")
    df_all = pd.DataFrame({"hari": all_days, "total": 0})

    df_chart = pd.DataFrame(list(transaksi_per_hari))
    if not df_chart.empty and "hari" in df_chart.columns:
        df_chart["hari"] = pd.to_datetime(df_chart["hari"]).dt.tz_localize(None)
    else:
        df_chart = pd.DataFrame(columns=["hari", "total"])

    df_chart = pd.concat([df_all, df_chart]).groupby("hari", as_index=False).sum()

    if not df_chart.empty:
        fig = px.line(
            df_chart,
            x="hari",
            y="total",
            markers=True,
            title=f"Jumlah Transaksi per Hari ({bulan_filter})",
            line_shape="spline"
        )
        grafik_html = mark_safe(fig.to_html(full_html=False))
    else:
        grafik_html = "<p>Tidak ada transaksi di bulan ini.</p>"

    # --- Heatmap kalender ---
    tanggal_transaksi = [t.date() for t in qs_transaksi.values_list("tanggal", flat=True)]
    tanggal_set = {t.strftime("%Y-%m-%d") for t in tanggal_transaksi}
    cal = calendar.monthcalendar(tahun, bulan)
    tanggal_dict = {t.day: True for t in tanggal_transaksi}

    return {
        "grafik_html": grafik_html,
        "tanggal_set": tanggal_set,
        "cal": cal,
        "tanggal_dict": tanggal_dict,
    }

def build_helper_produk_charts(qs,data_jual, data_qty, start_date):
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

    fig_jual = go.Figure()
    fig_jual.add_trace(go.Scatter(
        x=[d["transaksi__tanggal__date"].strftime("%Y-%m-%d") for d in data_jual],
        y=[d["total"] for d in data_jual],
        mode="lines+markers",
        line_shape="spline",
        name="Total Penjualan (Harga Jual)"
    ))
    fig_jual.update_layout(
        title=dict(text=f"📈 Total Penjualan Produk ({start_date.strftime('%B %Y')})", x=0.5),
        xaxis_title="Tanggal",
        yaxis_title="Total Penjualan (Rp)"
    )
    grafik_jual = plot(fig_jual, output_type="div", include_plotlyjs='cdn')


    fig_qty = go.Figure()
    fig_qty.add_trace(go.Scatter(
        x=[d["transaksi__tanggal__date"].strftime("%Y-%m-%d") for d in data_qty],
        y=[d["total"] for d in data_qty],
        mode="lines+markers",
        line_shape="spline",
        name="Qty Produk Terjual"
    ))
    fig_qty.update_layout(
        title=dict(text=f"📊 Qty Produk Terjual ({start_date.strftime('%B %Y')})", x=0.5),
        xaxis_title="Tanggal",
        yaxis_title="Jumlah Produk"
    )
    grafik_qty = plot(fig_qty, output_type="div", include_plotlyjs='cdn')

    return {
        "grafik_jual": grafik_jual,
        "grafik_qty": grafik_qty,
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

    all_days = pd.date_range(start=start_date, end=end_date, freq="D")
    df_all = pd.DataFrame({"hari": all_days, "total": 0})

    df_chart = pd.DataFrame(list(transaksi_per_hari))
    if not df_chart.empty and "hari" in df_chart.columns:
        df_chart["hari"] = pd.to_datetime(df_chart["hari"]).dt.tz_localize(None)
    else:
        df_chart = pd.DataFrame(columns=["hari", "total"])

    df_chart = pd.concat([df_all, df_chart]).groupby("hari", as_index=False).sum()

    if not df_chart.empty:
        fig = px.line(
            df_chart,
            x="hari",
            y="total",
            markers=True,
            title=f"Jumlah Transaksi Produk per Hari ({bulan_filter})",
            line_shape="spline"
        )
        grafik_html = mark_safe(fig.to_html(full_html=False))
    else:
        grafik_html = "<p>Tidak ada transaksi di bulan ini.</p>"

    # --- Heatmap kalender ---
    tanggal_transaksi = [t.date() for t in qs_transaksi.values_list("transaksi__tanggal", flat=True)]
    tanggal_set = {t.strftime("%Y-%m-%d") for t in tanggal_transaksi}
    cal = calendar.monthcalendar(tahun, bulan)
    tanggal_dict = {t.day: True for t in tanggal_transaksi}

    return {
        "grafik_html": grafik_html,
        "tanggal_set": tanggal_set,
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
    fig_total = go.Figure()
    fig_total.add_trace(go.Scatter(
        x=[d["hari"].strftime("%Y-%m-%d") for d in df_total if d["hari"]],
        y=[d["total"] for d in df_total],
        mode="lines+markers",
        line_shape="spline",
        name="Total Pembelian"
    ))
    fig_total.update_layout(
        title=dict(text=f"📈 Pembelian Berdasarkan Total Transaksi ({start_date.strftime('%B %Y')})", x=0.5),
        xaxis_title="Tanggal",
        yaxis_title="Total Pembelian (Rp)"
    )
    grafik_total_html = plot(fig_total, output_type="div", include_plotlyjs='cdn')

    # Grafik qty terbeli
    fig_qty = go.Figure()
    fig_qty.add_trace(go.Scatter(
        x=[d["hari"].strftime("%Y-%m-%d") for d in data_qty if d.get("hari")],
        y=[d["qty"] or 0 for d in data_qty],
        mode="lines+markers",
        line_shape="spline",
        name="Qty Terbeli"
    ))
    fig_qty.update_layout(
        title=dict(text=f"📊 Pembelian Berdasarkan Qty ({start_date.strftime('%B %Y')})", x=0.5),
        xaxis_title="Tanggal",
        yaxis_title="Qty"
    )
    grafik_qty_html = plot(fig_qty, output_type="div", include_plotlyjs=False)
    return {
        "grafik_total_html": grafik_total_html,
        "grafik_qty_html": grafik_qty_html,
    }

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

    all_days = pd.date_range(start=start_date, end=end_date, freq="D")
    df_all = pd.DataFrame({"hari": all_days, "total": 0})

    df_chart = pd.DataFrame(list(transaksi_per_hari))
    if not df_chart.empty and "hari" in df_chart.columns:
        df_chart["hari"] = pd.to_datetime(df_chart["hari"]).dt.tz_localize(None)
    else:
        df_chart = pd.DataFrame(columns=["hari", "total"])

    df_chart = pd.concat([df_all, df_chart]).groupby("hari", as_index=False).sum()

    if not df_chart.empty:
        fig = px.line(
            df_chart,
            x="hari",
            y="total",
            markers=True,
            title=f"Total Pembelian Supplier per Hari ({bulan_filter})",
            line_shape="spline"
        )
        grafik_html = mark_safe(fig.to_html(full_html=False))
    else:
        grafik_html = "<p>Tidak ada transaksi di bulan ini.</p>"

    # --- Heatmap kalender ---
    tanggal_transaksi = list(qs_transaksi.values_list("pembelian__tanggal", flat=True))
    tanggal_set = {t.strftime("%Y-%m-%d") for t in tanggal_transaksi}
    cal = calendar.monthcalendar(tahun, bulan)
    tanggal_dict = {t.day: True for t in tanggal_transaksi}

    return {
        "grafik_html": grafik_html,
        "tanggal_set": tanggal_set,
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
    plotly_config = {
        "displaylogo": False,
        "modeBarButtonsToRemove": [
            "select2d","lasso2d","hoverCompareCartesian","hoverClosestCartesian",
            "toggleSpikelines","autoScale2d","resetScale2d"
        ],
        "toImageButtonOptions": {
            "format":"png","filename":"grafik_stok","height":600,"width":1000,"scale":2
        }
    }

    labels_top10 = [d["produk__nama_produk"] for d in top10]
    data_masuk = [d["total_masuk"] for d in top10]
    data_keluar = [d["total_keluar"] for d in top10]

    # Grafik Top 10 Barang (grouped bar)
    fig_top10 = go.Figure()
    # Bar Masuk
    fig_top10.add_trace(go.Bar(
        x=labels_top10, y=data_masuk,
        name="Masuk",
        marker=dict(color="cornflowerblue"),
        text=data_masuk,                # tampilkan nilai
        textposition="outside"          # posisi angka di luar batang
    ))

    # Bar Keluar
    fig_top10.add_trace(go.Bar(
        x=labels_top10, y=data_keluar,
        name="Keluar",
        marker=dict(color="crimson"),
        text=data_keluar,
        textposition="outside"
    ))

    fig_top10.update_layout(
        barmode="group",  # grouped bar
        title=None,
        annotations=[
            dict(text="<b>Top 10 Barang dengan Pergerakan Tertinggi</b>",
                x=0.5, y=1.15, xref="paper", yref="paper",
                showarrow=False, font=dict(size=18, color="black")),
            dict(text=periode_text,
                x=0.5, y=1.08, xref="paper", yref="paper",
                showarrow=False, font=dict(size=14, color="gray"))
        ],
        margin=dict(l=40, r=40, t=100, b=40),
        height=500,
        xaxis_title="Produk",
        yaxis_title="Jumlah",
        yaxis=dict(tickformat=",")  # angka dengan pemisah ribuan
    )

    grafik_top10 = plot(fig_top10, output_type="div", include_plotlyjs="cdn", config=plotly_config)

    labels_rusak = [d["produk__nama_produk"] for d in top10_rusak]
    data_rusak = [d["total_rusak"] for d in top10_rusak]

    fig_rusak = go.Figure()
    fig_rusak.add_trace(go.Bar(
        x=labels_rusak, y=data_rusak,
        name="Rusak",
        marker=dict(color="darkslategrey"),
        text=data_rusak,
        textposition="outside"
    ))
    fig_rusak.update_layout(
        title="Top 10 Produk Rusak",
        margin=dict(l=40, r=40, t=100, b=40),
        height=500,
        xaxis_title="Produk",
        yaxis_title="Jumlah",
        yaxis=dict(tickformat=",")
    )
    grafik_rusak = plot(fig_rusak, output_type="div", include_plotlyjs="cdn", config=plotly_config)

    labels_kantor = [d["produk__nama_produk"] for d in top10_kantor]
    data_kantor = [d["total_kantor"] for d in top10_kantor]
    fig_kantor = go.Figure()
    fig_kantor.add_trace(go.Bar(
        x=labels_kantor, y=data_kantor,
        name="Kantor",
        marker=dict(color="olivedrab"),
        text=data_kantor,
        textposition="outside"
    ))
    fig_kantor.update_layout(
        title="Top 10 Produk Kantor",
        margin=dict(l=40, r=40, t=100, b=40),
        height=500,
        xaxis_title="Produk",
        yaxis_title="Jumlah",
        yaxis=dict(tickformat=",")
    )
    grafik_kantor = plot(fig_kantor, output_type="div", include_plotlyjs="cdn", config=plotly_config)

    labels_return = [d["produk__nama_produk"] for d in top10_return]
    data_return = [d["total_return"] for d in top10_return]
    fig_return = go.Figure()
    fig_return.add_trace(go.Bar(
        x=labels_return, y=data_return,
        name="Return",
        marker=dict(color="forestgreen"),
        text=data_return,
        textposition="outside"
    ))
    fig_return.update_layout(
        title="Top 10 Produk Return",
        margin=dict(l=40, r=40, t=100, b=40),
        height=500,
        xaxis_title="Produk",
        yaxis_title="Jumlah",
        yaxis=dict(tickformat=",")
    )
    grafik_return = plot(fig_return, output_type="div", include_plotlyjs="cdn", config=plotly_config)

    return {
        "grafik_top10": grafik_top10,
        "grafik_rusak": grafik_rusak,
        "grafik_kantor": grafik_kantor,
        "grafik_return": grafik_return,
    }