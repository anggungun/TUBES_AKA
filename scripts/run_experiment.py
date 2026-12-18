"""Menjalankan eksperimen lengkap untuk laporan.

Hasil:
    reports/results/benchmark_<skenario>.csv
    reports/results/tables.md         (tabel markdown siap tempel ke laporan)
    reports/results/environment.txt   (spesifikasi lingkungan pengujian)
    reports/figures/running_time_<skenario>.png
    reports/figures/steps_vs_log2n.png

Jalankan dari folder root proyek:
    python scripts/run_experiment.py            (default 1000 pengulangan)
    python scripts/run_experiment.py --repeats 500
"""

import argparse
import csv
import math
import os
import platform
import sys
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "backend"))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from services.benchmark_service import benchmark  # noqa: E402
from services.dataset_service import DatasetService, key_to_score  # noqa: E402

SIZES = [1, 10, 20, 50, 100, 200, 300, 400, 500, 600, 700, 800, 900, 1000]
SCENARIOS = ["best", "average", "worst"]
LABEL = {"best": "Best Case", "average": "Average Case", "worst": "Worst Case"}
COLOR = {"iterative": "#1f6fd1", "recursive": "#d9622b"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repeats", type=int, default=1000)
    args = ap.parse_args()

    res_dir = os.path.join(ROOT, "reports", "results")
    fig_dir = os.path.join(ROOT, "reports", "figures")
    os.makedirs(res_dir, exist_ok=True)
    os.makedirs(fig_dir, exist_ok=True)

    ds = DatasetService()
    all_rows = {}
    md = [f"Pengulangan per titik: {args.repeats} sampel; statistik: median per pencarian.\n"]

    for sc in SCENARIOS:
        rows = []
        for n in SIZES:
            keys, _ = ds.get_subset(n)
            b = benchmark(keys, sc, repeats=args.repeats)
            it, rc = b["results"]["iterative"], b["results"]["recursive"]
            rows.append({
                "n": n,
                "target": f"{key_to_score(b['target_key']):.2f}" if b["target_key"] is not None else "semua elemen",
                "iter_median_us": it["median_ns"] / 1000,
                "rec_median_us": rc["median_ns"] / 1000,
                "iter_median_ms": it["median_ns"] / 1e6,
                "rec_median_ms": rc["median_ns"] / 1e6,
                "iter_stdev_us": it["stdev_ns"] / 1000,
                "rec_stdev_us": rc["stdev_ns"] / 1000,
                "iter_steps": it["steps"],
                "rec_steps": rc["steps"],
                "max_steps": it["max_steps"],
                "found": it["found"],
                "ratio_rec_iter": rc["median_ns"] / it["median_ns"],
            })
            print(f"{sc:8s} n={n:5d}  iter={it['median_ns']:8.1f} ns  rec={rc['median_ns']:8.1f} ns  steps={it['steps']}")
        all_rows[sc] = rows

        with open(os.path.join(res_dir, f"benchmark_{sc}.csv"), "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)

        md.append(f"\n### {LABEL[sc]}\n")
        md.append("| Input Size (n) | Target | Iteratif (ms) | Rekursif (ms) | Iteratif Steps | Rekursif Steps | Rasio Rek/Iter |")
        md.append("|---:|---:|---:|---:|---:|---:|---:|")
        for r in rows:
            md.append(f"| {r['n']} | {r['target']} | {r['iter_median_ms']:.6f} | {r['rec_median_ms']:.6f} | "
                      f"{r['iter_steps']:g} | {r['rec_steps']:g} | {r['ratio_rec_iter']:.2f} |")

        fig, ax = plt.subplots(figsize=(8, 4.5), dpi=130)
        for algo, key, lab in (("iterative", "iter_median_ms", "Iteratif"), ("recursive", "rec_median_ms", "Rekursif")):
            ax.plot([r["n"] for r in rows], [r[key] for r in rows], marker="o", ms=4, color=COLOR[algo],
                    label=f"Binary Search {lab}")
        ax.set_title(f"Running Time Binary Search — {LABEL[sc]}")
        ax.set_xlabel("Input Size (n)")
        ax.set_ylabel("Running Time (ms)")
        ax.set_ylim(bottom=0)
        ax.grid(alpha=.3)
        ax.legend()
        fig.tight_layout()
        fig.savefig(os.path.join(fig_dir, f"running_time_{sc}.png"))
        plt.close(fig)

    # langkah worst case vs floor(log2 n)+1
    worst = all_rows["worst"]
    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=130)
    ax.plot([r["n"] for r in worst], [r["iter_steps"] for r in worst], marker="o", color=COLOR["iterative"],
            label="Langkah worst case (iteratif = rekursif)")
    ax.plot(SIZES, [math.floor(math.log2(n)) + 1 for n in SIZES], ls="--", color="#555",
            label="⌊log₂ n⌋ + 1 (teori)")
    ax.set_title("Jumlah Langkah Worst Case vs Batas Teoritis")
    ax.set_xlabel("Input Size (n)")
    ax.set_ylabel("Jumlah langkah")
    ax.grid(alpha=.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(os.path.join(fig_dir, "steps_vs_log2n.png"))
    plt.close(fig)

    with open(os.path.join(res_dir, "tables.md"), "w") as f:
        f.write("\n".join(md) + "\n")

    with open(os.path.join(res_dir, "environment.txt"), "w") as f:
        f.write(f"Tanggal     : {datetime.now():%Y-%m-%d %H:%M}\n")
        f.write(f"Python      : {platform.python_version()} ({platform.python_implementation()})\n")
        f.write(f"OS          : {platform.platform()}\n")
        f.write(f"Prosesor    : {platform.processor() or platform.machine()}\n")
        f.write(f"CPU count   : {os.cpu_count()}\n")
        f.write(f"Pengulangan : {args.repeats}\n")
    print("Selesai. Hasil di reports/results dan reports/figures.")


if __name__ == "__main__":
    main()
