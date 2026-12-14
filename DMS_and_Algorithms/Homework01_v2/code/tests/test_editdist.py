"""Kiểm thử: các cách cài cho cùng kết quả, khớp thư viện tham chiếu
(rapidfuzz) và thỏa các tiên đề của một metric."""
from __future__ import annotations

import random
from pathlib import Path

import pytest
from rapidfuzz.distance import Levenshtein as RF

from editdist.algorithms import (
    ALGORITHMS,
    CallCounter,
    align,
    banded,
    dp_two_rows,
    naive_recursive,
)
from editdist.text import corpus_error_rate, normalize, wer

RNG = random.Random(2026)
HYP_CSV = Path(__file__).resolve().parents[1] / "data" / "hypotheses.csv"


def rand_pair(max_len: int, alphabet: str) -> tuple[str, str]:
    a = "".join(RNG.choice(alphabet) for _ in range(RNG.randint(0, max_len)))
    b = "".join(RNG.choice(alphabet) for _ in range(RNG.randint(0, max_len)))
    return a, b


RANDOM_PAIRS = [rand_pair(40, "acgt") for _ in range(600)] + [
    rand_pair(80, "abcdefghij") for _ in range(400)
]
EDGE_CASES = [("", ""), ("", "abc"), ("abc", ""), ("a", "a"), ("kitten", "sitting"),
              ("flaw", "lawn"), ("intention", "execution"), ("abc", "cba")]


@pytest.mark.parametrize("name", list(ALGORITHMS))
def test_matches_rapidfuzz_random(name):
    fn = ALGORITHMS[name]
    for a, b in EDGE_CASES + RANDOM_PAIRS:  # 1008 cặp
        assert fn(a, b) == RF.distance(a, b), (name, a, b)


@pytest.mark.parametrize("name", list(ALGORITHMS))
def test_word_level(name):
    fn = ALGORITHMS[name]
    vocab = ["the", "cat", "sat", "on", "a", "mat", "dog", "ran"]
    for _ in range(300):
        r = [RNG.choice(vocab) for _ in range(RNG.randint(0, 25))]
        h = [RNG.choice(vocab) for _ in range(RNG.randint(0, 25))]
        assert fn(r, h) == RF.distance(r, h)


def test_naive_small_and_call_growth():
    for a, b in [p for p in RANDOM_PAIRS if len(p[0]) <= 6 and len(p[1]) <= 6][:50]:
        assert naive_recursive(a, b) == RF.distance(a, b)
    c5, c7 = CallCounter(), CallCounter()
    naive_recursive("abcde", "vwxyz", c5)
    naive_recursive("abcdefg", "tuvwxyz", c7)
    assert c7.calls > 10 * c5.calls  # tăng theo hàm mũ


def test_banded_threshold():
    for a, b in RANDOM_PAIRS[:300]:
        d = RF.distance(a, b)
        for k in (0, 1, 3, 8, 20, 50):
            got = banded(a, b, k)
            assert got == (d if d <= k else None)


def test_alignment_consistent():
    for a, b in RANDOM_PAIRS[:300]:
        al = align(a, b)
        cnt = al.counts
        assert al.distance == cnt["S"] + cnt["D"] + cnt["I"] == RF.distance(a, b)
        assert cnt["C"] + cnt["S"] + cnt["D"] == len(a)
        assert cnt["C"] + cnt["S"] + cnt["I"] == len(b)
        # Áp dụng các phép biến đổi lên a phải thu được b
        rebuilt = "".join(y for op, _, y in al.ops if op in "CSI")
        assert rebuilt == b


def test_metric_axioms():
    for _ in range(200):
        x, y = rand_pair(15, "ab")
        z = rand_pair(15, "ab")[0]
        assert dp_two_rows(x, y) == dp_two_rows(y, x)
        assert (dp_two_rows(x, y) == 0) == (x == y)
        assert dp_two_rows(x, z) <= dp_two_rows(x, y) + dp_two_rows(y, z)


def test_wer_examples():
    assert normalize("Hello, World!  It's ME.") == "hello world it's me"
    assert wer("the cat sat on the mat", "the cat sat on mat") == pytest.approx(1 / 6)
    assert wer("a b c", "a x c d") == pytest.approx(2 / 3)


@pytest.mark.skipif(not HYP_CSV.exists(), reason="chưa sinh dữ liệu thật")
def test_real_data_matches_reference():
    import pandas as pd

    df = pd.read_csv(HYP_CSV, keep_default_na=False)
    sample = df.sample(n=min(500, len(df)), random_state=0)
    for col in [c for c in df.columns if c.startswith("hyp_")]:
        pairs = list(zip(sample["ref"], sample[col]))
        for name, fn in ALGORITHMS.items():
            ours = corpus_error_rate(pairs, "word", fn)["errors"]
            theirs = sum(RF.distance(r.split(), h.split()) for r, h in pairs)
            assert ours == theirs, (col, name)
