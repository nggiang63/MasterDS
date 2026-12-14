"""Chạy toàn bộ thực nghiệm của Bài 3 và Bài 2, sinh hình (PDF), bảng (.tex)
và số liệu (CSV) cho báo cáo.

    python -m experiments.run_all            # tất cả
    python -m experiments.run_all --quick    # bản rút gọn để thử nhanh
"""
from __future__ import annotations

import argparse
import json
import platform
import random
import statistics
import subprocess
import time
import tracemalloc
from collections import Counter, OrderedDict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from rapidfuzz.distance import Levenshtein as RF  # noqa: E402

from backtracking.subset_sum import backtrack_plain, backtrack_pruned, random_instance  # noqa: E402
from editdist.algorithms import (  # noqa: E402
    CallCounter,
    align,
    banded_doubling,
    dp_bottomup,
    dp_two_rows,
    memo_topdown,
    myers_bitparallel,
    naive_recursive,
    run_with_big_stack,
)

CODE = Path(__file__).resolve().parents[1]
REPORT = CODE.parent / "report"
FIG, TAB, RES = REPORT / "figures", REPORT / "tables", CODE / "results"
DATA = CODE / "data" / "hypotheses.csv"
SEED = 2026

# ---- Màu và marker cố định theo thực thể (bảng màu tham chiếu, chế độ sáng) ----
TEXT, TEXT2, GRID = "#191919", "#666666", "#e5e5e5"
ALGO = OrderedDict([
    # khóa: (nhãn hiển thị, màu, marker)
    ("memo_topdown", ("Đệ quy có ghi nhớ", "#257de0", "o")),
    ("dp_bottomup", ("QHĐ bảng đầy đủ", "#f47230", "s")),
    ("dp_two_rows", ("QHĐ hai hàng", "#00b894", "^")),
    ("banded_doubling", ("QHĐ dải hẹp (Ukkonen)", "#f2a600", "D")),
    ("myers_bitparallel", ("Bit-parallel (Myers)", "#ee7fac", "v")),
    ("naive_recursive", ("Đệ quy thuần", "#008a17", "P")),
])
FUNCS = {
    "memo_topdown": lambda a, b: run_with_big_stack(memo_topdown, a, b),
    "dp_bottomup": dp_bottomup,
    "dp_two_rows": dp_two_rows,
    "banded_doubling": banded_doubling,
    "myers_bitparallel": myers_bitparallel,
}
MODEL = OrderedDict([("tiny", ("Whisper-tiny.en", "#6a4ce2")),
                     ("base", ("Whisper-base.en", "#ec4647"))])


def style() -> None:
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 8,
        "axes.edgecolor": TEXT2, "axes.labelcolor": TEXT, "axes.linewidth": 0.6,
        "xtick.color": TEXT2, "ytick.color": TEXT2,
        "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6,
        "axes.spines.top": False, "axes.spines.right": False,
        "legend.frameon": False, "lines.linewidth": 1.6, "lines.markersize": 4,
        "figure.dpi": 150, "savefig.bbox": "tight",
    })


def log_xticks(ax, values) -> None:
    """Đặt tick trục x (log) đúng tại các giá trị đã đo, ghi số nguyên."""
    from matplotlib.ticker import FixedLocator, NullLocator
    vals = sorted({int(v) for v in values})
    ax.xaxis.set_major_locator(FixedLocator(vals))
    ax.xaxis.set_minor_locator(NullLocator())
    ax.set_xticklabels([f"{v:,}".replace(",", "\u2009") for v in vals])


def save(fig, name: str) -> None:
    fig.savefig(FIG / f"{name}.pdf")
    fig.savefig(RES / f"{name}.png", dpi=110)
    plt.close(fig)


def timeit(fn, *args, repeat: int = 5) -> tuple[float, float, float]:
    """Trả về (min, q1, q3) thời gian chạy tính bằng giây.

    Báo cáo giá trị nhỏ nhất như khuyến nghị của module timeit: trên máy dùng
    chung, tải của tiến trình khác chỉ có thể làm phép đo chậm đi, nên giá trị
    nhỏ nhất ổn định nhất; q1–q3 dùng để vẽ dải dao động.
    """
    ts = []
    for _ in range(repeat):
        t0 = time.perf_counter()
        fn(*args)
        ts.append(time.perf_counter() - t0)
    q = np.percentile(ts, [25, 75])
    return float(min(ts)), float(q[0]), float(q[1])


def time_interleaved(funcs: dict, *args, repeat: int = 7) -> dict[str, np.ndarray]:
    """Đo xen kẽ: mỗi vòng chạy lần lượt mọi thuật toán trên cùng dữ liệu, để
    chúng chịu cùng trạng thái máy (tải, xung nhịp). Trả về thời gian từng vòng."""
    ts = {k: [] for k in funcs}
    for _ in range(repeat):
        for k, fn in funcs.items():
            t0 = time.perf_counter()
            fn(*args)
            ts[k].append(time.perf_counter() - t0)
    return {k: np.array(v) for k, v in ts.items()}


