function renderPengeluaranHarianChart(data) {
  Plotly.newPlot('chartPengeluaranHarian', [{
    x: data.labels_harian,
    y: data.values_harian,
    type: 'scatter',
    mode: 'lines+markers',
    name: 'Total Pengeluaran',
    line: { shape: 'spline', color: 'firebrick', width: 2 },
    marker: { color: 'darkred' }
  }], {
    title: { text: `Pengeluaran Harian (${data.periode_text})`, font: { size: 18 } },
    xaxis: { title: 'Tanggal' },
    yaxis: { title: 'Total Pengeluaran (Rp)', tickformat: ',' },
    legend: { x: 1, y: 1, xanchor: 'right', yanchor: 'top' },
    margin: { t: 80 }
  });
}

function renderPengeluaranAkunChart(akun, divId) {
  Plotly.newPlot(divId, [{
    type: 'pie',
    labels: akun.labels,
    values: akun.values,
    textinfo: 'label+percent+value',
    hole: 0.3
  }], {
    title: { text: `Pengeluaran per Kategori (${akun.nama_akun})`, font: { size: 16 } },
    margin: { t: 60 }
  });
}
