"""Benchmark running time Binary Search iteratif vs rekursif.

Metode (dijelaskan juga di laporan):
- Timer: time.perf_counter_ns() (resolusi nanodetik).
- Yang diukur HANYA pemanggilan fungsi pencarian. Pembacaan CSV, pengurutan,
  pembentukan subset, pemilihan target, komunikasi HTTP, dan rendering frontend
  terjadi di luar blok pengukuran.
- Satu pencarian Binary Search pada n <= 1000 hanya butuh ~1 mikrodetik, sehingga
  satu SAMPEL = waktu menjalankan sekelompok pencarian (minimal MIN_CALLS_PER_SAMPLE
  panggilan) dibagi jumlah panggilan. Ini mengurangi pengaruh overhead timer.
- Sampel diulang `repeats` kali. Nilai yang dilaporkan = MEDIAN per pencarian
  (tahan terhadap outlier akibat gangguan OS); mean, min, dan simpangan baku juga
  disimpan sebagai pembanding.
- Warm-up dijalankan sebelum pengukuran, garbage collector dinonaktifkan selama
  pengukuran, dan urutan iteratif/rekursif DISELANG-SELING tiap pengulangan agar
  tidak ada algoritma yang selalu diuntungkan oleh posisi.

Skenario target:
- best    : target = elemen pada mid pertama -> ditemukan pada langkah ke-1.
- average : setiap elemen dalam subset dicari satu per satu; hasil = rata-rata
            per pencarian (rata-rata atas semua posisi yang mungkin ditemukan).
- worst   : target yang menghasilkan jumlah langkah maksimum, diutamakan target
            yang TIDAK ADA di data (pencarian gagal).
- custom  : target final score yang ditentukan pengguna.
"""

import gc
import statistics
import time

from algorithms import ALGORITHMS

MIN_CALLS_PER_SAMPLE = 100
WARMUP_CALLS = 200
MAX_REPEATS = 2000
SCENARIOS = ("best", "average", "worst", "custom")


def select_targets(keys, scenario, custom_key=None):
    """Mengembalikan list target untuk skenario tertentu (di luar pengukuran)."""
    if scenario == "best":
        return [keys[(len(keys) - 1) // 2]]
    if scenario == "average":
        return list(keys)
    if scenario == "worst":
        return [worst_case_target(keys)]
    if scenario == "custom":
        if custom_key is None:
            raise ValueError("Skenario custom membutuhkan target.")
        return [custom_key]
    raise ValueError(f"Skenario tidak dikenal: {scenario}")


def worst_case_target(keys):
    """Mencari target dengan langkah terbanyak; jika seri, pilih yang tidak ditemukan."""
    search = ALGORITHMS["iterative"]
    present = set(keys)
    candidates = {keys[0] - 1, keys[-1] + 1}
    for k in keys:
        candidates.update((k - 1, k, k + 1))
    best_target, best_rank = None, None
    for t in sorted(candidates):
        if t < 0:
            continue
        _, steps = search(keys, t)
        rank = (steps, t not in present)
        if best_rank is None or rank > best_rank:
            best_target, best_rank = t, rank
    return best_target


def _calls_per_sample(n_targets):
    loops = max(1, -(-MIN_CALLS_PER_SAMPLE // n_targets))  # ceil
    return loops


def benchmark(keys, scenario="average", custom_key=None, repeats=300, algorithms=("iterative", "recursive")):
    """Mengukur running time per pencarian untuk tiap algoritma pada data `keys`."""
    if not keys:
        raise ValueError("Data kosong tidak dapat di-benchmark.")
    repeats = int(repeats)
    if repeats < 1 or repeats > MAX_REPEATS:
        raise ValueError(f"Jumlah pengulangan harus 1 sampai {MAX_REPEATS}.")
    algorithms = [a for a in algorithms]
    for a in algorithms:
        if a not in ALGORITHMS:
            raise ValueError(f"Algoritma tidak dikenal: {a}")

    targets = select_targets(keys, scenario, custom_key)
    loops = _calls_per_sample(len(targets))
    calls = loops * len(targets)

    # langkah & status (di luar pengukuran waktu)
    info = {}
    for a in algorithms:
        fn = ALGORITHMS[a]
        results = [fn(keys, t) for t in targets]
        info[a] = {
            "steps": round(sum(s for _, s in results) / len(results), 3),
            "max_steps": max(s for _, s in results),
            "found": all(i != -1 for i, _ in results),
        }

    # warm-up
    for a in algorithms:
        fn = ALGORITHMS[a]
        for i in range(WARMUP_CALLS):
            fn(keys, targets[i % len(targets)])

    samples = {a: [] for a in algorithms}
    perf = time.perf_counter_ns
    gc_was_enabled = gc.isenabled()
    gc.disable()
    try:
        for r in range(repeats):
            order = algorithms if r % 2 == 0 else list(reversed(algorithms))
            for a in order:
                fn = ALGORITHMS[a]
                start = perf()
                for _ in range(loops):
                    for t in targets:
                        fn(keys, t)
                end = perf()
                samples[a].append((end - start) / calls)
    finally:
        if gc_was_enabled:
            gc.enable()

    out = {}
    for a in algorithms:
        s = samples[a]
        out[a] = {
            "median_ns": statistics.median(s),
            "mean_ns": statistics.fmean(s),
            "min_ns": min(s),
            "stdev_ns": statistics.stdev(s) if len(s) > 1 else 0.0,
            "median_ms": statistics.median(s) / 1e6,
            **info[a],
        }
    return {
        "n": len(keys),
        "scenario": scenario,
        "targets_count": len(targets),
        "target_key": targets[0] if len(targets) == 1 else None,
        "calls_per_sample": calls,
        "repeats": repeats,
        "results": out,
    }
