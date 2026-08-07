/**
 * Initialize charts after the DOM content is fully loaded.
 *
 * This event handler sets up two pie charts using Chart.js:
 * - Status Chart: Displays transaction statuses (Draft, Completed, Void).
 * - Payment Method Chart: Displays distribution of payment methods (Cash, Transfer, Others).
 *
 * Behavior:
 * - Retrieves dataset labels and values from the corresponding canvas elements.
 * - Configures chart options and renders the charts with predefined colors.
 *
 * @event DOMContentLoaded
 * @listens Document#DOMContentLoaded
 */
document.addEventListener("DOMContentLoaded", function () {
  const statusCtx = document.getElementById("statusChart");
  if (statusCtx) {
    const labels = JSON.parse(statusCtx.dataset.labels || "[]");
    const values = JSON.parse(statusCtx.dataset.values || "[]");

    new Chart(statusCtx, {
      type: "pie",
      data: {
        labels: labels,
        datasets: [{
          label: "Status Transaksi",
          data: values,
          backgroundColor: ["#FFC107", "#4CAF50", "#F44336"] // Draft, Selesai, Void
        }]
      },
      options: {
        plugins: {
          datalabels: {
            anchor: "end",
            align: "top",
            formatter: Math.round
          }
        }
      }
    });
  }

  const bayarCtx = document.getElementById("bayarChart");
  if (bayarCtx) {
    const labels = JSON.parse(bayarCtx.dataset.labels || "[]");
    const values = JSON.parse(bayarCtx.dataset.values || "[]");

    new Chart(bayarCtx, {
      type: "pie",
      data: {
        labels: labels,
        datasets: [{
          label: "Metode Bayar",
          data: values,
          backgroundColor: ["#8BC34A", "#2196F3", "#9E9E9E"] // Cash, Transfer, lainnya
        }]
      }
    });
  }
});
