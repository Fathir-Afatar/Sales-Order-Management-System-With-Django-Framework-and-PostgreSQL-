// Helpers
function parseDataset(canvas) {
  const labels = JSON.parse(canvas.dataset.labels || '[]');
  const values = JSON.parse(canvas.dataset.values || '[]');
  console.log("initStatusChart running...");
  console.log(">>> File chart.js versi terbaru loaded <<<");

  return { labels, values };
}

function makePieChart(canvas, labels, values, backgroundColors) {
  const ctx = canvas.getContext('2d');
  return new Chart(ctx, {
    type: 'pie',
    data: {
      labels,
      datasets: [{
        data: values,
        backgroundColor: backgroundColors,
        borderColor: backgroundColors.map(c => c), // tipis, biar rapi
        borderWidth: 1
      }]
    },
    options: {
      responsive: true,
      // kalau mau kontrol ukuran via CSS wrapper, aktifkan baris ini:
      // maintainAspectRatio: false,
      plugins: {
        legend: { position: 'bottom', display: true }, // legend tetap ada
        tooltip: { enabled: true } // tooltip saat hover, tidak ada label di dalam slice
      }
    }
  });
}


// Chart Status
(function initStatusChart() {
  const statusCanvas = document.getElementById('statusChart');
  if (!statusCanvas) return;

  const { labels, values } = parseDataset(statusCanvas);

  const labelColorMap = {
    'DRAFT': '#ffc107',    // amber
    'SELESAI': '#198754',  // green
    'VOID': '#dc3545'      // red
  };

  const backgroundColors = labels.map(label => {
    const key = (label || '').toString().trim().toUpperCase();
    return labelColorMap[key] || '#6c757d';
  });

  // Debug optional: cek isi label & warna
  console.log("Labels:", labels);
  console.log("Background Colors:", backgroundColors);

  makePieChart(statusCanvas, labels, values, backgroundColors);
})();


// Chart Metode Bayar
(function initBayarChart() {
  const bayarCanvas = document.getElementById('bayarChart');
  if (!bayarCanvas) return;

  const { labels, values } = parseDataset(bayarCanvas);

  // Warna dinamis berdasarkan nama metode bayar
  const bayarColorMap = {
    'CASH': 'rgba(25, 135, 84, 0.7)',      // hijau
    'TUNAI': 'rgba(25, 135, 84, 0.7)',     // alias cash
    'TRANSFER': 'rgba(13, 110, 253, 0.7)', // biru
    'QRIS': 'rgba(255, 193, 7, 0.7)',      // amber
    'DEFAULT': 'rgba(108, 117, 125, 0.7)'  // grey
  };
  const backgroundColors = labels.map(label => {
    const key = (label || '').toString().trim().toUpperCase();
    return bayarColorMap[key] || bayarColorMap.DEFAULT;
  });

  makePieChart(bayarCanvas, labels, values, backgroundColors);
})();