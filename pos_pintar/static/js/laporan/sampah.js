function renderRingkasanChart(data) {
  Plotly.newPlot('chartRingkasan', [{
    type: 'pie',
    labels: data.ringkasan_labels,
    values: data.ringkasan_values,
    textinfo: 'label+percent+value'
  }], {
    title: { text: 'Komposisi Sampah per Jenis', font: { size: 18 } },
    legend: { x: 1, y: 1, xanchor: 'right', yanchor: 'top' },
    margin: { t: 80 }
  });
}

function renderProdukChart(data) {
  Plotly.newPlot('chartProduk', [{
    type: 'bar',
    x: data.produk_labels,
    y: data.produk_values,
    text: data.produk_values,
    textposition: 'outside',
    marker: { color: 'royalblue' }
  }], {
    title: { text: 'Top 10 Produk Penyumbang Sampah', font: { size: 18 } },
    xaxis: { title: 'Produk' },
    yaxis: { title: 'Volume Sampah', tickformat: ',' },
    margin: { t: 80 }
  });
}

function renderMemberChart(data) {
  Plotly.newPlot('chartMember', [{
    type: 'bar',
    x: data.member_labels,
    y: data.member_values,
    text: data.member_values,
    textposition: 'outside',
    marker: { color: 'gold' }
  }], {
    title: { text: 'Top 10 Member Penyumbang Sampah', font: { size: 18 } },
    xaxis: { title: 'Member' },
    yaxis: { title: 'Total Sampah', tickformat: ',' },
    margin: { t: 80 }
  });
}
