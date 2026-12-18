// ===== Grafik running time (Chart.js) =====
const CHART_COLORS = { iterative: "#1f6fd1", recursive: "#d9622b" };
let benchChart = null;

function renderBenchChart(result) {
  const canvas = document.getElementById("bench-chart");
  if (typeof Chart === "undefined") {
    canvas.parentElement.innerHTML =
      '<p class="alert">Chart.js gagal dimuat (periksa koneksi internet untuk CDN). Tabel tetap menampilkan hasil.</p>';
    return;
  }

  const datasets = result.algorithms.map((algo) => ({
    label: `Binary Search ${ALGO_LABEL[algo]}`,
    data: result.rows.map((row) => ({ x: row.n, y: row[algo].median_ms })),
    borderColor: CHART_COLORS[algo],
    backgroundColor: CHART_COLORS[algo],
    borderWidth: 2,
    pointRadius: 3,
    tension: 0,
  }));

  if (benchChart) benchChart.destroy();
  benchChart = new Chart(canvas, {
    type: "line",
    data: { datasets },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      animation: false,
      interaction: { mode: "nearest", axis: "x", intersect: false },
      plugins: {
        legend: { position: "top" },
        title: { display: true, text: `Running time vs input size — skenario ${result.scenario}` },
        tooltip: {
          callbacks: {
            title: (items) => `n = ${items[0].parsed.x}`,
            label: (item) =>
              `${item.dataset.label}: ${item.parsed.y.toFixed(6)} ms (${(item.parsed.y * 1000).toFixed(3)} µs)`,
          },
        },
      },
      scales: {
        x: { type: "linear", title: { display: true, text: "Input Size (n)" }, min: 0 },
        y: {
          beginAtZero: true,
          title: { display: true, text: "Running Time (ms)" },
          ticks: { callback: (v) => Number(v).toFixed(5) },
        },
      },
    },
  });
}
