/**
 * Parse dataset attributes from a canvas element.
 *
 * This function reads the "labels" and "values" data attributes
 * from the given canvas element and converts them into arrays.
 * It is primarily used to prepare data for chart rendering.
 *
 * @param {HTMLCanvasElement} canvas - The canvas element containing dataset attributes.
 * @returns {{labels: string[], values: number[]}} Parsed labels and values.
 */
// Helpers
function parseDataset(canvas) {
  const labels = JSON.parse(canvas.dataset.labels || '[]');
  const values = JSON.parse(canvas.dataset.values || '[]');
  console.log("initStatusChart running...");
  console.log(">>> File chart.js versi terbaru loaded <<<");

  return { labels, values };
}

/**
 * Create a pie chart using Chart.js.
 *
 * This function initializes a pie chart on the given canvas element
 * with the provided labels, values, and background colors.
 *
 * @param {HTMLCanvasElement} canvas - The canvas element to render the chart on.
 * @param {string[]} labels - Labels for each slice of the pie chart.
 * @param {number[]} values - Values corresponding to each label.
 * @param {string[]} backgroundColors - Colors for each slice of the pie chart.
 * @returns {Chart} A Chart.js pie chart instance.
 */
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

/**
 * Initialize the status chart.
 *
 * This immediately invoked function expression (IIFE) retrieves
 * the "statusChart" canvas element, parses its dataset, maps labels
 * to colors, and renders a pie chart showing transaction status.
 */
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

/**
 * Initialize the payment method chart.
 *
 * This immediately invoked function expression (IIFE) retrieves
 * the "bayarChart" canvas element, parses its dataset, maps payment
 * methods to dynamic colors, and renders a pie chart showing
 * distribution of payment methods.
 */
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