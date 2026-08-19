function renderMemberTipeChart(data) {
  Plotly.newPlot('chartMemberTipe', [{
    x: data.tipe_labels,
    y: data.tipe_values,
    type: 'scatter',
    mode: 'lines+markers',
    name: 'Belanja per Tipe',
    line: { shape: 'spline', color: 'royalblue', width: 2 },
    marker: { color: 'darkblue' }
  }], {
    title: { text: `Belanja Member per Tipe (${data.periode_text})`, font: { size: 18 } },
    xaxis: { title: 'Periode' },
    yaxis: { title: 'Total Belanja', tickformat: ',' },
    legend: { x: 1, y: 1, xanchor: 'right', yanchor: 'top' },
    margin: { t: 80 }
  });
}

function renderMemberRantingChart(data) {
  Plotly.newPlot('chartMemberRanting', [{
    x: data.ranting_labels,
    y: data.ranting_values,
    type: 'scatter',
    mode: 'lines+markers',
    name: 'Belanja per Ranting',
    line: { shape: 'spline', color: 'seagreen', width: 2 },
    marker: { color: 'darkgreen' }
  }], {
    title: { text: `Belanja Member per Ranting (${data.periode_text})`, font: { size: 18 } },
    xaxis: { title: 'Periode' },
    yaxis: { title: 'Total Belanja', tickformat: ',' },
    legend: { x: 1, y: 1, xanchor: 'right', yanchor: 'top' },
    margin: { t: 80 }
  });
}
