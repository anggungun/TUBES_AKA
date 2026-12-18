// ===== Utilitas umum + halaman utama + simulasi pencarian =====
const ALGO_LABEL = { iterative: "Iteratif", recursive: "Rekursif" };
let DATASET_INFO = null;

async function api(path, body) {
  const options = body
    ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }
    : {};
  let res;
  try {
    res = await fetch(path, options);
  } catch (e) {
    throw new Error("Tidak dapat terhubung ke server backend. Pastikan app.py sedang berjalan.");
  }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || `Terjadi kesalahan (HTTP ${res.status}).`);
  return data;
}

function fmtMs(ms) {
  return ms == null ? "–" : ms.toFixed(6);
}
function fmtScore(v) {
  return v == null ? "–" : Number(v).toFixed(2);
}
function selectedRadio(name) {
  return document.querySelector(`input[name="${name}"]:checked`).value;
}
function showError(el, message) {
  el.textContent = message;
  el.hidden = !message;
}
function escapeHtml(s) {
  return String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

// chip pengisi nilai cepat
document.querySelectorAll(".chips[data-target] button").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.getElementById(btn.parentElement.dataset.target).value = btn.dataset.v;
  });
});

// ----- info dataset -----
async function loadDatasetInfo() {
  try {
    const info = await api("/api/dataset/info");
    DATASET_INFO = info;
    document.getElementById("stat-total").textContent = info.total_rows.toLocaleString("id-ID");
    document.getElementById("stat-range").textContent = `${fmtScore(info.final_score_min)}–${fmtScore(info.final_score_max)}`;
    document.getElementById("stat-unique").textContent = info.unique_final_scores;
    document.getElementById("s-n").max = info.max_input_size;
    document.getElementById("s-n-hint").textContent =
      `Rentang 1–${info.max_input_size} (jumlah data dalam dataset).`;
  } catch (e) {
    document.getElementById("stat-total").textContent = "offline";
    console.error(e);
  }
}

// ----- simulasi pencarian -----
const searchForm = document.getElementById("search-form");
const searchError = document.getElementById("search-error");
const searchResult = document.getElementById("search-result");

function validateSize(raw) {
  const n = Number(raw);
  const max = DATASET_INFO ? DATASET_INFO.max_input_size : Infinity;
  if (raw === "" || !Number.isInteger(n)) return "Input size harus berupa bilangan bulat.";
  if (n < 1) return "Input size minimal 1.";
  if (n > max) return `Input size maksimal ${max} (jumlah data dalam dataset).`;
  return null;
}

function renderSearchResult(data) {
  const cards = Object.entries(data.results).map(([algo, r]) => {
    const s = r.student;
    const status = r.found
      ? '<span class="status ok">Ditemukan</span>'
      : '<span class="status no">Tidak ditemukan</span>';
    const studentRows = s
      ? `<dt>ID siswa</dt><dd>${escapeHtml(s.student_id)}</dd>
         <dt>Gender</dt><dd>${escapeHtml(s.gender)}</dd>
         <dt>Nilai matematika</dt><dd>${s.math_score}</dd>
         <dt>Nilai membaca</dt><dd>${s.reading_score}</dd>
         <dt>Nilai menulis</dt><dd>${s.writing_score}</dd>
         <dt>Nilai akhir</dt><dd>${fmtScore(s.final_score)}</dd>
         <dt>Indeks pada data terurut</dt><dd>${r.index}</dd>`
      : "";
    return `
      <article class="card result-card ${algo}">
        <div class="card-head"><h3>${ALGO_LABEL[algo]}</h3>${status}</div>
        <dl class="kv">
          <dt>Target</dt><dd>${fmtScore(data.target)}</dd>
          ${studentRows}
          <dt>Jumlah langkah (iterasi/pemanggilan)</dt><dd>${r.steps}</dd>
          <dt>Running time (median)</dt><dd>${fmtMs(r.running_time_ms)} ms</dd>
        </dl>
      </article>`;
  }).join("");

  const dupNote = data.same_score_count > 1
    ? `<span>Terdapat <strong>${data.same_score_count}</strong> siswa dengan nilai ${fmtScore(data.target)}; Binary Search mengembalikan salah satunya (yang pertama terkena posisi mid).</span>`
    : "";

  searchResult.innerHTML = `
    <div class="result-summary">
      <span>Input size: <strong>${data.n}</strong></span>
      <span>Rentang nilai subset: <strong>${fmtScore(data.range[0])} – ${fmtScore(data.range[1])}</strong></span>
      <span>Running time = median dari <strong>${data.repeats}</strong> sampel × ${data.calls_per_sample} pencarian</span>
      ${dupNote}
    </div>
    <div class="result-grid">${cards}</div>`;
  searchResult.hidden = false;
}

searchForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  showError(searchError, "");
  const nRaw = document.getElementById("s-n").value.trim();
  const targetRaw = document.getElementById("s-target").value.trim();

  const sizeErr = validateSize(nRaw);
  if (sizeErr) return showError(searchError, sizeErr);
  const t = Number(targetRaw);
  if (targetRaw === "" || Number.isNaN(t)) return showError(searchError, "Target final score wajib diisi dengan angka.");
  if (t < 0 || t > 100) return showError(searchError, "Target final score harus berada pada rentang 0 sampai 100.");

  const btn = document.getElementById("search-btn");
  btn.disabled = true;
  btn.textContent = "Mencari…";
  try {
    const data = await api("/api/search", { algorithm: selectedRadio("s-algo"), n: Number(nRaw), target: t });
    renderSearchResult(data);
  } catch (err) {
    showError(searchError, err.message);
  } finally {
    btn.disabled = false;
    btn.textContent = "Cari";
  }
});

loadDatasetInfo();
