"""Bài 2 – Minh họa phương pháp quay lui: bài toán Tổng tập con (Subset Sum).

Cho n số nguyên dương w[0..n-1] và số T. Liệt kê mọi tập con có tổng đúng
bằng T. Nghiệm được biểu diễn bởi vector x[0..n-1] với x[i] ∈ {1, 0}
(chọn / không chọn w[i]).

Hai phiên bản của cùng lược đồ Try(i):
* ``backtrack_plain``  – chỉ kiểm tra ở lá (vét cạn có hệ thống, 2^(n+1)-1 nút);
* ``backtrack_pruned`` – sắp xếp giảm dần + hai điều kiện cắt nhánh:
    (1) s + w[i] > T           → không thể chọn w[i]; chỉ còn nhánh "không
                                  chọn" (các số đứng sau nhỏ hơn nên vẫn có
                                  thể chọn được, không cắt cả nhánh);
    (2) s + rest[i] < T         → kể cả chọn hết phần còn lại cũng không đủ.
  Ngoài ra khi s = T thì ghi nhận nghiệm và dừng nhánh (mọi w đều dương).
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field


@dataclass
class Stats:
    nodes: int = 0                       # số nút đã thăm trên cây tìm kiếm
    solutions: list[tuple[int, ...]] = field(default_factory=list)
    trace: list[str] = field(default_factory=list)  # nhật ký chạy tay (tùy chọn)


def backtrack_plain(w: list[int], T: int, keep_trace: bool = False) -> Stats:
    n, st = len(w), Stats()
    x = [0] * n

    def try_(i: int, s: int) -> None:
        st.nodes += 1
        if i == n:
            if s == T:
                st.solutions.append(tuple(x))
            return
        for v in (1, 0):          # thử lần lượt các giá trị có thể của x[i]
            x[i] = v              # ghi nhận
            try_(i + 1, s + v * w[i])
            x[i] = 0              # quay lui: hủy ghi nhận

    try_(0, 0)
    return st


def backtrack_pruned(w: list[int], T: int, keep_trace: bool = False) -> Stats:
    order = sorted(range(len(w)), key=lambda k: -w[k])
    ws = [w[k] for k in order]
    n, st = len(ws), Stats()
    rest = [0] * (n + 1)          # rest[i] = ws[i] + ... + ws[n-1]
    for i in range(n - 1, -1, -1):
        rest[i] = rest[i + 1] + ws[i]
    x = [0] * n

    def log(msg: str, depth: int) -> None:
        if keep_trace:
            st.trace.append("  " * depth + msg)

    def try_(i: int, s: int) -> None:
        st.nodes += 1
        if s == T:                                 # đã đủ: phần còn lại = 0
            sol = [0] * n
            for k in range(i):
                sol[order[k]] = x[k]
            st.solutions.append(tuple(sol))
            log(f"i={i} s={s}: tìm được nghiệm", i)
            return
        if i == n or s + rest[i] < T:              # cắt nhánh (2)
            log(f"i={i} s={s}: cắt (s+rest={s + rest[i]} < {T})", i)
            return
        if s + ws[i] <= T:                         # điều kiện chấp nhận (1)
            x[i] = 1
            log(f"chọn {ws[i]} -> s={s + ws[i]}", i)
            try_(i + 1, s + ws[i])
            x[i] = 0
        else:
            log(f"không thể chọn {ws[i]} (s+w={s + ws[i]} > {T})", i)
        log(f"bỏ {ws[i]}", i)
        try_(i + 1, s)

    try_(0, 0)
    return st


def demo() -> None:
    w, T = [7, 5, 4, 3, 2], 10
    p, q = backtrack_plain(w, T), backtrack_pruned(w, T, keep_trace=True)
    print("w =", w, "T =", T)
    print("Nghiệm (vét cạn):", sorted(p.solutions), "| số nút:", p.nodes)
    print("Nghiệm (cắt nhánh):", sorted(q.solutions), "| số nút:", q.nodes)
    print("\n".join(q.trace))


def random_instance(n: int, rng: random.Random) -> tuple[list[int], int]:
    w = [rng.randint(1, 1000) for _ in range(n)]
    return w, sum(w) // 2


if __name__ == "__main__":
    demo()
