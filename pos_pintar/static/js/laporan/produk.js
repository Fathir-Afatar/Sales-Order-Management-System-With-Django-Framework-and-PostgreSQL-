function renderProdukJualChart(data) {
  Plotly.newPlot('chartProdukJual', [{
    x: data.labels_jual,
    y: data.values_jual,
    type: 'scatter',
    mode: 'lines+markers',
    name: 'Total Rupiah',
    line: { shape: 'spline', color: 'royalblue', width: 2 },
    marker: { color: 'darkblue' }
  }], {
    title: { text: `Total Penjualan Harian (${data.periode_text})`, font: { size: 18 } },
    xaxis: { title: 'Tanggal' },
    yaxis: { title: 'Total Penjualan (Rp)', tickformat: ',' },
    margin: { t: 80 }
  });
}

function renderProdukQtyChart(data) {
  Plotly.newPlot('chartProdukQty', [{
    x: data.labels_qty,
    y: data.values_qty,
    type: 'scatter',
    mode: 'lines+markers',
    name: 'Quantity',
    line: { shape: 'spline', color: 'seagreen', width: 2 },
    marker: { color: 'darkgreen' }
  }], {
    title: { text: `Jumlah Produk Terjual Harian (${data.periode_text})`, font: { size: 18 } },
    xaxis: { title: 'Tanggal' },
    yaxis: { title: 'Jumlah Terjual', tickformat: ',' },
    margin: { t: 80 }
  });
}
