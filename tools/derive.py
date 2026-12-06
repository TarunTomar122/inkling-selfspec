#!/usr/bin/env python
"""Derived numbers and figures for the router v3 release package (text-free: reads only the paired journals).

1. Re-runs ``router_v2/analyze_v3.py`` on the pooled 75 fresh cal-B pairs (``calB_v3`` + ``calB_ext``) and on the 30
   chat pairs, for the router arm ``specp1:12:3:look2x15`` vs stock, and asserts the result equals the committed ``analysis.json`` files (time ratio and
   its CI, accuracy difference and its CI). Nothing below is reported unless that check passes.
2. Per-family time saved with a 95% CI (items resampled within the family, 10,000 resamples, seed 20261205, the
   ``analyze_v3`` bootstrap applied to one family at a time) for the router on the pooled 75, and per chat kind.
3. Round counters: tokens per round, lookup-round share, token-identical items.
4. The figure (matplotlib, PDF + PNG: the stock-vs-router quadrant) into ``paper/figs`` and the derived values into
   ``tools/derived.json``.

    uv run --no-project --with numpy --with matplotlib python research/elastic_loop/release_v3/tools/derive.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REL = HERE.parent
R2 = REL.parent / "router_v2"
sys.path.insert(0, str(R2))
import analyze_v3 as A  # noqa: E402

ROUTER = "specp1:12:3:look2x15"  # the router (internally "v3"): 1-loop p1 draft + prompt lookup
CAP = ROUTER + "@4608"  # the equal-time arm (same decoder, 4,608-token cap)
ARMS = (ROUTER,)


def load(paths, keep=ARMS):
    rows = A.read_pairs(paths)
    for r in rows:
        r["spec"] = {a: r["spec"][a] for a in keep}
        r["identity"] = {a: r["identity"].get(a) for a in keep}
    return rows


def check_same(mine, ref, label):
    for a in ARMS:
        m, f = mine["arms"][a], ref["arms"][a]
        for k in ("time_ratio", "acc_diff_pp"):
            assert abs(m[k] - f[k]) < 1e-9, (label, a, k, m[k], f[k])
        for k in ("time_ratio_ci95", "acc_diff_ci95_pp"):
            assert np.allclose(m[k], f[k], atol=1e-9), (label, a, k, m[k], f[k])
    print(f"[ok] {label}: recomputed analysis equals the committed analysis.json")


def family_ci(rows, arm, fam_key="family"):
    out = {}
    for f in sorted({r[fam_key] for r in rows}):
        sub = [r for r in rows if r[fam_key] == f]
        ta = np.array([r["spec"][arm]["total_sec"] for r in sub])
        tb = np.array([r["serial"]["total_sec"] for r in sub])
        idx = A.boot_idx([f] * len(sub))
        rb = ta[idx].sum(1) / tb[idx].sum(1)
        ratio = ta.sum() / tb.sum()
        out[f] = {"n": len(sub), "stock_mean_s": float(tb.mean()), "router_mean_s": float(ta.mean()),
                  "speedup_x": float(1 / ratio), "time_saved": float(1 - ratio),
                  "time_saved_ci95": [float(1 - np.quantile(rb, .975)), float(1 - np.quantile(rb, .025))]}
    return out


def overall(rows, an):
    """Mean seconds per answer, stock and router, with the analysis' family-stratified time-saved CI."""
    c = an["arms"][ROUTER]
    lo, hi = c["time_ratio_ci95"]
    return {"n": len(rows), "stock_mean_s": float(np.mean([r["serial"]["total_sec"] for r in rows])),
            "router_mean_s": float(np.mean([r["spec"][ROUTER]["total_sec"] for r in rows])),
            "speedup_x": 1 / c["time_ratio"], "time_saved": c["time_saved"], "time_saved_ci95": [1 - hi, 1 - lo]}


def token_sources(rows, arm):
    """Where the router's committed tokens came from: accepted lookup (copy) tokens, accepted 1-loop draft tokens, and
    the one 3-loop token every round adds (correction or bonus). Shares are of their sum (before an accepted block is
    cut at the stop token or cap, which trims a few tokens)."""
    copied = sum(r["spec"][arm]["spec"]["lookup"]["accepted"] for r in rows)
    accepted = sum(sum(r["spec"][arm]["spec"]["accepted"]) for r in rows)
    own = sum(r["spec"][arm]["spec"]["rounds"] for r in rows)
    tot = accepted + own
    return {"copied": copied, "drafted": accepted - copied, "own": own, "total_before_cut": tot,
            "copied_share": copied / tot, "drafted_share": (accepted - copied) / tot, "own_share": own / tot,
            "slower_items": sum(r["spec"][arm]["total_sec"] > r["serial"]["total_sec"] for r in rows),
            "max_item_ratio": max(r["spec"][arm]["total_sec"] / r["serial"]["total_sec"] for r in rows)}


def counters(rows, arm):
    rounds = sum(r["spec"][arm]["spec"]["rounds"] for r in rows)
    toks = sum(int(r["spec"][arm]["total_tokens"]) for r in rows)
    look = sum(((r["spec"][arm]["spec"].get("lookup") or {}).get("rounds") or 0) for r in rows)
    ident = sum(bool((r["identity"].get(arm) or {}).get("identical")) for r in rows)
    return {"rounds": rounds, "tokens": toks, "tokens_per_round": toks / rounds, "lookup_rounds": look,
            "lookup_round_share": look / rounds, "identical_items": ident, "items": len(rows)}


