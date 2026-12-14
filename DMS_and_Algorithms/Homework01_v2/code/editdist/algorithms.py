"""Các thuật toán tính khoảng cách soạn thảo (Levenshtein) giữa hai dãy.

Mọi hàm nhận hai dãy bất kỳ ``a`` (tham chiếu, độ dài n) và ``b`` (giả thuyết,
độ dài m) có phần tử so sánh được bằng ``==``: có thể là ``str`` (mức ký tự,
dùng cho CER) hoặc ``list[str]`` (mức từ, dùng cho WER). Ba phép biến đổi
(chèn, xóa, thay) đều có chi phí 1.

Công thức truy hồi chung (D[i][j] = khoảng cách giữa a[:i] và b[:j]):

    D[i][0] = i,  D[0][j] = j
    D[i][j] = min( D[i-1][j]   + 1,                 # xóa a[i-1]
                   D[i][j-1]   + 1,                 # chèn b[j-1]
                   D[i-1][j-1] + [a[i-1] != b[j-1]] )  # khớp / thay
"""
from __future__ import annotations

import sys
import threading
from collections import Counter
from dataclasses import dataclass, field
from typing import Callable, Hashable, Sequence

Seq = Sequence[Hashable]


# --------------------------------------------------------------------------
# 1. Đệ quy thuần (cây quay lui không ghi nhớ) – O(3^(n+m))
# --------------------------------------------------------------------------
@dataclass
class CallCounter:
    calls: int = 0


def naive_recursive(a: Seq, b: Seq, counter: CallCounter | None = None) -> int:
    """Duyệt toàn bộ cây phân nhánh 3 hướng, không ghi nhớ.

    Đây chính là một thủ tục quay lui: tại mỗi nút ta *thử* ba lựa chọn cho
    phần tử cuối (xóa / chèn / khớp-thay), giải bài toán con rồi *lùi lại*
    để thử lựa chọn kế tiếp. Số lời gọi tăng theo hàm mũ.
    """
    c = counter if counter is not None else CallCounter()

    def rec(i: int, j: int) -> int:
        c.calls += 1
        if i == 0:
            return j
        if j == 0:
            return i
        cost = 0 if a[i - 1] == b[j - 1] else 1
        # Thử lần lượt cả ba nhánh (kể cả khi a[i-1] == b[j-1]) để phản ánh
        # đúng cây tìm kiếm của công thức truy hồi tổng quát.
        return min(rec(i - 1, j) + 1, rec(i, j - 1) + 1, rec(i - 1, j - 1) + cost)

    return rec(len(a), len(b))


# --------------------------------------------------------------------------
# 2. Đệ quy có ghi nhớ (top-down DP) – O(nm) thời gian, O(nm) bộ nhớ
# --------------------------------------------------------------------------
def memo_topdown(a: Seq, b: Seq) -> int:
    """Cùng cây đệ quy như ``naive_recursive`` nhưng mỗi bài toán con (i, j)
    chỉ được giải một lần nhờ bảng ghi nhớ.

    Độ sâu đệ quy tối đa là n + m, nên với dãy dài hãy gọi qua
    :func:`run_with_big_stack`.
    """
    memo: dict[tuple[int, int], int] = {}

    def rec(i: int, j: int) -> int:
        if i == 0:
            return j
        if j == 0:
            return i
        key = (i, j)
        hit = memo.get(key)
        if hit is not None:
            return hit
        cost = 0 if a[i - 1] == b[j - 1] else 1
        val = min(rec(i - 1, j) + 1, rec(i, j - 1) + 1, rec(i - 1, j - 1) + cost)
        memo[key] = val
        return val

    try:
        return rec(len(a), len(b))
    finally:
        # ``rec`` tự tham chiếu qua closure nên (rec, memo) là rác vòng, chỉ
        # được thu hồi khi bộ gom rác chạy. Xóa bảng ngay để hàng trăm lời gọi
        # liên tiếp (chấm cả tập dữ liệu) không tích tụ bộ nhớ.
        memo.clear()


