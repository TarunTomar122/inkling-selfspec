#!/usr/bin/env python
"""Inject the one-pager's data into ``site/index.html`` (between the DATA-BEGIN / DATA-END markers).

The data are per-answer wall times (stock, router) with no ids and no text, plus the headline figures from the
committed analyses and ``tools/derived.json``. Run after ``derive.py``:

    python3 research/elastic_loop/release_v3/tools/build_site.py
"""

from __future__ import annotations

import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
REL = HERE.parent
R2 = REL.parent / "router_v2"
ROUTER = "specp1:12:3:look2x15"


def points(paths):
    pts = []
    for p in paths:
        for line in Path(p).read_text().splitlines():
            if line.strip():
                r = json.loads(line)
                pts.append([round(r["serial"]["total_sec"], 1), round(r["spec"][ROUTER]["total_sec"], 1)])
    return sorted(pts)


def mode(an, der, pts):
    c = an["arms"][ROUTER]
    lo, hi = c["time_ratio_ci95"]
    return {"n": an["n"], "speedup": 1 / c["time_ratio"], "saved": 100 * c["time_saved"],
            "ci": [100 * (1 - hi), 100 * (1 - lo)], "stock_s": der["all"]["stock_mean_s"],
            "router_s": der["all"]["router_mean_s"], "acc": [100 * c["other_accuracy"], 100 * c["accuracy"]],
            "dacc": c["acc_diff_pp"], "dacc_ci": c["acc_diff_ci95_pp"],
            "slower": der["token_sources"]["slower_items"], "points": pts}


def main():
    der = json.loads((HERE / "derived.json").read_text())
    data = {"q": mode(json.loads((R2 / "calB_ext/pooled75/analysis.json").read_text()), der["pooled75"],
                      points([R2 / "calB_v3/pairs.jsonl", R2 / "calB_ext/pairs.jsonl"])),
            "chat": mode(json.loads((R2 / "chat_check/analysis.json").read_text()), der["chat30"],
                         points([R2 / "chat_check/pairs.jsonl"]))}
    html = REL / "site/index.html"
    s = html.read_text()
    new = "/*DATA-BEGIN*/\nconst DATA = " + json.dumps(data, separators=(",", ":")) + ";\n/*DATA-END*/"
    s2, n = re.subn(r"/\*DATA-BEGIN\*/.*?/\*DATA-END\*/", lambda _: new, s, flags=re.S)
    if n != 1:
        raise SystemExit("DATA markers not found exactly once")
    html.write_text(s2)
    print(f"[ok] site data injected: {len(data['q']['points'])} + {len(data['chat']['points'])} points")


if __name__ == "__main__":
    main()
