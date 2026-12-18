"""Binary Search versi ITERATIF.

Fungsi menerima list kunci (bilangan bulat) yang SUDAH TERURUT ascending dan
sebuah target. Pencarian dilakukan dengan perulangan while menggunakan
variabel low, high, dan mid.

Nilai kembalian: tuple (index, steps)
    index : posisi elemen yang cocok, atau -1 jika tidak ditemukan
    steps : jumlah iterasi, yaitu banyaknya elemen tengah (mid) yang diperiksa

Kebijakan duplikasi: jika ada beberapa elemen bernilai sama dengan target,
yang dikembalikan adalah elemen PERTAMA yang terkena posisi mid. Aturan ini
identik dengan versi rekursif karena rumus mid dan urutan perbandingannya sama.
"""


def binary_search_iterative(arr, target):
    low = 0
    high = len(arr) - 1
    steps = 0

    while low <= high:
        steps += 1
        mid = (low + high) // 2

        if arr[mid] == target:
            return mid, steps
        elif arr[mid] < target:
            low = mid + 1      # target ada di separuh kanan
        else:
            high = mid - 1     # target ada di separuh kiri

    return -1, steps
