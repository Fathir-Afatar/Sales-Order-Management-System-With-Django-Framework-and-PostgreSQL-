function renderMemberTipeChart(data) {
  if (!data.tipe_traces) return;  // guard

  const traces = [];
  for (const [tipe, values] of Object.entries(data.tipe_traces)) {
    traces.push({
      x: values.x,
      y: values.y,
      type: 'scatter',
      mode: 'lines+markers',
      name: tipe,
      line: { shape: 'spline' }
    });
  }

  Plotly.newPlot('chartMemberTipe', traces, {
    title: { text: `Belanja Member per Tipe (${data.periode_text})`, font: { size: 18 } },
    xaxis: { title: 'Periode' },
    yaxis: { title: 'Total Belanja', tickformat: ',' },
    legend: { x: 1, y: 1, xanchor: 'right', yanchor: 'top' },
    margin: { t: 80 }
  });
}

function renderMemberRantingChart(data) {
  if (!data.ranting_traces) return;  // guard

  const traces = [];
  for (const [ranting, values] of Object.entries(data.ranting_traces)) {
    traces.push({
      x: values.x,
      y: values.y,
      type: 'scatter',
      mode: 'lines+markers',
      name: ranting,
      line: { shape: 'spline' }
    });
  }

  Plotly.newPlot('chartMemberRanting', traces, {
    title: { text: `Belanja Member per Ranting (${data.periode_text})`, font: { size: 18 } },
    xaxis: { title: 'Periode' },
    yaxis: { title: 'Total Belanja', tickformat: ',' },
    legend: { x: 1, y: 1, xanchor: 'right', yanchor: 'top' },
    margin: { t: 80 }
  });
}
