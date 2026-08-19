function renderPembelianHarianChart(data) {
  Plotly.newPlot('chartPembelianHarian', [{
    x: data.labels_harian,
    y: data.values_harian,
    type: 'scatter',
    mode: 'lines+markers',
    name: 'Pembelian Harian',
    line: { shape: 'spline', color: 'royalblue', width: 2 },
    marker: { color: 'darkblue' }
  }], {
    title: { text: `Pembelian Harian (${data.periode_text})`, font: { size: 18 } },
    xaxis: { title: 'Tanggal' },
    yaxis: { title: 'Total Pembelian (Rp)', tickformat: ',' },
    legend: { x: 1, y: 1, xanchor: 'right', yanchor: 'top' },
    margin: { t: 80 }
  });
}

function renderPembelianMingguanChart(data) {
  Plotly.newPlot('chartPembelianMingguan', [{
    x: data.labels_mingguan,
    y: data.values_mingguan,
    type: 'scatter',
    mode: 'lines+markers',
    name: 'Pembelian Mingguan',
    line: { shape: 'spline', color: 'seagreen', width: 2 },
    marker: { color: 'darkgreen' }
  }], {
    title: { text: `Pembelian Mingguan (${data.periode_text})`, font: { size: 18 } },
    xaxis: { title: 'Minggu' },
    yaxis: { title: 'Total Pembelian (Rp)', tickformat: ',' },
    legend: { x: 1, y: 1, xanchor: 'right', yanchor: 'top' },
    margin: { t: 80 }
  });
}
