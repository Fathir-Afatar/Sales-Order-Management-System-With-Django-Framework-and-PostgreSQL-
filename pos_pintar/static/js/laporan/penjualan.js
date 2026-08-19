function renderTrendChart(data) {
  Plotly.newPlot('chartTrend', [{
    x: data.labels,
    y: data.penjualan,
    type: 'scatter',
    mode: 'lines+markers',
    name: 'Total Penjualan',
    line: { shape: 'spline', color: 'royalblue', width: 2 },
    marker: { color: 'darkblue' }
  }], {
    title: { text: 'Trend Transaksi Harian', font: { size: 18 } },
    xaxis: { title: 'Tanggal' },
    yaxis: { title: 'Total Penjualan (Rp)', tickformat: ',' },
    legend: { x: 1, y: 1, xanchor: 'right', yanchor: 'top' },
    margin: { t: 100 }
  });
}

function renderJumlahChart(data) {
  Plotly.newPlot('chartJumlah', [{
    x: data.labels,
    y: data.jumlah,
    type: 'scatter',
    mode: 'lines+markers',
    name: 'Jumlah Transaksi',
    line: { shape: 'spline', color: 'seagreen', width: 2 },
    marker: { color: 'darkgreen' }
  }], {
    title: { text: 'Jumlah Transaksi Harian', font: { size: 18 } },
    xaxis: { title: 'Tanggal' },
    yaxis: { title: 'Jumlah Transaksi' },
    legend: { x: 1, y: 1, xanchor: 'right', yanchor: 'top' },
    margin: { t: 100 }
  });
}

function renderPieDuoChart(data) {
  const fig = [{
    type: 'pie',
    labels: data.tipe_labels,
    values: data.tipe_jumlah,
    domain: { x: [0, 0.45] },
    name: 'Tipe Member',
    textinfo: 'label+percent+value'
  },{
    type: 'pie',
    labels: data.ranting_labels,
    values: data.ranting_jumlah,
    domain: { x: [0.55, 1] },
    name: 'Ranting Member',
    textinfo: 'label+percent+value'
  }];
  Plotly.newPlot('chartPieDuo', fig, {
    title: { text: 'Jumlah Transaksi Berdasarkan Tipe & Ranting', font: { size: 18 } },
    margin: { t: 120 }
  });
}

function renderPieDuoTotalChart(data) {
  const fig = [{
    type: 'pie',
    labels: data.tipe_labels_total,
    values: data.tipe_total,
    domain: { x: [0, 0.45] },
    name: 'Tipe Member (Total Nilai)',
    textinfo: 'label+percent+value'
  },{
    type: 'pie',
    labels: data.ranting_labels_total,
    values: data.ranting_total,
    domain: { x: [0.55, 1] },
    name: 'Ranting Member (Total Nilai)',
    textinfo: 'label+percent+value'
  }];
  Plotly.newPlot('chartPieDuoTotal', fig, {
    title: { text: 'Total Nilai Transaksi Berdasarkan Tipe & Ranting', font: { size: 18 } },
    margin: { t: 120 }
  });
}

function renderMetodeChart(data) {
  Plotly.newPlot('chartMetode', [{
    type: 'pie',
    labels: data.metode_labels,
    values: data.metode_total,
    hole: 0.3,
    textinfo: 'label+percent+value'
  }], {
    title: { text: 'Total Transaksi Berdasarkan Metode Pembayaran', font: { size: 18 } },
    margin: { t: 100 }
  });
}
