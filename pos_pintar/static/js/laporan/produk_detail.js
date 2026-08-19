function renderProdukDetailChart(data) {
  Plotly.newPlot('chartProdukDetail', [{
    x: data.labels,
    y: data.values,
    type: 'scatter',
    mode: 'lines+markers',
    name: 'Total Transaksi',
    line: { shape: 'spline', color: 'royalblue', width: 2 },
    marker: { color: 'darkblue' }
  }], {
    title: { text: `Jumlah Transaksi Produk per Hari (${data.periode_text})`, font: { size: 18 } },
    xaxis: { title: 'Tanggal' },
    yaxis: { title: 'Total Transaksi (Rp)', tickformat: ',' },
    margin: { t: 80 }
  });
}