def main():
    cal = load([R2 / "calB_v3/pairs.jsonl", R2 / "calB_ext/pairs.jsonl"])
    pooled = A.analyze(cal)
    check_same(pooled, json.loads((R2 / "calB_ext/pooled75/analysis.json").read_text()), "pooled75")
    chat = load([R2 / "chat_check/pairs.jsonl"])
    chat_an = A.analyze(chat)
    check_same(chat_an, json.loads((R2 / "chat_check/analysis.json").read_text()), "chat30")

    d = {"source": "router_v2/calB_v3/pairs.jsonl + router_v2/calB_ext/pairs.jsonl (pooled 75); "
                   "router_v2/chat_check/pairs.jsonl (chat 30); method: tools/derive.py; arm: the router (v3)",
         "arm": ROUTER,
         "pooled75": {"by_family": family_ci(cal, ROUTER), "all": overall(cal, pooled), "counters": counters(cal, ROUTER),
                      "token_sources": token_sources(cal, ROUTER)},
         "calB42": {"counters": counters(load([R2 / "calB_v3/pairs.jsonl"]), ROUTER)},
         "chat30": {"by_kind": family_ci(chat, ROUTER), "all": overall(chat, chat_an),
                    "counters": counters(chat, ROUTER), "token_sources": token_sources(chat, ROUTER)},
         "speedup_x": {"pooled75": 1 / pooled["arms"][ROUTER]["time_ratio"],
                       "chat30": 1 / chat_an["arms"][ROUTER]["time_ratio"]}}
    (HERE / "derived.json").write_text(json.dumps(d, indent=1) + "\n")
    print(json.dumps(d["speedup_x"], indent=1))
    figures(d, pooled, chat_an, cal)


# ------------------------------------------------------------------------------------------------------- figures
BLUE, INK, MUTED = "#2a78d6", "#0b0b0b", "#52514e"
FAM_LABEL = {"bfcl": "BFCL (tool calls)", "crux": "CRUXEval (code)", "gsm8k": "GSM8K (maths)",
             "ifeval": "IFEval (instructions)", "math": "MATH", "mmlu_pro": "MMLU-Pro (knowledge)",
             "proc": "Procedural"}


def style(plt):
    plt.rcParams.update({"font.size": 9, "axes.edgecolor": "#c9c8c2", "axes.labelcolor": INK, "xtick.color": MUTED,
                         "ytick.color": MUTED, "axes.spines.top": False, "axes.spines.right": False,
                         "axes.grid": True, "grid.color": "#ecebe7", "grid.linewidth": 0.6, "axes.axisbelow": True,
                         "legend.frameon": False, "pdf.fonttype": 42})


def save(fig, name):
    for ext in ("pdf", "png"):
        fig.savefig(REL / "paper/figs" / f"{name}.{ext}", bbox_inches="tight", dpi=200)


def err(ts, lo, hi):
    return [[ts - lo], [hi - ts]]


def figures(d, pooled, chat_an, cal):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    style(plt)
    c75 = pooled["arms"][ROUTER]

    # Fig 1: every fresh question is one dot: stock seconds (x) vs router seconds (y), log-log, same GPU, same item.
    # Guide lines: same speed (1x) and twice as fast (2x).
    fig, ax = plt.subplots(figsize=(4.6, 4.3))
    xs = np.array([r["serial"]["total_sec"] for r in cal])
    ys = np.array([r["spec"][ROUTER]["total_sec"] for r in cal])
    lo, hi = 6, 1200
    g = np.array([lo, hi])
    ax.fill_between(g, g / 1e3, g, color="#e6f0fc", lw=0, zorder=0)
    ax.plot(g, g, color="#9a9993", lw=1.0, zorder=1)
    ax.plot(g, g / 2, color=BLUE, lw=1.0, ls=(0, (4, 3)), zorder=1)
    ax.text(700, 760, "same speed", rotation=45, rotation_mode="anchor", ha="right", va="bottom", fontsize=8.5, color=MUTED,
            transform_rotates_text=True)
    ax.text(780, 330, "2\u00d7 faster", rotation=45, rotation_mode="anchor", ha="right", va="top", fontsize=8.5,
            color="#1c5cab", transform_rotates_text=True)
    ax.scatter(xs, ys, s=30, color=BLUE, edgecolor="white", linewidth=0.8, zorder=3)
    slower = int((ys > xs).sum())
    ax.text(8, 700, f"{len(xs) - slower} of {len(xs)} questions\nfaster with the router", fontsize=10, color=INK,
            fontweight="bold", va="top")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(lo, hi)
    ax.set_ylim(lo, hi)
    ticks = [10, 30, 100, 300, 1000]
    ax.set_xticks(ticks, [f"{t} s" for t in ticks])
    ax.set_yticks(ticks, [f"{t} s" for t in ticks])
    ax.minorticks_off()
    ax.set_xlabel("Stock Inkling-2-Mini, seconds per answer")
    ax.set_ylabel("With the router, seconds per answer")
    ax.grid(color="#efeeea", lw=0.6)
    ax.set_aspect("equal")
    save(fig, "fig_scatter")
    plt.close(fig)

    print("[ok] figures written to", REL / "paper/figs")


if __name__ == "__main__":
    main()
