from django.shortcuts import render
from pos_pintar.models.transaksi import TransaksiPenjualan, DetailPenjualan
from .penjualan_views import generate_flat_rows

def form_penjualan(request):
    penjualan_list = TransaksiPenjualan.objects.all()
    final_rows = []

    if request.method == "POST":
        selected_ids = request.POST.getlist("penjualan_id")

        # kumpulkan semua rows asli dan hpp
        asli_rows, hpp_rows = [], []
        for tid in selected_ids:
            transaksi = TransaksiPenjualan.objects.get(id_transaksi=tid)
            detail_list = DetailPenjualan.objects.filter(transaksi=transaksi)
            flat_rows = generate_flat_rows(transaksi, detail_list)

            # pisahkan baris asli vs hpp
            for r in flat_rows:
                if "hpp" in r["text"]:
                    hpp_rows.append(r)
                else:
                    asli_rows.append(r)

        # gabungkan: baris asli dulu, lalu baris hpp
        final_rows = asli_rows + hpp_rows

    return render(request, "form/form_penjualan.html", {
        "penjualan_list": penjualan_list,
        "final_rows": final_rows,
    })

