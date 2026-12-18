"""Binary Search versi REKURSIF.

Fungsi publik `binary_search_recursive(arr, target)` memanggil fungsi pembantu
`_search(arr, target, low, high, steps)` yang memanggil dirinya sendiri.

Base case:
    low > high          -> area pencarian kosong, target tidak ditemukan
    arr[mid] == target  -> target ditemukan

Recurrence: T(n) = T(n/2) + O(1)  ->  T(n) = O(log n)

Nilai kembalian sama dengan versi iteratif: tuple (index, steps), dengan
steps = banyaknya elemen tengah (mid) yang diperiksa. Panggilan terakhir yang
hanya mengenai base case `low > high` tidak dihitung sebagai langkah, sehingga
nilai steps iteratif dan rekursif selalu sama untuk input yang sama.
"""


def _search(arr, target, low, high, steps):
    if low > high:                      # base case: tidak ditemukan
        return -1, steps

    steps += 1
    mid = (low + high) // 2

    if arr[mid] == target:              # base case: ditemukan
        return mid, steps
    elif arr[mid] < target:
        return _search(arr, target, mid + 1, high, steps)   # separuh kanan
    else:
        return _search(arr, target, low, mid - 1, steps)    # separuh kiri


def binary_search_recursive(arr, target):
    return _search(arr, target, 0, len(arr) - 1, 0)
