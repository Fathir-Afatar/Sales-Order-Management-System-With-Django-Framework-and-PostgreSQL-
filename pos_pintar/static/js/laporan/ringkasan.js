function renderRingkasanChart(data, year) {
  const jenisSet = [...new Set(data.map(d => d.jenis))];
  const traces = jenisSet.map(jenis => {
    const subset = data.filter(d => d.jenis === jenis);
    return {
      x: subset.map(d => d.month),
      y: subset.map(d => d.total),
      type: 'scatter',
      mode: 'lines+markers',
      name: jenis,
      line: { shape: 'spline' }
    };
  });
  Plotly.newPlot('chartNormal', traces, {title: `Ringkasan Transaksi Tahun ${year}`});
}

function renderVoidChart(data, year) {
  const jenisSet = [...new Set(data.map(d => d.jenis))];
  const traces = jenisSet.map(jenis => {
    const subset = data.filter(d => d.jenis === jenis);
    return {
      x: subset.map(d => d.month),
      y: subset.map(d => d.total),
      type: 'scatter',
      mode: 'lines+markers',
      name: jenis,
      line: { shape: 'spline' }
    };
  });
  Plotly.newPlot('chartVoid', traces, {title: `Transaksi VOID Tahun ${year}`});
}

function renderMemberTipeChart(data, year) {
  const kategoriSet = [...new Set(data.map(d => d.kategori))];
  const traces = kategoriSet.map(kategori => {
    const subset = data.filter(d => d.kategori === kategori);
    return {
      x: subset.map(d => d.month),
      y: subset.map(d => d.total),
      type: 'scatter',
      mode: 'lines+markers',
      name: kategori,
      line: { shape: 'spline' }
    };
  });

  Plotly.newPlot('chartMemberTipe', traces, {
    title: { text: `Belanja Member per Tipe ${year}`, font: { size: 18 } },
    legend: {
      x: 1, y: 1,
      xanchor: 'right',
      yanchor: 'top'
    },
    margin: { t: 50 }
  }, {responsive: true});
}


function renderMemberRantingChart(data, year) {
  const kategoriSet = [...new Set(data.map(d => d.kategori))];
  const traces = kategoriSet.map(kategori => {
    const subset = data.filter(d => d.kategori === kategori);
    return {
      x: subset.map(d => d.month),
      y: subset.map(d => d.total),
      type: 'scatter',
      mode: 'lines+markers',
      name: kategori,
      line: { shape: 'spline' }
    };
  });
  Plotly.newPlot('chartMemberRanting', traces, {
    title: { text: `Belanja Member per Ranting ${year}`, font: { size: 18 } },
    legend: {
      x: 1, y: 1,
      xanchor: 'right',
      yanchor: 'top'
    },
    margin: { t: 50 }
  }, {responsive: true});
}

function renderSupplierChart(data, year) {
  const supplierSet = [...new Set(data.map(d => d.supplier))];
  const traces = supplierSet.map(supplier => {
    const subset = data.filter(d => d.supplier === supplier);
    return {
      x: subset.map(d => d.month),
      y: subset.map(d => d.total),
      type: 'scatter',
      mode: 'lines+markers',
      name: supplier,
      line: { shape: 'spline' }
    };
  });

  Plotly.newPlot('chartSupplier', traces, {
    title: { text: `Total Pembelian per Supplier ${year}`, font: { size: 18 } },
    legend: {
      x: 1, y: 1,
      xanchor: 'right',
      yanchor: 'top'
    },
    margin: { t: 50 }
  }, {responsive: true});
}

function renderProdukKategoriChart(data, year) {
  const kategoriSet = [...new Set(data.map(d => d.kategori))];
  const traces = kategoriSet.map(kategori => {
    const subset = data.filter(d => d.kategori === kategori);
    return {
      x: subset.map(d => d.month),
      y: subset.map(d => d.total),
      type: 'scatter',
      mode: 'lines+markers',
      name: kategori,
      line: { shape: 'spline' }
    };
  });

  Plotly.newPlot('chartProdukKategori', traces, {
    title: { text: `Total Penjualan per Kategori ${year}`, font: { size: 18 } },
    legend: {
      x: 1, y: 1,
      xanchor: 'right',
      yanchor: 'top'
    },
    margin: { t: 50 }
  }, {responsive: true});
}

function renderPengeluaranAkunChart(data, year) {
  const akunSet = [...new Set(data.map(d => d.akun))];
  const traces = akunSet.map(akun => {
    const subset = data.filter(d => d.akun === akun);
    return {
      x: subset.map(d => d.month),
      y: subset.map(d => d.total),
      type: 'scatter',
      mode: 'lines+markers',
      name: akun,
      line: { shape: 'spline' }
    };
  });

  Plotly.newPlot('chartPengeluaranAkun', traces, {
    title: { text: `Pengeluaran per Akun ${year}`, font: { size: 18 } },
    legend: {
      x: 1, y: 1,
      xanchor: 'right',
      yanchor: 'top'
    },
    margin: { t: 50 }
  }, {responsive: true});
}

