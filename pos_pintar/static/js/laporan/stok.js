function renderTop10Chart(data) {
  Plotly.newPlot('chartTop10', [
    {
      x: data.labels_top10,
      y: data.data_masuk,
      type: 'bar',
      name: 'Masuk',
      marker: { color: 'cornflowerblue' },
      text: data.data_masuk,
      textposition: 'outside'
    },
    {
      x: data.labels_top10,
      y: data.data_keluar,
      type: 'bar',
      name: 'Keluar',
      marker: { color: 'crimson' },
      text: data.data_keluar,
      textposition: 'outside'
    }
  ], {
    barmode: 'group',
    title: { text: `Top 10 Barang (${data.periode_text})`, font: { size: 18 } },
    xaxis: { title: 'Produk' },
    yaxis: { title: 'Jumlah', tickformat: ',' },
    margin: { t: 80 }
  });
}

function renderRusakChart(data) {
  Plotly.newPlot('chartRusak', [{
    x: data.labels_rusak,
    y: data.data_rusak,
    type: 'bar',
    marker: { color: 'darkorange' },
    text: data.data_rusak,
    textposition: 'outside'
  }], {
    title: { text: `Top 10 Barang Rusak (${data.periode_text})`, font: { size: 18 } },
    xaxis: { title: 'Produk' },
    yaxis: { title: 'Jumlah Rusak', tickformat: ',' },
    margin: { t: 80 }
  });
}

function renderKantorChart(data) {
  Plotly.newPlot('chartKantor', [{
    x: data.labels_kantor,
    y: data.data_kantor,
    type: 'bar',
    marker: { color: 'seagreen' },
    text: data.data_kantor,
    textposition: 'outside'
  }], {
    title: { text: `Top 10 Barang Dipakai Kantor (${data.periode_text})`, font: { size: 18 } },
    xaxis: { title: 'Produk' },
    yaxis: { title: 'Jumlah', tickformat: ',' },
    margin: { t: 80 }
  });
}

function renderReturnChart(data) {
  Plotly.newPlot('chartReturn', [{
    x: data.labels_return,
    y: data.data_return,
    type: 'bar',
    marker: { color: 'royalblue' },
    text: data.data_return,
    textposition: 'outside'
  }], {
    title: { text: `Top 10 Barang Return (${data.periode_text})`, font: { size: 18 } },
    xaxis: { title: 'Produk' },
    yaxis: { title: 'Jumlah Return', tickformat: ',' },
    margin: { t: 80 }
  });
}
