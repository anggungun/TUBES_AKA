"""REST API Flask untuk aplikasi Binary Search — Algorithm Complexity Analysis.

Endpoint:
    GET  /api/dataset/info  -> informasi dataset
    POST /api/search        -> simulasi pencarian (iteratif / rekursif / keduanya)
    POST /api/benchmark     -> benchmark running time untuk beberapa input size

Frontend (folder ../frontend) disajikan oleh Flask pada alamat "/".
Jalankan:  python app.py   lalu buka http://127.0.0.1:5000
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from flask import Flask, jsonify, request, send_from_directory

from algorithms import ALGORITHMS
from services.benchmark_service import MAX_REPEATS, SCENARIOS, benchmark
from services.dataset_service import DatasetService, key_to_score, score_to_key

FRONTEND_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "frontend")
MAX_SIZES_PER_REQUEST = 30

app = Flask(__name__, static_folder=None)
dataset = DatasetService()


def error(message, status=400):
    return jsonify({"error": message}), status


def parse_algorithms(value):
    if value in (None, "both"):
        return ["iterative", "recursive"]
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, list) or not value:
        raise ValueError("Pilihan algoritma tidak valid.")
    for a in value:
        if a not in ALGORITHMS:
            raise ValueError(f"Algoritma tidak dikenal: {a}. Gunakan 'iterative' atau 'recursive'.")
    return list(dict.fromkeys(value))


# ---------------- frontend ----------------
@app.route("/")
def index():
    return send_from_directory(FRONTEND_DIR, "index.html")


@app.route("/<path:path>")
def static_files(path):
    return send_from_directory(FRONTEND_DIR, path)


# ---------------- API ----------------
@app.get("/api/dataset/info")
def dataset_info():
    return jsonify(dataset.info())


@app.post("/api/search")
def search():
    body = request.get_json(silent=True) or {}
    try:
        algorithms = parse_algorithms(body.get("algorithm", "both"))
        n = dataset.validate_size(body.get("n"))
        if body.get("target") in (None, ""):
            raise ValueError("Target final score wajib diisi.")
        target_key = score_to_key(body.get("target"))
        repeats = int(body.get("repeats", 200))
    except ValueError as e:
        return error(str(e))

    keys, records = dataset.get_subset(n)
    bench = benchmark(keys, "custom", target_key, repeats, algorithms)

    results = {}
    for a in algorithms:
        index, steps = ALGORITHMS[a](keys, target_key)
        found = index != -1
        results[a] = {
            "found": found,
            "index": index,
            "steps": steps,
            "running_time_ms": bench["results"][a]["median_ms"],
            "running_time_ns": bench["results"][a]["median_ns"],
            "student": dataset.public_record(records[index]) if found else None,
        }

    return jsonify({
        "n": n,
        "target": key_to_score(target_key),
        "same_score_count": dataset.count_equal(keys, target_key),
        "repeats": bench["repeats"],
        "calls_per_sample": bench["calls_per_sample"],
        "range": [key_to_score(keys[0]), key_to_score(keys[-1])],
        "results": results,
        "consistent": len({r["found"] for r in results.values()}) == 1,
    })


@app.post("/api/benchmark")
def run_benchmark():
    body = request.get_json(silent=True) or {}
    try:
        algorithms = parse_algorithms(body.get("algorithm", "both"))
        scenario = body.get("scenario", "average")
        if scenario not in SCENARIOS:
            raise ValueError(f"Skenario harus salah satu dari: {', '.join(SCENARIOS)}.")
        sizes = body.get("sizes")
        if not isinstance(sizes, list) or not sizes:
            raise ValueError("Daftar input size wajib diisi.")
        if len(sizes) > MAX_SIZES_PER_REQUEST:
            raise ValueError(f"Maksimal {MAX_SIZES_PER_REQUEST} input size per pengujian.")
        sizes = sorted({dataset.validate_size(s) for s in sizes})
        repeats = int(body.get("repeats", 300))
        if repeats < 1 or repeats > MAX_REPEATS:
            raise ValueError(f"Jumlah pengulangan harus 1 sampai {MAX_REPEATS}.")
        custom_key = None
        if scenario == "custom":
            if body.get("target") in (None, ""):
                raise ValueError("Skenario custom membutuhkan target final score.")
            custom_key = score_to_key(body.get("target"))
    except ValueError as e:
        return error(str(e))

    rows = []
    for n in sizes:
        keys, _ = dataset.get_subset(n)
        b = benchmark(keys, scenario, custom_key, repeats, algorithms)
        row = {
            "n": n,
            "target": key_to_score(b["target_key"]) if b["target_key"] is not None else None,
            "targets_count": b["targets_count"],
            "calls_per_sample": b["calls_per_sample"],
        }
        for a in algorithms:
            r = b["results"][a]
            row[a] = {
                "median_ms": r["median_ms"],
                "mean_ms": r["mean_ns"] / 1e6,
                "min_ms": r["min_ns"] / 1e6,
                "stdev_ms": r["stdev_ns"] / 1e6,
                "steps": r["steps"],
                "max_steps": r["max_steps"],
                "found": r["found"],
            }
        rows.append(row)

    return jsonify({
        "scenario": scenario,
        "algorithms": algorithms,
        "repeats": repeats,
        "statistic": "median",
        "rows": rows,
    })


if __name__ == "__main__":
    app.run(debug=False, port=int(os.environ.get("PORT", 5000)))
