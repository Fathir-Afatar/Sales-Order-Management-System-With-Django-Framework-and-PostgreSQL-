/**
 * Initialize the transaction status chart after the DOM content is fully loaded.
 *
 * This event handler creates a pie chart using Chart.js to visualize
 * transaction statuses: "Dibuat", "Dikirim", and "Selesai".
 *
 * Behavior:
 * - Retrieves numeric values from summary elements in the DOM.
 * - Configures chart labels, dataset values, and background colors.
 * - Renders a responsive pie chart inside the "statusChart" canvas.
 *
 * @event DOMContentLoaded
 * @listens Document#DOMContentLoaded
 */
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