def run_with_big_stack(fn: Callable, *args, stack_mb: int = 512, **kwargs):
    """Chạy ``fn`` trong một luồng có stack lớn để đệ quy sâu (n + m lớn).

    Windows từ chối stack từ 256 MiB trở lên (``ValueError: size not valid``)
    và cấp phát thật (commit) toàn bộ stack ngay khi tạo luồng, nên việc tạo
    luồng có thể thất bại khi máy sắp hết bộ nhớ (``RuntimeError: can't start
    new thread``). Cả hai trường hợp đều được xử lý bằng cách lùi về 64 MiB
    rồi 16 MiB. Mức này vẫn thừa: từ Python 3.11, lời gọi Python-gọi-Python
    không dùng thêm stack C (đã thử độ sâu 20 000 với stack 8 MiB).
    """
    result: list = []
    error: list = []

    def target():
        old = sys.getrecursionlimit()
        sys.setrecursionlimit(1_000_000)
        try:
            result.append(fn(*args, **kwargs))
        except BaseException as e:  # noqa: BLE001 – chuyển lỗi về luồng chính
            error.append(e)
        finally:
            sys.setrecursionlimit(old)

    old_size = threading.stack_size()
    sizes = (stack_mb, 64, 16)
    try:
        for k, mb in enumerate(sizes):
            last = k == len(sizes) - 1
            try:
                threading.stack_size(mb * 1024 * 1024)
                t = threading.Thread(target=target)
                t.start()
            except (ValueError, RuntimeError):
                # ValueError: hệ điều hành không cho stack lớn như vậy;
                # RuntimeError: không đủ bộ nhớ để cấp stack cho luồng mới.
                if last:
                    raise
                continue
            t.join()
            break
    finally:
        threading.stack_size(old_size)
    if error:
        raise error[0]
    return result[0]


# --------------------------------------------------------------------------
# 3. Bottom-up DP, bảng đầy đủ (Wagner–Fischer) – O(nm) thời gian và bộ nhớ
# --------------------------------------------------------------------------
def dp_table(a: Seq, b: Seq) -> list[list[int]]:
    """Trả về toàn bộ bảng D kích thước (n+1) x (m+1)."""
    n, m = len(a), len(b)
    D = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        D[i][0] = i
    for j in range(m + 1):
        D[0][j] = j
    for i in range(1, n + 1):
        ai = a[i - 1]
        row, prev = D[i], D[i - 1]
        for j in range(1, m + 1):
            cost = 0 if ai == b[j - 1] else 1
            x = prev[j] + 1
            y = row[j - 1] + 1
            z = prev[j - 1] + cost
            row[j] = x if x < y and x < z else (y if y < z else z)
    return D


def dp_bottomup(a: Seq, b: Seq) -> int:
    return dp_table(a, b)[len(a)][len(b)]


@dataclass
class Alignment:
    distance: int
    ops: list[tuple[str, Hashable | None, Hashable | None]] = field(default_factory=list)

    @property
    def counts(self) -> Counter:
        """Số phép C (đúng), S (thay), D (xóa), I (chèn)."""
        return Counter(op for op, _, _ in self.ops)


def align(a: Seq, b: Seq) -> Alignment:
    """Bảng đầy đủ + truy vết ngược để khôi phục dãy phép biến đổi.

    Thứ tự ưu tiên khi hòa: khớp/thay → xóa → chèn. Quy tắc khác có thể cho
    cách chia S/D/I khác nhưng cùng tổng S + D + I.
    """
    D = dp_table(a, b)
    i, j = len(a), len(b)
    ops: list = []
    while i > 0 or j > 0:
        if i > 0 and j > 0:
            cost = 0 if a[i - 1] == b[j - 1] else 1
            if D[i][j] == D[i - 1][j - 1] + cost:
                ops.append(("C" if cost == 0 else "S", a[i - 1], b[j - 1]))
                i, j = i - 1, j - 1
                continue
        if i > 0 and D[i][j] == D[i - 1][j] + 1:
            ops.append(("D", a[i - 1], None))
            i -= 1
        else:
            ops.append(("I", None, b[j - 1]))
            j -= 1
    ops.reverse()
    return Alignment(D[len(a)][len(b)], ops)


# --------------------------------------------------------------------------
# 4. Bottom-up DP tiết kiệm bộ nhớ – O(nm) thời gian, O(min(n, m)) bộ nhớ
# --------------------------------------------------------------------------
def dp_two_rows(a: Seq, b: Seq) -> int:
    """Chỉ giữ hai hàng liên tiếp; hoán đổi để hàng có độ dài min(n, m)."""
    if len(a) < len(b):
        a, b = b, a  # khoảng cách đối xứng
    m = len(b)
    prev = list(range(m + 1))
    cur = [0] * (m + 1)
    for i in range(1, len(a) + 1):
        ai = a[i - 1]
        cur[0] = i
        for j in range(1, m + 1):
            cost = 0 if ai == b[j - 1] else 1
            x = prev[j] + 1
            y = cur[j - 1] + 1
            z = prev[j - 1] + cost
            cur[j] = x if x < y and x < z else (y if y < z else z)
        prev, cur = cur, prev
    return prev[m]


