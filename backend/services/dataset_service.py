"""Pengolahan dataset Students Performance in Exams.

Tahapan:
1. Membaca CSV satu kali saat aplikasi dimulai (tidak masuk pengukuran waktu).
2. Memberi identitas siswa `student_id` = S0001..S1000 berdasarkan urutan baris
   asli (dataset tidak memiliki kolom nama/ID).
3. Menghitung final_score = (math + reading + writing) / 3. Nilai asli tidak diubah.
4. Membentuk kunci pencarian bilangan bulat `score_key` = round(final_score * 100).
   Alasannya: perbandingan bilangan pecahan (float) dengan '==' rawan galat
   pembulatan (misal 72.666...); dengan kunci bulat, target 72.67 dan nilai
   72.666... dipetakan ke kunci yang sama (7267).
5. Mengurutkan seluruh data ascending berdasarkan score_key (stabil, mergesort;
   nilai sama diurutkan menurut student_id).
6. Subset ukuran n diambil dari data terurut dengan pengambilan berjarak sama
   (evenly spaced), sehingga subset tetap terurut dan mencakup rentang nilai
   dari terendah sampai tertinggi.
"""

import os
from bisect import bisect_left, bisect_right

import pandas as pd

DATA_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "StudentsPerformance.csv")

COLUMN_MAP = {
    "gender": "gender",
    "race/ethnicity": "race_ethnicity",
    "parental level of education": "parental_education",
    "lunch": "lunch",
    "test preparation course": "test_preparation",
    "math score": "math_score",
    "reading score": "reading_score",
    "writing score": "writing_score",
}


def score_to_key(score):
    """Mengubah nilai (float/str) menjadi kunci bulat. Raise ValueError jika tidak valid."""
    try:
        value = float(score)
    except (TypeError, ValueError):
        raise ValueError("Target harus berupa angka.")
    if value != value or value in (float("inf"), float("-inf")):
        raise ValueError("Target harus berupa angka yang valid.")
    if value < 0 or value > 100:
        raise ValueError("Target final score harus berada pada rentang 0 sampai 100.")
    return int(round(value * 100))


def key_to_score(key):
    return round(key / 100, 2)


def is_sorted_ascending(arr):
    return all(arr[i] <= arr[i + 1] for i in range(len(arr) - 1))


class DatasetService:
    def __init__(self, path=DATA_PATH):
        df = pd.read_csv(path)
        missing = set(COLUMN_MAP) - set(df.columns)
        if missing:
            raise ValueError(f"Kolom dataset tidak lengkap: {missing}")
        df = df.rename(columns=COLUMN_MAP)

        df.insert(0, "student_id", [f"S{i + 1:04d}" for i in range(len(df))])
        df["final_score"] = (df["math_score"] + df["reading_score"] + df["writing_score"]) / 3
        df["score_key"] = (df["final_score"] * 100).round().astype(int)

        df = df.sort_values(["score_key", "student_id"], kind="mergesort").reset_index(drop=True)

        self.df = df
        self.records = df.to_dict("records")
        self.keys = df["score_key"].tolist()
        if not is_sorted_ascending(self.keys):
            raise RuntimeError("Dataset gagal diurutkan.")
        self._cache = {}

    @property
    def total(self):
        return len(self.records)

    # ---------- subset ----------
    def subset_indices(self, n):
        n = self.validate_size(n)
        N = self.total
        if n == 1:
            return [0]
        # floor(i*(N-1)/(n-1)) selalu naik ketat karena N >= n
        return [i * (N - 1) // (n - 1) for i in range(n)]

    def get_subset(self, n):
        """Mengembalikan (keys, records) berukuran n yang sudah terurut."""
        n = self.validate_size(n)
        if n not in self._cache:
            idx = self.subset_indices(n)
            keys = [self.keys[i] for i in idx]
            recs = [self.records[i] for i in idx]
            assert is_sorted_ascending(keys)
            self._cache[n] = (keys, recs)
        return self._cache[n]

    def validate_size(self, n):
        try:
            n_int = int(n)
        except (TypeError, ValueError):
            raise ValueError("Input size harus berupa bilangan bulat.")
        if isinstance(n, float) and not float(n).is_integer():
            raise ValueError("Input size harus berupa bilangan bulat.")
        if n_int < 1:
            raise ValueError("Input size minimal 1.")
        if n_int > self.total:
            raise ValueError(f"Input size maksimal {self.total} (jumlah data dalam dataset).")
        return n_int

    # ---------- informasi ----------
    @staticmethod
    def count_equal(keys, key):
        """Jumlah elemen bernilai sama (informasi tambahan, di luar pengukuran waktu)."""
        return bisect_right(keys, key) - bisect_left(keys, key)

    @staticmethod
    def public_record(rec):
        return {
            "student_id": rec["student_id"],
            "gender": rec["gender"],
            "race_ethnicity": rec["race_ethnicity"],
            "parental_education": rec["parental_education"],
            "lunch": rec["lunch"],
            "test_preparation": rec["test_preparation"],
            "math_score": int(rec["math_score"]),
            "reading_score": int(rec["reading_score"]),
            "writing_score": int(rec["writing_score"]),
            "final_score": key_to_score(rec["score_key"]),
        }

    def info(self):
        fs = self.df["final_score"]
        unique = self.df["score_key"].nunique()
        return {
            "name": "Students Performance in Exams",
            "source": "https://www.kaggle.com/datasets/spscientist/students-performance-in-exams",
            "total_rows": self.total,
            "max_input_size": self.total,
            "columns": list(COLUMN_MAP.keys()),
            "final_score_formula": "(math score + reading score + writing score) / 3",
            "final_score_min": round(float(fs.min()), 2),
            "final_score_max": round(float(fs.max()), 2),
            "final_score_mean": round(float(fs.mean()), 2),
            "unique_final_scores": int(unique),
            "duplicate_rows": int(self.total - unique),
            "sorted": is_sorted_ascending(self.keys),
            "sample": [self.public_record(r) for r in self.records[:5]],
        }
