// ===== Benchmark: form, tabel perbandingan, pemicu grafik =====
const benchForm = document.getElementById("bench-form");
const benchError = document.getElementById("bench-error");
const scenarioSelect = document.getElementById("b-scenario");
const SCENARIO_LABEL = { best: "Best case", average: "Average case", worst: "Worst case", custom: "Custom" };

scenarioSelect.addEventListener("change", () => {
  document.getElementById("b-target-field").hidden = scenarioSelect.value !== "custom";
});

document.querySelectorAll("#size-presets button").forEach((btn) => {
  btn.addEventListener("click", () => (document.getElementById("b-sizes").value = btn.dataset.v));
});

function parseSizes(raw) {
  const parts = raw.split(",").map((s) => s.trim()).filter(Boolean);
  if (!parts.length) throw new Error("Masukkan minimal satu input size.");
  const max = DATASET_INFO ? DATASET_INFO.max_input_size : Infinity;
  const sizes = parts.map((p) => {
    const n = Number(p);
    if (!Number.isInteger(n)) throw new Error(`"${p}" bukan bilangan bulat.`);
    if (n < 1) throw new Error("Input size minimal 1.");
    if (n > max) throw new Error(`Input size ${n} melebihi jumlah data (${max}).`);
    return n;
  });
  if (sizes.length > 30) throw new Error("Maksimal 30 input size per pengujian.");
  return [...new Set(sizes)].sort((a, b) => a - b);
}

function renderBenchTable(result) {
  const tbody = document.querySelector("#bench-table tbody");
  const has = (a) => result.algorithms.includes(a);
  tbody.innerHTML = result.rows.map((row) => {
    const it = row.iterative, rc = row.recursive;
    const diff = it && rc ? fmtMs(rc.median_ms - it.median_ms) : "–";
    const target = row.target != null ? fmtScore(row.target) : `semua (${row.targets_count})`;
    const statusSrc = it || rc;
    const status = statusSrc.found ? "Ditemukan" : "Tidak ditemukan";
    return `<tr>
      <td class="num">${row.n}</td>
      <td class="num">${target}</td>
      <td class="num">${has("iterative") ? fmtMs(it.median_ms) : "–"}</td>
      <td class="num">${has("recursive") ? fmtMs(rc.median_ms) : "–"}</td>
      <td class="num">${has("iterative") ? it.steps : "–"}</td>
      <td class="num">${has("recursive") ? rc.steps : "–"}</td>
      <td class="num">${diff}</td>
      <td>${status}</td>
    </tr>`;
  }).join("");

  document.getElementById("bench-meta").textContent =
    `${SCENARIO_LABEL[result.scenario]} · median dari ${result.repeats} pengulangan`;
}

benchForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  showError(benchError, "");
  let sizes;
  try {
    sizes = parseSizes(document.getElementById("b-sizes").value);
  } catch (err) {
    return showError(benchError, err.message);
  }
  const repeats = Number(document.getElementById("b-repeats").value);
  if (!Number.isInteger(repeats) || repeats < 1 || repeats > 2000)
    return showError(benchError, "Jumlah pengulangan harus bilangan bulat 1–2000.");

  const body = { algorithm: selectedRadio("b-algo"), scenario: scenarioSelect.value, sizes, repeats };
  if (body.scenario === "custom") {
    const raw = document.getElementById("b-target").value.trim();
    const t = Number(raw);
    if (raw === "" || Number.isNaN(t) || t < 0 || t > 100)
      return showError(benchError, "Target custom wajib diisi dengan angka 0–100.");
    body.target = t;
  }

  const btn = document.getElementById("bench-btn");
  const status = document.getElementById("bench-status");
  btn.disabled = true;
  status.textContent = "Benchmark berjalan, mohon tunggu…";
  try {
    const result = await api("/api/benchmark", body);
    renderBenchTable(result);
    renderBenchChart(result);
    status.textContent = `Selesai: ${result.rows.length} input size diuji.`;
  } catch (err) {
    showError(benchError, err.message);
    status.textContent = "";
  } finally {
    btn.disabled = false;
  }
});
