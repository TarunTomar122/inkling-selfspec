#!/usr/bin/env python
"""Build and check ``release_v3/numbers.json``: every number the release package uses, with its source file and key.

Each entry is one of:
* ``json``: a value read from a JSON file by key path, a transform, the rounded figure shown in the package; the script
  recomputes the shown figure from the file and refuses to write if it differs;
* ``quote``: a figure that exists only in a Markdown source (run log, pre-registration, reports); the script checks the
  quoted text occurs verbatim in that file.

Paths are relative to ``research/elastic_loop/``. Run from anywhere:

    python3 research/elastic_loop/release_v3/tools/build_numbers.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

EL = Path(__file__).resolve().parents[2]
OUT = EL / "release_v3/numbers.json"

P75 = "router_v2/calB_ext/pooled75/analysis.json"
B42 = "router_v2/calB_v3/analysis.json"
EXT = "router_v2/calB_ext/analysis.json"
CHAT = "router_v2/chat_check/analysis.json"
DER = "release_v3/tools/derived.json"
PV3_ = "router_v2/PREREG_v3_calB.md"
PT_ = "router_v2/PREREG_router_test300.md"
LOG = "stage4_run_log.md"
T300 = "router_v2/test300_v3/endpoints/endpoints.json"  # endpoints_test300.py: all 300 items, the 290 without the Mini-run ids and the 242 without any earlier-output ids
A300 = "router_v2/test300_v3/analysis_300/analysis.json"
M300 = "router_v2/test300_v3/merged/summary.json"
T300_MD = "router_v2/test300_v3/README.md"
ROUTER, CAP = "specp1:12:3:look2x15", "specp1:12:3:look2x15@4608"  # the router (internally v3) and its @4608 arm

pct = lambda v: round(100 * v, 1)  # noqa: E731
saved_lo = lambda ci: round(100 * (1 - ci[1]), 1)  # noqa: E731  # time-ratio CI -> time-saved CI
saved_hi = lambda ci: round(100 * (1 - ci[0]), 1)  # noqa: E731
r0 = lambda v: round(v)  # noqa: E731
r0p = lambda v: round(100 * v)  # noqa: E731
r1 = lambda v: round(v, 1)  # noqa: E731
r2 = lambda v: round(v, 2)  # noqa: E731
r3 = lambda v: round(v, 3)  # noqa: E731
ident = lambda v: v  # noqa: E731


def J(name, file, path, fn, shown, note=""):
    return {"id": name, "kind": "json", "file": file, "key": path, "fn": fn, "shown": shown, "note": note}


def Q(name, file, quote, shown, note=""):
    return {"id": name, "kind": "quote", "file": file, "quote": quote, "shown": shown, "note": note}


def arm_block(prefix, file, arm, label):
    a = f"arms.{arm}"
    return [
        J(f"{prefix}.time_saved_pct", file, f"{a}.time_saved", pct, None, f"{label}: 1 - sum(arm s)/sum(stock s)"),
        J(f"{prefix}.time_saved_ci95_lo_pct", file, f"{a}.time_ratio_ci95", saved_lo, None, "1 - upper CI of the time ratio"),
        J(f"{prefix}.time_saved_ci95_hi_pct", file, f"{a}.time_ratio_ci95", saved_hi, None, "1 - lower CI of the time ratio"),
        J(f"{prefix}.time_ratio", file, f"{a}.time_ratio", r3, None),
        J(f"{prefix}.accuracy_pct", file, f"{a}.accuracy", pct, None),
        J(f"{prefix}.acc_diff_pp", file, f"{a}.acc_diff_pp", r1, None, "arm - stock, paired"),
        J(f"{prefix}.acc_diff_ci95_lo_pp", file, f"{a}.acc_diff_ci95_pp.0", r1, None),
        J(f"{prefix}.acc_diff_ci95_hi_pp", file, f"{a}.acc_diff_ci95_pp.1", r1, None),
        J(f"{prefix}.only_arm_correct", file, f"{a}.only_this_correct", ident, None, "rescues"),
        J(f"{prefix}.only_stock_correct", file, f"{a}.only_other_correct", ident, None, "regressions"),
        J(f"{prefix}.sec_per_token_ratio", file, f"{a}.sec_per_token_ratio", r3, None),
        J(f"{prefix}.truncated", file, f"{a}.truncated", ident, None),
    ]


def entries():
    E = []
    for pre, f, lab in (("pooled75", P75, "75 fresh cal-B"), ("calB42", B42, "42 fresh cal-B, HF H200"),
                        ("calBext33", EXT, "33 fresh cal-B, Modal H200"), ("chat30", CHAT, "30 oasst2 chat, Nebius H200")):
        E += [J(f"{pre}.n", f, "n", ident, None), J(f"{pre}.stock_accuracy_pct", f, "serial_accuracy", pct, None),
              J(f"{pre}.stock_truncated", f, "serial_truncated", ident, None)]
        E += arm_block(f"{pre}.router", f, ROUTER, lab)
    E += arm_block("calB42.router_at4608", B42, CAP, "equal-time arm, cap 4,608")
    E += [J("calB42.router_at4608.equal_time_claim_holds", B42, f"arms.{CAP}.equal_time_claim.holds", ident, None),
          J("calB42.router_at4608.wall_upper_le_1", B42, f"arms.{CAP}.equal_time_claim.wall_upper_le_1", ident, None),
          J("calB42.router_at4608.acc_lower_gt_0", B42, f"arms.{CAP}.equal_time_claim.acc_lower_gt_0", ident, None)]
    for pre, f in (("pooled75", P75), ("chat30", CHAT), ("calB42", B42)):
        for v in ("near_tie", "ambiguous_tie", "identical", "state_mismatch"):
            E.append(J(f"{pre}.router.verdicts.{v}", f, f"arms.{ROUTER}.verdicts.{v}", ident, None, "missing key = 0"))
    E += [J("bootstrap.resamples", P75, "bootstrap.resamples", ident, None),
          J("bootstrap.seed", P75, "bootstrap.seed", ident, None)]
    for pre in ("pooled75", "chat30"):
        t = f"{pre}.token_sources"
        E += [J(f"{pre}.router.copied_share_pct", DER, f"{t}.copied_share", r0p, None, "accepted copy tokens / committed"),
              J(f"{pre}.router.drafted_share_pct", DER, f"{t}.drafted_share", r0p, None, "accepted 1-loop draft tokens"),
              J(f"{pre}.router.own_share_pct", DER, f"{t}.own_share", r0p, None, "the 3-loop token each round adds"),
              J(f"{pre}.router.slower_items", DER, f"{t}.slower_items", ident, None, "items where router s > stock s"),
              J(f"{pre}.router.max_item_ratio", DER, f"{t}.max_item_ratio", r2, None)]
        E += [J(f"{pre}.stock_mean_s", DER, f"{pre}.all.stock_mean_s", r0, None, "mean wall s per answer"),
              J(f"{pre}.router_mean_s", DER, f"{pre}.all.router_mean_s", r0, None)]
    for pre in ("pooled75", "chat30", "calB42"):
        c = f"{pre}.counters"
        E += [J(f"{pre}.router.tokens_per_round", DER, f"{c}.tokens_per_round", r2, None, "sum tokens / sum rounds"),
              J(f"{pre}.router.identical_items", DER, f"{c}.identical_items", ident, None, "token-identical to stock"),
              J(f"{pre}.router.lookup_round_share_pct", DER, f"{c}.lookup_round_share", pct, None,
                "share of rounds proposed by prompt lookup (copy-ahead)")]
    E += [J("speedup.pooled75_x", DER, "speedup_x.pooled75", r2, None, "1 / time ratio"),
          J("speedup.chat30_x", DER, "speedup_x.chat30", r2, None, "1 / time ratio"),
          Q("verdict.near_tie_ulps", PV3_, "against the 4-ulp limit", "4 ulp"),
          Q("decode.max_new_tokens", PT_, "max_new_tokens 3072", "3,072"),
          Q("calB42.router.at4608_truncation", LOG, "all 4 truncated items truncate again at 4,608 tokens", "4 of 4 re-truncate")]
    # offline gates, v4, losslessness, costs, adapter: Markdown sources
    G, PLD, PV4 = "router_v2/gate_result/spec_sim.md", "router_v2/gate_result/pld_sim.md", "router_v2/PREREG_v4.md"
    PV3, PT = "router_v2/PREREG_v3_calB.md", "router_v2/PREREG_router_test300.md"
    E += [Q("gate.p1_agreement", G, "Teacher-forced agreement with stock's token: stock3 98.9%, p1 89.3%", "p1 89.3%"),
          Q("gate.stock_tokens", G, "180 cal items, 132402 stock tokens", "132,402 tokens"),
          Q("gate.router_predicted_savings", PLD, "| **PLD n ≥ 2, L 15** | **47.6% [45.0, 50.4]** |", "47.6% [45.0, 50.4]"),
          Q("gate.timings_ms", LOG, "decode stock 179 / p2 127 / p1 75 ms; a stock verify of width 1–16 costs 179–184 ms",
            "stock 179 ms/token, p1 75 ms; verify width 1-16: 179-184 ms"),
          Q("v4.agreement", PV4, "p1 89.31% → p1acc **89.38%** (bar ≥ 91.0%)", "89.31% -> 89.38% (bar 91.0%)"),
          Q("v4.sim_ratio", PV4, "0.9965 [0.994, 0.999] (latest-stop bound) and **1.0055 [1.004, 1.007]**",
            "0.9965 / 1.0055 (bar <= 0.95)"),
          Q("v4.updates", PV4, "115 updates in 597 s", "115 updates"),
          Q("chat.expectation", PV4, "**Expectation, stated in advance:**", "expected chat to gain less",
            "pre-registered before any chat record: the copy-ahead path was expected to help less on chat"),
          Q("partition.constructions", PV3, "24 random rollback-free chunkings, with widths uniform in 1..16", "3 fixed + 24 random + 12 rollback"),
          Q("partition.calB42_numeric", LOG, "both `numeric`, so v3 counts as lossless under the pre-registered rule", "2/2 numeric"),
          Q("partition.ext_numeric", LOG, "All 4 v3 flags are numeric.", "4/4 numeric"),
          Q("partition.chat_numeric", PV4, "1 state_mismatch flag per arm; the partition check gives `numeric` for both.",
            "chat: 1 flag, numeric"),
          Q("test300.prereg_hold_rule", PT, "one-sided 95% lower bound is above −1.5 pp", "-1.5 pp"),
          Q("test300.arms", PT, "The run is now stock (`mini:3`) + **router v3** (`specp1:12:3.0:look2x15`) only.", "stock + router"),
          Q("cost.hf_gate", LOG, "347 s wall, about $0.50", "$0.50"),
          Q("cost.hf_pilot", LOG, "**Cost.** About $15.6; HF balance $28.67.", "$15.6"),
          Q("cost.hf_calB", LOG, "Shard wall times 1h31m, 1h42m and 2h08m: about $27.", "$27"),
          Q("cost.modal_statecheck_gpu", LOG, "**Cost.** About 32 GPU-minutes.", "32 GPU-min"),
          Q("cost.modal_ext_gpu", LOG, "**Cost.** About 3.2 GPU-hours.", "3.2 GPU-h"),
          Q("cost.nebius_total", LOG, "Nebius total so far about $7 of $30.", "$7"),
          Q("cost.nebius_v4", LOG, "about 30 min, about $0.75", "$0.75"),
          Q("cost.nebius_chat", LOG, "**Cost.** About $6.2; the VM was deleted.", "$6.2"),
          Q("cost.test300_gpu_h", LOG, "About 22 GPU-hours.", "~22 GPU-h (planned budget)"),
          Q("adapter.rank", "configs/s4_pass1_r64_v2_anneal.yaml", "lora_r: 64", "r64"),
          Q("adapter.alpha", "configs/s4_pass1_r64_v2_anneal.yaml", "lora_alpha: 128", "alpha 128"),
          Q("adapter.distill_alpha", "configs/s4_pass1_r64_v2_anneal.yaml", "distill_alpha: 0.5", "KL/CE mix 0.5"),
          Q("adapter.distill_T", "configs/s4_pass1_r64_v2_anneal.yaml", "distill_temperature: 1.0", "T 1.0"),
          Q("adapter.parent_selection", LOG, "Held-out eval KL by epoch 0.1710 / **0.1617** / 0.1662", "epoch 2 selected"),
          Q("data.fresh_pool", PV3_, "cal-B is the 180 ids of `cal_mixed_360.jsonl`", "180 fresh of 360"),
          Q("data.calB_ids_sha", PV3_, "`calB_ids.txt` (sha256 f6fb4ed5…)", "f6fb4ed5…"),
          Q("data.calB_rest_sha", PV3_, "`calB_rest_ids.txt`, sha256 740e573a…", "740e573a…"),
          Q("data.chat_ids_sha", PV4, "ids sha256 ea6c17bc…", "ea6c17bc…"),
          Q("data.batch2_budget", PV3_, "Each shard has a 45-minute budget", "45 min"),
          Q("adapter.params", "configs/s4_pass1_r64_v2.yaml", "30,867,456 parameters", "30,867,456"),
          Q("adapter.modules", "configs/s4_pass1_r64_v2.yaml", "same 120 modules", "120"),
          Q("adapter.parent_training", LOG, "p1r64_v2 (job 3770295) trained 450 steps (3 epochs, 35.5 min trainer time)", "450 steps, 3 epochs"),
          Q("adapter.parent_rows", LOG, "p1 subset sha256 38b88332cca09403af6dc93b50d665f37ded193286e4b8ab31d49a24b1282483, 1,237 rows (≤ 1,024 tokens)", "1,237 rows"),
          Q("adapter.anneal_rows", LOG, "concise512 corpus 635 rows, sha f2a987ba…", "635 rows <= 512 tokens"),
          Q("adapter.anneal_lr", "configs/s4_pass1_r64_v2_anneal.yaml", "learning_rate 3e-5", "lr 3e-5, 1 epoch"),
          Q("adapter.sha_prefix", LOG, "anneal checkpoint-77 (2539d15f…, config d49d1c1c…)", "2539d15f…"),
          Q("model.loop", "../../agent-docs/models/inkling2.md",
            "24 layers and 128 routed experts (top-8). Layers 6–17 are looped: one forward runs them three times",
            "24 layers, 6-17 x3"),
          Q("rw.loopspec", "release_v3/CITATIONS_VERIFIED.md", "lossless, up to 6.83×", "up to 6.83x"),
          Q("rw.wavefront", "release_v3/CITATIONS_VERIFIED.md", "2.42–4.81× on Ouro/Huginn", "2.42-4.81x"),
          Q("rw.loopahead", "release_v3/CITATIONS_VERIFIED.md", "up to 7.82×, lossless", "up to 7.82x"),
          Q("rw.copyloop", "release_v3/CITATIONS_VERIFIED.md", "2.98–10.70× on base models", "2.98-10.70x"),
          Q("rw.dflash2", "release_v3/CITATIONS_VERIFIED.md", "vendor-reported best case 2.77× (MBPP, concurrency 1, one H200, SGLang)", "2.77x vendor best case"),
          Q("rw.dflash2_size", "release_v3/CITATIONS_VERIFIED.md", "0.5B BF16 drafter, Apache-2.0", "0.5B drafter"),
          Q("data.oasst2", PV4, "30 prompts from OpenAssistant oasst2 (2023-11-05 ready trees, Apache-2.0", "oasst2, Apache-2.0"),
          Q("data.oasst2_split", PV4, "15 single-turn root prompts", "15 single + 15 three-turn")]
    for pre in ("all_300", "excl_mini_prior_290", "excl_any_prior_242"):
        t = f"test300.{pre}"
        E += [J(f"{t}.n", T300, f"{pre}.n", ident, None),
              J(f"{t}.speedup_x", T300, f"{pre}.speedup", r2, None, "sum stock s / sum router s"),
              J(f"{t}.speedup_ci95_lo_x", T300, f"{pre}.speedup_ci95.0", r2, None),
              J(f"{t}.speedup_ci95_hi_x", T300, f"{pre}.speedup_ci95.1", r2, None),
              J(f"{t}.time_saved_pct", T300, f"{pre}.time_saved", pct, None),
              J(f"{t}.time_saved_ci95_lo_pct", T300, f"{pre}.time_saved_ci95.0", pct, None),
              J(f"{t}.time_saved_ci95_hi_pct", T300, f"{pre}.time_saved_ci95.1", pct, None),
              J(f"{t}.stock_accuracy_pct", T300, f"{pre}.stock_accuracy", pct, None),
              J(f"{t}.router_accuracy_pct", T300, f"{pre}.router_accuracy", pct, None),
              J(f"{t}.acc_diff_pp", T300, f"{pre}.acc_diff_pp", r1, None, "router - stock, paired"),
              J(f"{t}.acc_diff_ci95_lo_pp", T300, f"{pre}.acc_diff_ci95_pp.0", r1, None),
              J(f"{t}.acc_diff_ci95_hi_pp", T300, f"{pre}.acc_diff_ci95_pp.1", r1, None),
              J(f"{t}.acc_diff_lcb95_one_sided_pp", T300, f"{pre}.acc_diff_lcb95_one_sided_pp", r1, None,
                "5th percentile of the same bootstrap"),
              J(f"{t}.only_router_correct", T300, f"{pre}.only_router_correct", ident, None),
              J(f"{t}.only_stock_correct", T300, f"{pre}.only_stock_correct", ident, None),
              J(f"{t}.mcnemar_p", T300, f"{pre}.mcnemar_p", r2, None, "exact McNemar"),
              J(f"{t}.identical_items", T300, f"{pre}.identical_outputs", ident, None),
              J(f"{t}.state_mismatch", T300, f"{pre}.partition_check.state_mismatch", ident, None),
              J(f"{t}.partition_numeric", T300, f"{pre}.partition_check.verdicts.numeric", ident, None),
              J(f"{t}.outside_valid", T300, f"{pre}.partition_check.outside_valid", ident, None),
              J(f"{t}.nonfinite_logits", T300, f"{pre}.nonfinite_logits", ident, None, "in the divergence replays"),
              J(f"{t}.divergence_replays", T300, f"{pre}.divergence_replays", ident, None)]
        for v in ("near_tie", "ambiguous_tie"):
            E.append(J(f"{t}.verdicts.{v}", T300, f"{pre}.divergence_verdicts.{v}", ident, None))
    E += [J("test300.stock_mean_s", A300, "serial_total_sec", lambda v: round(v / 300), None, "mean wall s per answer"),
          J("test300.router_mean_s", T300, "all_300.router_sec", lambda v: round(v / 300), None, "mean wall s per answer"),
          J("test300.stock_correct", T300, "all_300.stock_accuracy", lambda v: round(v * 300), None, "of 300"),
          J("test300.router_correct", T300, "all_300.router_accuracy", lambda v: round(v * 300), None, "of 300"),
          J("test300.router.tokens_per_round", M300, f"arms.{ROUTER}.mean_tokens_per_round", r2, None),
          J("test300.router.lookup_round_share_pct", M300, f"arms.{ROUTER}.lookup.share_of_rounds", pct, None),
          J("test300.router.truncated", A300, f"arms.{ROUTER}.truncated", ident, None),
          J("test300.stock_truncated", A300, "serial_truncated", ident, None),
          Q("test300.prior_mini", T300_MD, "- 10 items (5 IFEval, 3 BFCL, 2 MMLU-Pro): stock Mini and the p2r32 2-loop adapter",
            "10 items answered by stock Mini before registration"),
          Q("test300.prior_varloop", T300_MD, "- 49 items: a different model, thinkingmachines/TML-d24-varloop-research",
            "49 items answered by TML-d24-varloop-research before registration"),
          Q("test300.registered", T300_MD, "test_300 was registered on 2026-12-03 at 05:40:06 UTC (commit f861ae61",
            "registered 2026-12-03 05:40 UTC"),
          Q("test300.jobs", T300_MD, "jobs 3775926–3775931 (6 shards × 50, exit 0), code 06eb2130", "6 x 50, code 06eb2130")]
    return E


VERDICTS = ("near_tie", "ambiguous_tie", "identical", "state_mismatch")


def get(obj, path):
    """Dotted key path (arm names hold ':' and '@', never '.'); a list index is a number. A verdict missing from a
    verdict-count dict counts 0."""
    keys = path.split(".")
    for i, k in enumerate(keys):
        if isinstance(obj, list):
            obj = obj[int(k)]
        elif k not in obj and i == len(keys) - 1 and keys[-2] == "verdicts" and k in VERDICTS:
            return 0
        else:
            obj = obj[k]
    return obj


def main():
    out, bad = [], []
    cache = {}
    for e in entries():
        f = EL / e["file"]
        if e["kind"] == "json":
            d = cache.setdefault(e["file"], json.loads(f.read_text()))
            v = e["fn"](get(d, e["key"]))
            if e["shown"] is not None and e["shown"] != v:
                bad.append((e["id"], e["shown"], v))
            row = {k: e[k] for k in ("id", "file", "key")} | {"value": v}
        else:
            txt = cache.setdefault(e["file"], f.read_text())
            if e["quote"] not in txt:
                bad.append((e["id"], "quote not found", e["quote"][:60]))
            row = {"id": e["id"], "file": e["file"], "quote": e["quote"], "value": e["shown"]}
        if e.get("note"):
            row["note"] = e["note"]
        out.append(row)
    if bad:
        for b in bad:
            print("MISMATCH", b, file=sys.stderr)
        raise SystemExit(1)
    doc = {"about": "Every number used in release_v3 (README, paper, site, cards, posts), with its source. Paths are "
                    "relative to research/elastic_loop/. kind json: value read by key (dotted path; list index as a "
                    "number) and rounded as shown; kind quote: the verbatim text in a Markdown source. Built and checked "
                    "by tools/build_numbers.py. 'router' = arm specp1:12:3:look2x15 (1-loop p1 draft + copy-ahead, "
                    "3-loop verify); 'stock' = serial 3-loop Mini.",
           "test300": "The sealed test_300 run (stock + router, PREREG_router_test300.md addendum 2): entries test300.*, "
                      "from router_v2/test300_v3/ (all 300 items; the 290 outside the 10 items stock Mini answered before "
                      "registration; the 242 outside all 58 items with any earlier model output).",
           "units": {"cost.modal": "Modal usage is given in GPU time (32 GPU-min + 3.2 GPU-h), as the run log records it."},
           "numbers": out}
    OUT.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n")
    print(f"[ok] {len(out)} numbers checked and written to {OUT}")


if __name__ == "__main__":
    main()
