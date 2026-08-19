function renderSupplierDetailChart(data) {
  Plotly.newPlot('chartSupplierDetail', [{
    x: data.labels,
    y: data.values,
    type: 'scatter',
    mode: 'lines+markers',
    name: 'Total Pembelian',
    line: { shape: 'spline', color: 'royalblue', width: 2 },
    marker: { color: 'darkblue' }
  }], {
    title: { text: `Total Pembelian Supplier per Hari (${data.periode_text})`, font: { size: 18 } },
    xaxis: { title: 'Tanggal' },
    yaxis: { title: 'Total (Rp)', tickformat: ',' },
    margin: { t: 80 }
  });
}
