document.addEventListener("DOMContentLoaded", function () {
  const ctx = document.getElementById("ringkasanChart");

  if (ctx) {
    const penjualan = parseInt(ctx.dataset.penjualan) || 0;
    const pembelian = parseInt(ctx.dataset.pembelian) || 0;
    const pengeluaran = parseInt(ctx.dataset.pengeluaran) || 0;

    new Chart(ctx, {
      type: "pie",
      data: {
        labels: ["Penjualan", "Pembelian", "Pengeluaran"],
        datasets: [{
          label: "Ringkasan",
          data: [penjualan, pembelian, pengeluaran],
          backgroundColor: ["#4CAF50", "#2196F3", "#FF9800"]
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
});
