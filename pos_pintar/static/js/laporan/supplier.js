function renderSupplierTotalChart(data) {
  Plotly.newPlot('chartSupplierTotal', [{
    x: data.labels_total,
    y: data.values_total,
    type: 'scatter',
    mode: 'lines+markers',
    name: 'Total Rupiah',
    line: { shape: 'spline', color: 'royalblue', width: 2 },
    marker: { color: 'darkblue' }
  }], {
    title: { text: `Total Pembelian Supplier (${data.periode_text})`, font: { size: 18 } },
    xaxis: { title: 'Tanggal' },
    yaxis: { title: 'Total (Rp)', tickformat: ',' },
    margin: { t: 80 }
  });
}

function renderSupplierQtyChart(data) {
  Plotly.newPlot('chartSupplierQty', [{
    x: data.labels_qty,
    y: data.values_qty,
    type: 'scatter',
    mode: 'lines+markers',
    name: 'Quantity',
    line: { shape: 'spline', color: 'seagreen', width: 2 },
    marker: { color: 'darkgreen' }
  }], {
    title: { text: `Jumlah Produk Supplier (${data.periode_text})`, font: { size: 18 } },
    xaxis: { title: 'Tanggal' },
    yaxis: { title: 'Jumlah Produk', tickformat: ',' },
    margin: { t: 80 }
  });
}
