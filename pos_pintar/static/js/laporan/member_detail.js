function renderMemberDetailChart(data) {
  Plotly.newPlot('chartMemberDetail', [{
    x: data.labels,
    y: data.values,
    type: 'scatter',
    mode: 'lines+markers',
    name: 'Total Transaksi',
    line: { shape: 'spline', color: 'royalblue', width: 2 },
    marker: { color: 'darkblue' }
  }], {
    title: { text: `Jumlah Transaksi per Hari (${data.periode_text})`, font: { size: 18 } },
    xaxis: { title: 'Tanggal' },
    yaxis: { title: 'Total (Rp)', tickformat: ',' },
    legend: { x: 1, y: 1, xanchor: 'right', yanchor: 'top' },
    margin: { t: 80 }
  });
}
