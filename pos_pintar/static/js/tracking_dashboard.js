document.addEventListener("DOMContentLoaded", function () {
  const ctx = document.getElementById('statusChart').getContext('2d');
  const statusChart = new Chart(ctx, {
    type: 'pie',
    data: {
      labels: ['Dibuat', 'Dikirim', 'Selesai'],
      datasets: [{
        data: [
          parseInt(document.getElementById("summary-dibuat").textContent),
          parseInt(document.getElementById("summary-dikirim").textContent),
          parseInt(document.getElementById("summary-selesai").textContent)
        ],
        backgroundColor: ['#6c757d', '#0d6efd', '#198754']
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false
    }
  });
});