def tex_escape(s: str) -> str:
    return (str(s).replace("\\", r"\textbackslash{}").replace("&", r"\&")
            .replace("%", r"\%").replace("_", r"\_").replace("#", r"\#")
            .replace("$", r"\$").replace("'", "'"))


# --------------------------------------------------------------------------
# Dữ liệu
# --------------------------------------------------------------------------
def load() -> pd.DataFrame:
    df = pd.read_csv(DATA, keep_default_na=False)
    df["chapter"] = df["id"].str.rsplit("-", n=1).str[0]
    return df


def long_pair(df: pd.DataFrame, n_words: int, col: str = "hyp_tiny") -> tuple[list, list]:
    """Ghép các câu thật (thứ tự cố định) thành một cặp dài ~n_words từ –
    mô phỏng việc chấm WER trên bản ghi dài không phân đoạn."""
    ref, hyp = [], []
    for r, h in zip(df["ref"], df[col]):
        ref += r.split()
        hyp += h.split()
        if len(ref) >= n_words:
            break
    return ref, hyp


# --------------------------------------------------------------------------
# E0. Mô tả dữ liệu + WER/CER toàn tập (mọi thuật toán phải cho cùng số lỗi)
# --------------------------------------------------------------------------
def exp_corpus(df: pd.DataFrame, quick: bool) -> dict:
    out: dict = {"n_utt": len(df), "n_spk": df["speaker"].nunique(),
                 "n_chapter": df["chapter"].nunique(),
                 "ref_words": int(df["ref"].str.split().str.len().sum()),
                 "ref_chars": int(df["ref"].str.len().sum()),
                 "max_words": int(df["ref"].str.split().str.len().max()),
                 "mean_words": float(df["ref"].str.split().str.len().mean())}
    rows = []
    sub = df.sample(n=300, random_state=SEED) if quick else df
    for m in MODEL:
        word_pairs = [(r.split(), h.split()) for r, h in zip(sub["ref"], sub[f"hyp_{m}"])]
        char_pairs = list(zip(sub["ref"], sub[f"hyp_{m}"]))
        ref_w = sum(len(r) for r, _ in word_pairs)
        ref_c = sum(len(r) for r, _ in char_pairs)
        gold_w = sum(RF.distance(r, h) for r, h in word_pairs)
        gold_c = sum(RF.distance(r, h) for r, h in char_pairs)
        for key, fn in FUNCS.items():
            for level, pairs, gold, total in (("word", word_pairs, gold_w, ref_w),
                                              ("char", char_pairs, gold_c, ref_c)):
                t0 = time.perf_counter()
                errs = sum(fn(r, h) for r, h in pairs)
                dt = time.perf_counter() - t0
                assert errs == gold, (m, key, level, errs, gold)
                rows.append({"model": m, "algo": key, "level": level, "errors": errs,
                             "ref_len": total, "rate": errs / total, "seconds": dt})
    res = pd.DataFrame(rows)
    res.to_csv(RES / "corpus.csv", index=False)

    # Bảng 1: WER/CER theo mô hình
    rate = res.groupby(["model", "level"])["rate"].first().unstack()
    errs = res.groupby(["model", "level"])["errors"].first().unstack()
    lines = [r"\begin{tabular}{lrrrr}", r"\toprule",
             r"Mô hình & Số lỗi từ & WER (\%) & Số lỗi ký tự & CER (\%) \\", r"\midrule"]
    for m, (label, _) in MODEL.items():
        lines.append(f"{label} & {errs.loc[m, 'word']:,} & {100 * rate.loc[m, 'word']:.2f} & "
                     f"{errs.loc[m, 'char']:,} & {100 * rate.loc[m, 'char']:.2f} \\\\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    (TAB / "corpus_wer.tex").write_text("\n".join(lines).replace(",", "\\,") + "\n", encoding="utf-8")

    # Bảng 2: thời gian chấm cả tập theo thuật toán
    t = res[res.model == "tiny"].pivot(index="algo", columns="level", values="seconds")
    lines = [r"\begin{tabular}{lrr}", r"\toprule",
             r"Thuật toán & WER (mức từ), giây & CER (mức ký tự), giây \\", r"\midrule"]
    for key in FUNCS:
        lines.append(f"{ALGO[key][0]} & {t.loc[key, 'word']:.2f} & {t.loc[key, 'char']:.2f} \\\\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    (TAB / "corpus_time.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")

    for m in MODEL:
        out[f"wer_{m}"] = float(rate.loc[m, "word"])
        out[f"cer_{m}"] = float(rate.loc[m, "char"])
    out["corpus_time"] = {k: {lvl: float(t.loc[k, lvl]) for lvl in ("word", "char")} for k in FUNCS}
    return out


# --------------------------------------------------------------------------
# E1. Thời gian theo kích thước (mức từ, dữ liệu thật ghép dài)
# --------------------------------------------------------------------------
def exp_scaling(df: pd.DataFrame, quick: bool) -> dict:
    sizes = [50, 100, 200, 400, 800] if quick else [50, 100, 200, 400, 800, 1600, 3200]
    rows = []
    for n in sizes:
        a, b = long_pair(df, n)
        gold = RF.distance(a, b)
        rep = 5
        for key, fn in FUNCS.items():
            if key == "memo_topdown" and n > 1600:
                continue
            assert fn(a, b) == gold
            med, q1, q3 = timeit(fn, a, b, repeat=rep)
            rows.append({"n": len(a), "m": len(b), "d": gold, "algo": key,
                         "t": med, "q1": q1, "q3": q3})
        print(f"  E1 n={len(a)} d={gold}", flush=True)
    res = pd.DataFrame(rows)
    res.to_csv(RES / "scaling.csv", index=False)

    slopes = {}
    fig, ax = plt.subplots(figsize=(4.7, 2.9))
    for key in FUNCS:
        s = res[res.algo == key]
        label, color, marker = ALGO[key]
        ax.plot(s.n, s["t"], color=color, marker=marker, label=label)
        ax.fill_between(s.n, s.q1, s.q3, color=color, alpha=0.15, linewidth=0)
        big = s[s.n >= 200]
        slopes[key] = float(np.polyfit(np.log(big.n), np.log(big["t"]), 1)[0])
    ax.set_xscale("log")
    ax.set_yscale("log")
    log_xticks(ax, res.n.unique())
    ax.set_xlabel("Số từ của tham chiếu n (thang log)")
    ax.set_ylabel("Thời gian (giây, thang log)")
    ax.legend(loc="upper left", fontsize=7)
    save(fig, "scaling")

    lines = [r"\begin{tabular}{l" + "r" * len(sizes) + "r}", r"\toprule",
             "Thuật toán & " + " & ".join(f"$n={int(x)}$" for x in sorted(res.n.unique()))
             + r" & Hệ số mũ \\", r"\midrule"]
    for key in FUNCS:
        s = res[res.algo == key].set_index("n")["t"]
        cells = [f"{1000 * s[x]:.1f}" if x in s.index else "--" for x in sorted(res.n.unique())]
        lines.append(f"{ALGO[key][0]} & " + " & ".join(cells) + f" & {slopes[key]:.2f} \\\\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    (TAB / "scaling.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return {"slopes": slopes,
            "max_n": int(res.n.max()),
            "d_at_max": int(res[res.n == res.n.max()].d.iloc[0])}


# --------------------------------------------------------------------------
# E2. Đệ quy thuần vs ghi nhớ: số lời gọi
# --------------------------------------------------------------------------
def exp_naive(df: pd.DataFrame, quick: bool) -> dict:
    # Lấy một câu thật có lỗi, cắt tiền tố n từ ở cả tham chiếu và giả thuyết.
    cand = df[(df.ref.str.split().str.len() >= 12) & (df.ref != df.hyp_tiny)]
    r_full, h_full = cand.iloc[0].ref.split(), cand.iloc[0].hyp_tiny.split()
    ns = range(1, 8) if quick else range(1, 10)
    rows = []
    for n in ns:
        a, b = r_full[:n], h_full[:n]
        c = CallCounter()
        t0 = time.perf_counter()
        d = naive_recursive(a, b, c)
        dt = time.perf_counter() - t0
        assert d == RF.distance(a, b)
        rows.append({"n": n, "naive_calls": c.calls, "naive_seconds": dt,
                     "memo_states": (n + 1) * (len(b) + 1)})
    res = pd.DataFrame(rows)
    res.to_csv(RES / "naive.csv", index=False)

    fig, ax = plt.subplots(figsize=(3.6, 2.4))
    lab, col, mk = ALGO["naive_recursive"]
    ax.plot(res.n, res.naive_calls, color=col, marker=mk, label=f"{lab}: số lời gọi")
    lab, col, mk = ALGO["memo_topdown"]
    ax.plot(res.n, res.memo_states, color=col, marker=mk, label=f"{lab}: số bài toán con")
    ax.set_yscale("log")
    ax.set_xticks(list(res.n))
    ax.set_xlabel("Độ dài n = m (số từ)")
    ax.set_ylabel("Số nút / bài toán con (log)")
    ax.legend(loc="upper left", fontsize=7)
    save(fig, "naive_vs_memo")

    lines = [r"\begin{tabular}{rrrr}", r"\toprule",
             r"$n$ & Lời gọi (A1) & Thời gian A1 (ms) & $(n+1)^2$ \\",
             r"\midrule"]
    for _, r in res.iterrows():
        lines.append(f"{int(r.n)} & {int(r.naive_calls):,} & {1000 * r.naive_seconds:.1f} & "
                     f"{int(r.memo_states):,} \\\\".replace(",", "\\,"))
    lines += [r"\bottomrule", r"\end{tabular}"]
    (TAB / "naive.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")
    last = res.iloc[-1]
    growth = float((res.naive_calls.iloc[-1] / res.naive_calls.iloc[-2]))
    per_call = float(last.naive_seconds / last.naive_calls)
    # Số lời gọi chính xác cho n = m = 20 theo truy hồi C(i,j) = 1 + C(i-1,j) + C(i,j-1) + C(i-1,j-1),
    # C(0,j) = C(i,0) = 1 (không phụ thuộc nội dung câu vì A1 luôn thử cả ba nhánh).
    C = [[1] * 21 for _ in range(21)]
    for i in range(1, 21):
        for j in range(1, 21):
            C[i][j] = 1 + C[i - 1][j] + C[i][j - 1] + C[i - 1][j - 1]
    assert C[int(last.n)][int(last.n)] == int(last.naive_calls)
    calls20 = float(C[20][20])
    return {"naive_per_call_us": 1e6 * per_call, "naive_calls20": calls20,
            "naive_years20": calls20 * per_call / (365.25 * 24 * 3600),
            "naive_max_n": int(last.n), "naive_max_calls": int(last.naive_calls),
            "naive_max_seconds": float(last.naive_seconds), "naive_growth": growth}


# --------------------------------------------------------------------------
# E3. Bộ nhớ đỉnh
# --------------------------------------------------------------------------
def exp_memory(df: pd.DataFrame, quick: bool) -> dict:
    sizes = [100, 200, 400] if quick else [100, 200, 400, 800, 1600]
    rows = []
    for n in sizes:
        a, b = long_pair(df, n)
        for key, fn in FUNCS.items():
            tracemalloc.start()
            fn(a, b)
            _, peak = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            rows.append({"n": len(a), "algo": key, "peak_kib": peak / 1024})
        print(f"  E3 n={len(a)}", flush=True)
    res = pd.DataFrame(rows)
    res.to_csv(RES / "memory.csv", index=False)

    fig, ax = plt.subplots(figsize=(4.7, 2.8))
    for key in FUNCS:
        s = res[res.algo == key]
        label, color, marker = ALGO[key]
        ax.plot(s.n, s.peak_kib, color=color, marker=marker, label=label)
    ax.set_xscale("log")
    ax.set_yscale("log")
    log_xticks(ax, res.n.unique())
    ax.set_xlabel("Số từ của tham chiếu n (thang log)")
    ax.set_ylabel("Bộ nhớ đỉnh (KiB, thang log)")
    ax.legend(loc="upper left", fontsize=7)
    save(fig, "memory")

    ns = sorted(res.n.unique())
    lines = [r"\begin{tabular}{l" + "r" * len(ns) + "}", r"\toprule",
             "Thuật toán & " + " & ".join(f"$n={x}$" for x in ns) + r" \\", r"\midrule"]
    for key in FUNCS:
        s = res[res.algo == key].set_index("n")["peak_kib"]
        lines.append(f"{ALGO[key][0]} & " + " & ".join(f"{s[x]:,.0f}" for x in ns)
                     .replace(",", "\\,") + r" \\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    (TAB / "memory.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")
    top = res[res.n == res.n.max()].set_index("algo")["peak_kib"]
    return {"mem_max_n": int(res.n.max()), "mem_peak_kib": {k: float(v) for k, v in top.items()}}


# --------------------------------------------------------------------------
# E4. Ảnh hưởng của khoảng cách d (tỉ lệ lỗi) lên các thuật toán
# --------------------------------------------------------------------------
def inject_errors(ref: list[str], rate: float, vocab: list[str], rng: random.Random) -> list[str]:
    """Chèn lỗi giả lập (thay/xóa/chèn đều nhau) vào transcript thật."""
    out = []
    for w in ref:
        if rng.random() < rate:
            op = rng.choice("SDI")
            if op == "S":
                out.append(rng.choice(vocab))
            elif op == "I":
                out += [w, rng.choice(vocab)]
            # D: bỏ từ
        else:
            out.append(w)
    return out


def write_distance_table(res: pd.DataFrame, n_ref: int) -> None:
    """Bảng 9: thời gian nhỏ nhất (ms, 1 chữ số thập phân) theo nguồn lỗi.

    Cột "Tỉ lệ lỗi giả lập" là xác suất gây lỗi danh nghĩa; cột d/n là tỉ lệ lỗi thực sự."""
    keys = ["dp_two_rows", "banded_doubling", "myers_bitparallel"]
    lines = [r"\begin{tabular}{lrrr" + "r" * len(keys) + "}", r"\toprule",
             r"& & & & \multicolumn{3}{c}{Thời gian (ms)} \\", r"\cmidrule(l){5-7}",
             r"Nguồn lỗi & Tỉ lệ lỗi giả lập & $d$ & $d/n$ & A4 hai hàng & A5 dải hẹp & A6 bit-parallel \\",
             r"\midrule"]
    for (src, p), g in res.groupby(["source", "rate"], sort=False):
        name = "giả lập" if src == "synthetic" else MODEL[src][0]
        nominal = f"{100 * p:.0f}\\%" if src == "synthetic" else "--"
        d = int(g.d.iloc[0])
        cells = [f"{1000 * g[g.algo == k]['t'].iloc[0]:.1f}" for k in keys]
        lines.append(f"{name} & {nominal} & {d} & {100 * d / n_ref:.1f}\\% & " + " & ".join(cells) + r" \\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    (TAB / "distance.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")


def exp_distance(df: pd.DataFrame, quick: bool) -> dict:
    n = 800 if quick else 2000
    rng = random.Random(SEED)
    ref, _ = long_pair(df, n)
    vocab = sorted({w for s in df.ref for w in s.split()})
    rates = [0.0, 0.01, 0.02, 0.05, 0.1, 0.2, 0.4]
    keys = ["dp_two_rows", "banded_doubling", "myers_bitparallel"]
    rows = []
    funcs = {k: FUNCS[k] for k in keys}

    def measure(source, rate, d, a, b):
        ts = time_interleaved(funcs, a, b, repeat=7)
        for key in keys:
            rows.append({"source": source, "rate": rate, "d": d, "algo": key,
                         "t": float(ts[key].min()), "q1": float(np.percentile(ts[key], 25)),
                         "q3": float(np.percentile(ts[key], 75)),
                         # trung vị theo vòng của tỉ số thời gian so với QHĐ hai hàng
                         "speedup": float(np.median(ts["dp_two_rows"] / ts[key]))})

    for p in rates:
        hyp = inject_errors(ref, p, vocab, rng)
        measure("synthetic", p, RF.distance(ref, hyp), ref, hyp)
    real = {}
    for m in MODEL:
        r2, h2 = long_pair(df, n, f"hyp_{m}")
        d = RF.distance(r2, h2)
        real[m] = {"n": len(r2), "d": d}
        measure(m, d / len(r2), d, r2, h2)
    res = pd.DataFrame(rows)
    res.to_csv(RES / "distance.csv", index=False)

    fig, ax = plt.subplots(figsize=(4.7, 3.2))
    for key in keys:
        # d = 0 không biểu diễn được trên trục log: chỉ giữ trong bảng
        sy = res[(res.algo == key) & (res.source == "synthetic") & (res.d > 0)].sort_values("d")
        label, color, marker = ALGO[key]
        ax.plot(sy.d, sy["t"], color=color, marker=marker, label=label)
        for m in MODEL:
            r = res[(res.algo == key) & (res.source == m)]
            ax.scatter(r.d, r["t"], s=80, facecolor="white", edgecolor=color,
                       linewidth=2, marker=marker, zorder=4)
    for m, dy in (("tiny", 0), ("base", -12)):
        r = res[(res.algo == "banded_doubling") & (res.source == m)].iloc[0]
        ax.annotate(f"ASR thật: {m}", (r.d, r["t"]), textcoords="offset points",
                    xytext=(-10, dy), ha="right", fontsize=6.5, color=TEXT2)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel(f"Khoảng cách d = số lỗi (thang log); tham chiếu dài {len(ref)} từ")
    ax.set_ylabel("Thời gian (giây, thang log)")
    ax.set_title("Đường nối: lỗi giả lập trên transcript thật · Điểm rỗng: giả thuyết ASR thật",
                 fontsize=7, color=TEXT2, loc="left")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=3, fontsize=7)
    save(fig, "distance")

    write_distance_table(res, len(ref))

    s = res[res.source == "synthetic"]
    def sp(key, p):  # tăng tốc so với QHĐ hai hàng, lỗi giả lập tỉ lệ p  # noqa: E306
        return float(s[(s.algo == key) & (s.rate == p)]["speedup"].iloc[0])
    def sp_real(key, m):
        return float(res[(res.source == m) & (res.algo == key)]["speedup"].iloc[0])
    for m in MODEL:
        real[m]["speed_band"] = sp_real("banded_doubling", m)
        real[m]["speed_myers"] = sp_real("myers_bitparallel", m)
    return {"dist_n": len(ref), "dist_real": real,
            "band_ratio_20": 1 / sp("banded_doubling", 0.2),
            "band_ratio_40": 1 / sp("banded_doubling", 0.4),
            "speedup_banded_low": sp("banded_doubling", 0.01),
            "speedup_banded_high": sp("banded_doubling", 0.4),
            "speedup_myers": sp("myers_bitparallel", 0.1)}


# --------------------------------------------------------------------------
# E5. Phân tích lỗi S/D/I, phân bố WER từng câu, ví dụ alignment
# --------------------------------------------------------------------------
def exp_errors(df: pd.DataFrame, quick: bool) -> dict:
    out: dict = {}
    sdi_rows, subs = [], {}
    per_utt = {}
    for m in MODEL:
        total, sub = Counter(), Counter()
        wers = []
        for r, h in zip(df.ref, df[f"hyp_{m}"]):
            al = align(r.split(), h.split())
            total.update(al.counts)
            sub.update((x, y) for op, x, y in al.ops if op == "S")
            wers.append(al.distance / max(1, len(r.split())))
        per_utt[m] = np.array(wers)
        sdi_rows.append({"model": m, **{k: total[k] for k in "CSDI"}})
        subs[m] = sub.most_common(8)
        out[f"sdi_{m}"] = {k: int(total[k]) for k in "CSDI"}
        out[f"zero_wer_{m}"] = float((per_utt[m] == 0).mean())
    pd.DataFrame(sdi_rows).to_csv(RES / "sdi.csv", index=False)

    lines = [r"\begin{tabular}{lrrrrr}", r"\toprule",
             r"Mô hình & Đúng (C) & Thay (S) & Xóa (D) & Chèn (I) & Câu đúng hoàn toàn \\",
             r"\midrule"]
    for r in sdi_rows:
        lines.append(f"{MODEL[r['model']][0]} & {r['C']:,} & {r['S']:,} & {r['D']:,} & {r['I']:,} & "
                     f"{100 * out['zero_wer_' + r['model']]:.1f}\\% \\\\".replace(",", "\\,"))
    lines += [r"\bottomrule", r"\end{tabular}"]
    (TAB / "sdi.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")

    lines = [r"\begin{tabular}{lr@{\hspace{2.5em}}lr}", r"\toprule",
             r"\multicolumn{2}{c}{Whisper-tiny.en} & \multicolumn{2}{c}{Whisper-base.en} \\",
             r"\cmidrule(lr){1-2}\cmidrule(lr){3-4}",
             r"Tham chiếu $\rightarrow$ giả thuyết & Số lần & Tham chiếu $\rightarrow$ giả thuyết & Số lần \\",
             r"\midrule"]
    def cell(pair):
        (x, y), c = pair
        return f"\\texttt{{{tex_escape(x)}}} $\\rightarrow$ \\texttt{{{tex_escape(y)}}} & {c}"
    for a, b in zip(subs["tiny"], subs["base"]):
        lines.append(f"{cell(a)} & {cell(b)} \\\\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    (TAB / "top_subs.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")

    # Phân bố WER từng câu (ECDF – hai mô hình trên cùng một trục)
    fig, ax = plt.subplots(figsize=(3.6, 2.4))
    for m, (label, color) in MODEL.items():
        x = np.sort(per_utt[m])
        y = np.arange(1, len(x) + 1) / len(x)
        ax.step(x, y, where="post", color=color, label=label)
    ax.set_xlim(0, 0.5)
    ax.set_xlabel("WER của từng câu")
    ax.set_ylabel("Tỉ lệ câu tích lũy")
    ax.legend(loc="lower right", fontsize=7)
    save(fig, "utt_wer_ecdf")

    # Ví dụ alignment: câu ngắn có đủ cả S, D, I
    example = None
    for m in ("tiny", "base"):
        for r, h, uid in zip(df.ref, df[f"hyp_{m}"], df.id):
            if len(r.split()) > 16:
                continue
            al = align(r.split(), h.split())
            cnt = al.counts
            if cnt["S"] and cnt["D"] and cnt["I"]:
                example = (uid, m, al)
                break
        if example:
            break
    if example is None:  # dự phòng: câu ngắn có lỗi bất kỳ
        for r, h, uid in zip(df.ref, df.hyp_tiny, df.id):
            if len(r.split()) <= 16 and r != h:
                example = (uid, "tiny", align(r.split(), h.split()))
                break
    uid, m, al = example
    cols = []
    for op, x, y in al.ops:
        cols.append((tex_escape(x) if x else r"$\ast$", tex_escape(y) if y else r"$\ast$", op))
    lines = [r"\begin{tabular}{l" + "c" * len(cols) + "}",
             "Tham chiếu & " + " & ".join(c[0] for c in cols) + r" \\",
             "Giả thuyết & " + " & ".join(c[1] for c in cols) + r" \\",
             "Phép & " + " & ".join(r"\textbf{" + c[2] + "}" if c[2] != "C" else r"\textcolor{gray}{C}"
                                    for c in cols) + r" \\",
             r"\end{tabular}"]
    (TAB / "alignment_example.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")
    out["align_example"] = {"id": uid, "model": m, "distance": al.distance,
                            "n": sum(1 for op, _, _ in al.ops if op != "I")}
    return out


# --------------------------------------------------------------------------
# B2. Quay lui: số nút có và không cắt nhánh (Subset Sum)
# --------------------------------------------------------------------------
def exp_backtracking(quick: bool) -> dict:
    rng = random.Random(SEED)
    ns = range(4, 17, 2) if quick else range(4, 23, 2)
    rows = []
    for n in ns:
        for trial in range(5):
            w, T = random_instance(n, rng)
            t0 = time.perf_counter()
            q = backtrack_pruned(w, T)
            tq = time.perf_counter() - t0
            row = {"n": n, "trial": trial, "pruned_nodes": q.nodes, "pruned_s": tq,
                   "n_solutions": len(q.solutions), "full_nodes": 2 ** (n + 1) - 1}
            if n <= 16:  # vét cạn chỉ chạy được với n nhỏ
                t0 = time.perf_counter()
                p = backtrack_plain(w, T)
                row["plain_s"] = time.perf_counter() - t0
                assert p.nodes == row["full_nodes"]
                assert sorted(p.solutions) == sorted(q.solutions)
            rows.append(row)
    res = pd.DataFrame(rows)
    res.to_csv(RES / "backtracking.csv", index=False)
    agg = res.groupby("n").agg(full=("full_nodes", "first"), pruned=("pruned_nodes", "median"),
                               sols=("n_solutions", "median")).reset_index()

    fig, ax = plt.subplots(figsize=(3.6, 2.4))
    ax.plot(agg.n, agg.full, color="#257de0", marker="o", label="Không cắt nhánh: $2^{n+1}-1$ nút")
    ax.plot(agg.n, agg.pruned, color="#f47230", marker="s", label="Có cắt nhánh (trung vị 5 bộ)")
    ax.set_yscale("log")
    ax.set_xticks(list(agg.n))
    ax.set_xlabel("Số phần tử n")
    ax.set_ylabel("Số nút được thăm (log)")
    ax.legend(loc="upper left", fontsize=7)
    save(fig, "backtracking_nodes")

    lines = [r"\begin{tabular}{rrrrr}", r"\toprule",
             r"$n$ & Nút (vét cạn) & Nút (cắt nhánh, trung vị) & Tỉ lệ còn lại & Số nghiệm (trung vị) \\",
             r"\midrule"]
    for _, r in agg.iterrows():
        lines.append(f"{int(r.n)} & {int(r.full):,} & {int(r.pruned):,} & "
                     f"{100 * r.pruned / r.full:.2f}\\% & {int(r.sols):,} \\\\".replace(",", "\\,"))
    lines += [r"\bottomrule", r"\end{tabular}"]
    (TAB / "backtracking.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")
    last = agg.iloc[-1]
    return {"bt_max_n": int(last.n), "bt_full": int(last.full), "bt_pruned": int(last.pruned)}


# --------------------------------------------------------------------------
def machine_info() -> dict:
    cpu = platform.processor()
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                cpu = line.split(":", 1)[1].strip()
                break
    except OSError:
        pass
    try:  # máy không cài git thì bỏ qua, không làm hỏng cả lần chạy
        git = subprocess.run(["git", "--version"], capture_output=True, text=True).stdout.strip()
    except OSError:
        git = ""
    return {"python": platform.python_version(), "os": f"{platform.system()} {platform.release()}",
            "cpu": cpu, "numpy": np.__version__, "pandas": pd.__version__, "git": git}


def write_numbers(s: dict) -> None:
    """Xuất các con số dùng trong lời văn của báo cáo dưới dạng macro LaTeX."""
    def fmt_int(x):
        return f"{int(round(x)):,}".replace(",", "\\,")
    m = {
        "NUtt": fmt_int(s["n_utt"]), "NSpk": s["n_spk"], "NChapter": s["n_chapter"],
        "RefWords": fmt_int(s["ref_words"]), "RefChars": fmt_int(s["ref_chars"]),
        "MaxWords": s["max_words"], "MeanWords": f"{s['mean_words']:.1f}",
        "MeanChars": f"{s['ref_chars'] / s['n_utt']:.0f}",
        "WerTiny": f"{100 * s['wer_tiny']:.2f}", "WerBase": f"{100 * s['wer_base']:.2f}",
        "CerTiny": f"{100 * s['cer_tiny']:.2f}", "CerBase": f"{100 * s['cer_base']:.2f}",
        "SlopeMemo": f"{s['slopes']['memo_topdown']:.2f}",
        "SlopeFull": f"{s['slopes']['dp_bottomup']:.2f}",
        "SlopeTwo": f"{s['slopes']['dp_two_rows']:.2f}",
        "SlopeBand": f"{s['slopes']['banded_doubling']:.2f}",
        "SlopeMyers": f"{s['slopes']['myers_bitparallel']:.2f}",
        "ScaleMaxN": fmt_int(s["max_n"]), "ScaleMaxD": fmt_int(s["d_at_max"]),
        "NaiveMaxN": s["naive_max_n"], "NaiveMaxCalls": fmt_int(s["naive_max_calls"]),
        "NaiveMaxSec": f"{s['naive_max_seconds']:.1f}", "NaiveGrowth": f"{s['naive_growth']:.1f}",
        "NaivePerCall": f"{s['naive_per_call_us']:.2f}",
        "NaiveCallsTwenty": "%.1f\\times10^{%d}" % (s["naive_calls20"] / 10 ** int(np.log10(s["naive_calls20"])),
                                                   int(np.log10(s["naive_calls20"]))),
        "NaiveYearsTwenty": f"{s['naive_years20']:.1f}",
        "SpeedBandTiny": f"{s['dist_real']['tiny']['speed_band']:.1f}",
        "SpeedBandBase": f"{s['dist_real']['base']['speed_band']:.1f}",
        "SpeedMyersTiny": f"{s['dist_real']['tiny']['speed_myers']:.0f}",
        "SpeedMyersBase": f"{s['dist_real']['base']['speed_myers']:.0f}",
        "DistTiny": s["dist_real"]["tiny"]["d"], "DistBase": s["dist_real"]["base"]["d"],
        "BandRatioTwenty": f"{s['band_ratio_20']:.2f}",
        "BandRatioForty": f"{s['band_ratio_40']:.2f}",
        "MemBand": f"{s['mem_peak_kib']['banded_doubling']:.0f}",
        "MemMyers": f"{s['mem_peak_kib']['myers_bitparallel']:.0f}",
        "MemMaxN": fmt_int(s["mem_max_n"]),
        "MemFull": fmt_int(s["mem_peak_kib"]["dp_bottomup"]),
        "MemMemo": fmt_int(s["mem_peak_kib"]["memo_topdown"]),
        "MemTwo": fmt_int(s["mem_peak_kib"]["dp_two_rows"]),
        "DistN": fmt_int(s["dist_n"]),
        "SpeedBandLow": f"{s['speedup_banded_low']:.1f}",
        "SpeedBandHigh": f"{s['speedup_banded_high']:.1f}",
        "SpeedMyers": f"{s['speedup_myers']:.0f}",
        "BtMaxN": s["bt_max_n"], "BtFull": fmt_int(s["bt_full"]), "BtPruned": fmt_int(s["bt_pruned"]),
        "ZeroTiny": f"{100 * s['zero_wer_tiny']:.1f}", "ZeroBase": f"{100 * s['zero_wer_base']:.1f}",
        "AlignId": tex_escape(s["align_example"]["id"]),
        "AlignModel": MODEL[s["align_example"]["model"]][0],
        "CPU": tex_escape(s["machine"]["cpu"]), "PyVer": s["machine"]["python"],
        "OS": tex_escape(s["machine"]["os"]),
    }
    for model in MODEL:
        for k in "CSDI":
            m[f"{k}{model.capitalize()}"] = fmt_int(s[f"sdi_{model}"][k])
    for key in FUNCS:
        name = "".join(p.capitalize() for p in key.split("_"))
        m[f"Time{name}Word"] = f"{s['corpus_time'][key]['word']:.2f}"
        m[f"Time{name}Char"] = f"{s['corpus_time'][key]['char']:.2f}"
    lines = [f"\\newcommand{{\\num{k}}}{{{v}}}" for k, v in m.items()]
    (TAB / "numbers.tex").write_text("% Sinh tự động bởi experiments/run_all.py\n" + "\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--only", nargs="+", metavar="BƯỚC",
                    choices=["E0", "E1", "E2", "E3", "E4", "E5", "B2"],
                    help="chỉ chạy lại các bước này; các bước khác lấy từ results/summary.json")
    args = ap.parse_args()
    for d in (FIG, TAB, RES):
        d.mkdir(parents=True, exist_ok=True)
    style()
    random.seed(SEED)
    df = load()
    summary: dict = {}
    if args.only:
        summary = json.loads((RES / "summary.json").read_text(encoding="utf-8"))
    summary.update({"machine": machine_info(), "quick": args.quick})
    steps = [("E0 corpus", lambda: exp_corpus(df, args.quick)),
             ("E1 scaling", lambda: exp_scaling(df, args.quick)),
             ("E2 naive", lambda: exp_naive(df, args.quick)),
             ("E3 memory", lambda: exp_memory(df, args.quick)),
             ("E4 distance", lambda: exp_distance(df, args.quick)),
             ("E5 errors", lambda: exp_errors(df, args.quick)),
             ("B2 backtracking", lambda: exp_backtracking(args.quick))]
    for name, fn in steps:
        if args.only and name.split()[0] not in args.only:
            continue
        t0 = time.perf_counter()
        summary.update(fn())
        print(f"{name}: {time.perf_counter() - t0:.1f}s", flush=True)
    (RES / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    write_numbers(summary)
    print("Xong. Kết quả trong", RES, FIG, TAB)


if __name__ == "__main__":
    main()