# --------------------------------------------------------------------------
# 5. DP dải hẹp (Ukkonen) – O(k * min(n, m)) khi biết ngưỡng k
# --------------------------------------------------------------------------
def banded(a: Seq, b: Seq, k: int) -> int | None:
    """Chỉ tính các ô có |i - j| <= k.

    Trả về khoảng cách nếu nó <= k, ngược lại trả về ``None``. Đúng vì mọi
    đường đi đi qua ô có |i - j| > k đều có chi phí > k (mỗi bước lệch đường
    chéo tốn ít nhất 1).
    """
    n, m = len(a), len(b)
    if abs(n - m) > k:
        return None
    INF = k + 1
    # Lưu mỗi hàng dưới dạng mảng độ rộng 2k+1, chỉ số t = j - i + k.
    width = 2 * k + 1
    prev = [INF] * width
    for j in range(0, min(m, k) + 1):
        prev[j + k] = j
    for i in range(1, n + 1):
        cur = [INF] * width
        ai = a[i - 1]
        lo = max(0, i - k)
        hi = min(m, i + k)
        for j in range(lo, hi + 1):
            t = j - i + k
            if j == 0:
                cur[t] = i
                continue
            # D[i-1][j-1] ở cùng chỉ số t trong hàng trước
            best = prev[t] + (0 if ai == b[j - 1] else 1)
            # D[i-1][j] ở chỉ số t+1 trong hàng trước
            if t + 1 < width:
                v = prev[t + 1] + 1
                if v < best:
                    best = v
            # D[i][j-1] ở chỉ số t-1 trong hàng hiện tại
            if t - 1 >= 0:
                v = cur[t - 1] + 1
                if v < best:
                    best = v
            cur[t] = best if best < INF else INF
        prev = cur
    d = prev[m - n + k]
    return d if d <= k else None


def banded_doubling(a: Seq, b: Seq) -> int:
    """Không cần biết trước k: thử k = 1, 2, 4, ... cho tới khi thành công.

    Tổng chi phí O(d * min(n, m)) với d là khoảng cách thật (chuỗi hình học).
    """
    k = max(1, abs(len(a) - len(b)))
    while True:
        d = banded(a, b, k)
        if d is not None:
            return d
        k *= 2


# --------------------------------------------------------------------------
# 6. Bit-parallel (Myers 1999, dạng của Hyyrö 2001) – O(n * ceil(m / w))
# --------------------------------------------------------------------------
def myers_bitparallel(a: Seq, b: Seq) -> int:
    """Biểu diễn mỗi hàng D[i][·] (dọc theo dãy ngắn hơn; là "cột" trong cách
    trình bày gốc của Myers) bằng hai vector bit độ chênh lệch (+1 / -1) và
    cập nhật cả hàng bằng vài phép toán bit.

    Python dùng số nguyên độ dài tùy ý nên một "word" ở đây dài m bit (m là
    độ dài dãy ngắn hơn). CPython lưu số nguyên thành các "chữ số" 30 bit, nên
    chi phí mỗi phép toán là O(m / 30) ở mức máy.
    """
    if len(b) > len(a):
        a, b = b, a
    m = len(b)
    if m == 0:
        return len(a)
    peq: dict[Hashable, int] = {}
    for idx, sym in enumerate(b):
        peq[sym] = peq.get(sym, 0) | (1 << idx)
    mask = (1 << m) - 1
    high = 1 << (m - 1)
    pv, mv, score = mask, 0, m
    for sym in a:
        eq = peq.get(sym, 0)
        xv = eq | mv
        xh = (((eq & pv) + pv) ^ pv) | eq
        ph = mv | (~(xh | pv) & mask)
        mh = pv & xh
        if ph & high:
            score += 1
        elif mh & high:
            score -= 1
        ph = ((ph << 1) | 1) & mask
        mh = (mh << 1) & mask
        pv = mh | (~(xv | ph) & mask)
        mv = ph & xv
    return score


ALGORITHMS: dict[str, Callable[[Seq, Seq], int]] = {
    "memo_topdown": lambda a, b: run_with_big_stack(memo_topdown, a, b),
    "dp_bottomup": dp_bottomup,
    "dp_two_rows": dp_two_rows,
    "banded_doubling": banded_doubling,
    "myers_bitparallel": myers_bitparallel,
}
