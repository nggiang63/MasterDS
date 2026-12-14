"""Chuẩn hóa văn bản và tính WER / CER dựa trên các thuật toán edit distance."""
from __future__ import annotations

import re
import unicodedata
from collections import Counter
from typing import Callable, Iterable

from .algorithms import align, dp_two_rows

_PUNCT = re.compile(r"[^\w\s']", flags=re.UNICODE)
_SPACES = re.compile(r"\s+")


def normalize(text: str) -> str:
    """Chữ thường, chuẩn NFC, bỏ dấu câu (giữ dấu nháy đơn), gộp khoảng trắng."""
    text = unicodedata.normalize("NFC", text).lower()
    text = _PUNCT.sub(" ", text)
    return _SPACES.sub(" ", text).strip()


def words(text: str) -> list[str]:
    return text.split()


def wer(ref: str, hyp: str, dist: Callable = dp_two_rows) -> float:
    r = words(ref)
    return dist(r, words(hyp)) / max(1, len(r))


def cer(ref: str, hyp: str, dist: Callable = dp_two_rows) -> float:
    return dist(ref, hyp) / max(1, len(ref))


def corpus_error_rate(
    pairs: Iterable[tuple[str, str]], level: str = "word", dist: Callable = dp_two_rows
) -> dict:
    """WER/CER trên cả tập = tổng số lỗi / tổng độ dài tham chiếu
    (cách tính chuẩn của sclite, không phải trung bình WER từng câu)."""
    errors = total = 0
    for ref, hyp in pairs:
        r, h = (words(ref), words(hyp)) if level == "word" else (ref, hyp)
        errors += dist(r, h)
        total += len(r)
    return {"errors": errors, "ref_len": total, "rate": errors / max(1, total)}


def corpus_sdi(pairs: Iterable[tuple[str, str]]) -> Counter:
    """Tổng số từ đúng (C), thay (S), xóa (D), chèn (I) trên cả tập."""
    total: Counter = Counter()
    for ref, hyp in pairs:
        total.update(align(words(ref), words(hyp)).counts)
    return total
