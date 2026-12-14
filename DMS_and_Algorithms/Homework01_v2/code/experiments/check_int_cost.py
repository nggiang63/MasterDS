"""Phép thử phụ cho nhận xét "hệ số mũ hơi lớn hơn 2" ở Bài 3.

CPython tạo sẵn các số nguyên từ -5 tới 256; mọi giá trị lớn hơn phải cấp
phát một đối tượng mới mỗi lần tính. Khi n tăng, ngày càng nhiều ô của bảng
D vượt 256, nên chi phí *mỗi ô* tăng dần dù số ô vẫn đúng bằng n·m.

Script chạy cùng vòng lặp QHĐ hai hàng trên cùng một cặp dãy thật hai lần:
giữ nguyên giá trị (mọi ô <= 256) và cộng thêm 1000 vào mọi ô (mọi ô > 256).
Phép cộng hằng số không đổi kết quả min, nên chênh lệch thời gian chỉ do
chi phí tạo số nguyên lớn.

    cd code && python -m experiments.check_int_cost
"""
from __future__ import annotations

import csv
import sys
import time
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data" / "hypotheses.csv"


def two_rows_offset(a: list[str], b: list[str], off: int) -> int:
    """QHĐ hai hàng, mọi giá trị trong bảng được dịch thêm ``off``."""
    m = len(b)
    prev = list(range(off, off + m + 1))
    cur = [0] * (m + 1)
    for i in range(1, len(a) + 1):
        ai = a[i - 1]
        cur[0] = i + off
        for j in range(1, m + 1):
            cost = 0 if ai == b[j - 1] else 1
            x = prev[j] + 1
            y = cur[j - 1] + 1
            z = prev[j - 1] + cost
            cur[j] = x if x < y and x < z else (y if y < z else z)
        prev, cur = cur, prev
    return prev[m] - off


def main(n_words: int = 200, repeat: int = 7) -> None:
    ref: list[str] = []
    hyp: list[str] = []
    with open(DATA, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            ref += row["ref"].split()
            hyp += row["hyp_tiny"].split()
            if len(ref) >= n_words:
                break
    cells = len(ref) * len(hyp)
    print(f"Python {sys.version.split()[0]}, n={len(ref)}, m={len(hyp)}")
    base = None
    for off in (0, 1000):
        best = float("inf")
        for _ in range(repeat):
            t0 = time.perf_counter()
            d = two_rows_offset(ref, hyp, off)
            best = min(best, time.perf_counter() - t0)
        base = base or best
        print(f"dịch +{off:<5d} d={d:<3d} {1e9 * best / cells:6.1f} ns/ô "
              f"({100 * (best / base - 1):+.0f}% so với không dịch)")


if __name__ == "__main__":
    main()
