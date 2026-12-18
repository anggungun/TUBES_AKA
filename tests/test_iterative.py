import math
import random

import pytest

from algorithms import binary_search_iterative as search


def test_satu_elemen_ditemukan():
    assert search([5], 5) == (0, 1)


def test_satu_elemen_tidak_ditemukan():
    assert search([5], 7) == (-1, 1)


def test_input_kosong():
    assert search([], 3) == (-1, 0)


def test_data_kecil_posisi_tengah_awal_akhir():
    arr = [1, 3, 5, 7, 9, 11, 13]
    assert search(arr, 7) == (3, 1)          # tengah -> best case 1 langkah
    assert search(arr, 1)[0] == 0            # awal
    assert search(arr, 13)[0] == 6           # akhir


def test_tidak_ditemukan_di_tengah_bawah_atas():
    arr = [1, 3, 5, 7, 9]
    for t in (0, 4, 10):
        assert search(arr, t)[0] == -1


def test_data_besar_semua_elemen_dan_batas_langkah():
    arr = list(range(0, 20000, 2))           # 10.000 elemen terurut
    limit = math.floor(math.log2(len(arr))) + 1
    for i in range(0, len(arr), 97):
        idx, steps = search(arr, arr[i])
        assert idx == i
        assert steps <= limit
    idx, steps = search(arr, 1)              # tidak ada (ganjil)
    assert idx == -1 and steps <= limit


def test_duplikat_mengembalikan_salah_satu_yang_cocok():
    arr = [10, 20, 20, 20, 20, 30, 40]
    idx, _ = search(arr, 20)
    assert arr[idx] == 20


def test_acak_dibanding_bisect():
    from bisect import bisect_left
    rng = random.Random(42)
    for _ in range(300):
        arr = sorted(rng.randint(0, 50) for _ in range(rng.randint(0, 60)))
        t = rng.randint(-5, 55)
        idx, _ = search(arr, t)
        expected_found = bisect_left(arr, t) < len(arr) and arr[bisect_left(arr, t)] == t
        assert (idx != -1) == expected_found
        if idx != -1:
            assert arr[idx] == t


def test_target_tidak_valid_memicu_error():
    with pytest.raises(TypeError):
        search([1, 2, 3], "abc")
