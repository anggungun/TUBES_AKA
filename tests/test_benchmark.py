import pytest

from algorithms import binary_search_iterative
from services.benchmark_service import benchmark, select_targets, worst_case_target
from services.dataset_service import DatasetService, is_sorted_ascending, score_to_key


@pytest.fixture(scope="module")
def ds():
    return DatasetService()


# ---------- dataset ----------
def test_dataset_terbaca_dan_terurut(ds):
    assert ds.total == 1000
    assert is_sorted_ascending(ds.keys)


def test_final_score_dihitung_benar(ds):
    for r in ds.records[:50]:
        expected = (r["math_score"] + r["reading_score"] + r["writing_score"]) / 3
        assert abs(r["final_score"] - expected) < 1e-9
        assert r["score_key"] == round(expected * 100)


def test_subset_terurut_dan_ukuran_benar(ds):
    for n in (1, 2, 10, 50, 333, 1000):
        keys, recs = ds.get_subset(n)
        assert len(keys) == n == len(recs)
        assert is_sorted_ascending(keys)
    keys, _ = ds.get_subset(1000)
    assert keys == ds.keys


@pytest.mark.parametrize("bad", [0, -5, 1001, "abc", None, 10.5])
def test_input_size_tidak_valid(ds, bad):
    with pytest.raises(ValueError):
        ds.validate_size(bad)


@pytest.mark.parametrize("bad", ["abc", None, -1, 100.5, "nan"])
def test_target_tidak_valid(bad):
    with pytest.raises(ValueError):
        score_to_key(bad)


def test_target_pecahan_cocok_dengan_dataset():
    assert score_to_key("72.67") == score_to_key(218 / 3)


def test_hitung_duplikat(ds):
    keys, _ = ds.get_subset(1000)
    k = keys[500]
    assert ds.count_equal(keys, k) == keys.count(k)


# ---------- skenario ----------
def test_best_case_satu_langkah(ds):
    keys, _ = ds.get_subset(500)
    t = select_targets(keys, "best")[0]
    assert binary_search_iterative(keys, t)[1] == 1


def test_worst_case_langkah_maksimum(ds):
    keys, _ = ds.get_subset(1000)
    t = worst_case_target(keys)
    worst = binary_search_iterative(keys, t)[1]
    assert all(binary_search_iterative(keys, k)[1] <= worst for k in keys)


# ---------- benchmark ----------
def test_benchmark_menghasilkan_angka_positif(ds):
    keys, _ = ds.get_subset(100)
    for sc in ("best", "average", "worst"):
        b = benchmark(keys, sc, repeats=5)
        for a in ("iterative", "recursive"):
            assert b["results"][a]["median_ns"] > 0
        assert b["results"]["iterative"]["steps"] == b["results"]["recursive"]["steps"]


def test_benchmark_custom_dan_error(ds):
    keys, _ = ds.get_subset(10)
    b = benchmark(keys, "custom", custom_key=keys[3], repeats=3)
    assert b["results"]["iterative"]["found"] and b["results"]["recursive"]["found"]
    with pytest.raises(ValueError):
        benchmark(keys, "custom", repeats=3)
    with pytest.raises(ValueError):
        benchmark([], "best", repeats=3)
    with pytest.raises(ValueError):
        benchmark(keys, "unknown", repeats=3)


# ---------- integrasi API ----------
@pytest.fixture(scope="module")
def client():
    from app import app
    app.testing = True
    return app.test_client()


def test_api_info(client):
    r = client.get("/api/dataset/info")
    assert r.status_code == 200 and r.json["total_rows"] == 1000 and r.json["sorted"]


def test_api_search_ditemukan_dan_konsisten(client, ds):
    target = ds.records[600]["score_key"] / 100
    r = client.post("/api/search", json={"algorithm": "both", "n": 1000, "target": target, "repeats": 5})
    assert r.status_code == 200
    j = r.json
    assert j["consistent"]
    assert j["results"]["iterative"]["found"] and j["results"]["recursive"]["found"]
    assert j["results"]["iterative"]["index"] == j["results"]["recursive"]["index"]
    assert j["results"]["iterative"]["student"]["final_score"] == round(target, 2)


def test_api_search_tidak_ditemukan(client):
    r = client.post("/api/search", json={"algorithm": "recursive", "n": 100, "target": 0.01, "repeats": 5})
    assert r.status_code == 200 and r.json["results"]["recursive"]["found"] is False
    assert "iterative" not in r.json["results"]


@pytest.mark.parametrize("body", [
    {"n": 5000, "target": 80},
    {"n": 10, "target": "abc"},
    {"n": 10},
    {"n": 10, "target": 80, "algorithm": "linear"},
])
def test_api_search_input_tidak_valid(client, body):
    r = client.post("/api/search", json=body)
    assert r.status_code == 400 and "error" in r.json


def test_api_benchmark(client):
    r = client.post("/api/benchmark", json={"sizes": [10, 100], "scenario": "worst", "repeats": 5})
    assert r.status_code == 200
    rows = r.json["rows"]
    assert [row["n"] for row in rows] == [10, 100]
    for row in rows:
        assert row["iterative"]["median_ms"] > 0 and row["recursive"]["median_ms"] > 0
        assert row["iterative"]["steps"] == row["recursive"]["steps"]


def test_api_benchmark_input_tidak_valid(client):
    assert client.post("/api/benchmark", json={"sizes": [2000]}).status_code == 400
    assert client.post("/api/benchmark", json={"sizes": []}).status_code == 400
    assert client.post("/api/benchmark", json={"sizes": [10], "scenario": "custom"}).status_code == 400
