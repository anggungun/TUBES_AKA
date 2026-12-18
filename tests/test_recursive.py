import inspect
import math
import random

import pytest

from algorithms import binary_search_iterative, binary_search_recursive as search
from algorithms import recursive as recursive_module


def test_benar_benar_rekursif():
    src = inspect.getsource(recursive_module._search)
    assert "_search(arr, target" in src.split("\n", 1)[1]   # memanggil dirinya sendiri
    assert "while" not in src and "for " not in src          # tanpa perulangan


def test_satu_elemen():
    assert search([5], 5) == (0, 1)
    assert search([5], 7) == (-1, 1)


def test_input_kosong():
    assert search([], 3) == (-1, 0)


def test_posisi_tengah_awal_akhir():
    arr = [1, 3, 5, 7, 9, 11, 13]
    assert search(arr, 7) == (3, 1)
    assert search(arr, 1)[0] == 0
    assert search(arr, 13)[0] == 6


def test_tidak_ditemukan():
    for t in (0, 4, 10):
        assert search([1, 3, 5, 7, 9], t)[0] == -1


def test_data_besar():
    arr = list(range(0, 20000, 2))
    limit = math.floor(math.log2(len(arr))) + 1
    for i in range(0, len(arr), 97):
        idx, steps = search(arr, arr[i])
        assert idx == i and steps <= limit


def test_duplikat():
    arr = [10, 20, 20, 20, 20, 30, 40]
    idx, _ = search(arr, 20)
    assert arr[idx] == 20


def test_identik_dengan_iteratif():
    """Index, status, dan jumlah langkah harus sama persis (termasuk pada data duplikat)."""
    rng = random.Random(7)
    for _ in range(500):
        arr = sorted(rng.randint(0, 40) for _ in range(rng.randint(0, 80)))
        t = rng.randint(-5, 45)
        assert search(arr, t) == binary_search_iterative(arr, t)


def test_target_tidak_valid_memicu_error():
    with pytest.raises(TypeError):
        search([1, 2, 3], "abc")
