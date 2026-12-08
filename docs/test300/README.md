# Sealed test set (300 items): router vs stock Inkling-2-Mini

Pre-registered in [`PREREG_router_test300.md`](../prereg/PREREG_router_test300.md) (addendum 2: stock `mini:3` + the router `specp1:12:3.0:look2x15`). 6 shards of 50 items on H200 3g MIG slices, code `06eb2130`, greedy, batch 1, effort high, max_new_tokens 3,072, stock and router in one process per item with rotating order.

| | All 300 | 290 (10 Mini-run items left out) | 242 (all 58 earlier-output items left out) |
|---|---|---|---|
| Seconds per answer (mean), stock / router | 115.55 / 60.06 | 111.89 / 58.49 | 112.18 / 59.00 |
| Speed-up [95% CI] | **1.92×** [1.83, 2.03] | 1.91× [1.82, 2.02] | 1.90× [1.80, 2.00] |
| Time saved [95% CI] | 48.0% [45.3, 50.7] | 47.7% [44.9, 50.5] | 47.4% [44.5, 50.1] |
| Correct, stock / router | 249 / 249 (83.0%) | 245 / 245 (84.5%) | 203 / 201 (83.9% / 83.1%) |
| Δ accuracy [95% CI]; one-sided 95% lower bound | +0.0 pp [−2.7, +2.7]; −2.0 pp | +0.0 pp [−2.8, +2.8]; −2.4 pp | −0.8 pp [−3.7, +2.1]; −3.3 pp |
| Discordant (router only / stock only), exact McNemar p | 8 / 8, 1.00 | 8 / 8, 1.00 | 5 / 7, 0.77 |
| Token-identical / near tie / exact tie / flagged | 35 / 158 / 103 / 4 | 35 / 151 / 100 / 4 | 27 / 128 / 84 / 3 |
| Partition check of the flagged decisions | 4 numeric, 0 outside_valid | 4 numeric | 3 numeric |
| Non-finite logits in the divergence replays | 0 of 265 | 0 of 255 | 0 of 215 |

Intervals: family-stratified paired bootstrap, 10,000 resamples, seed 20261205; the one-sided bound is its 5th percentile. The pre-registered rule labels accuracy as held when the one-sided 95% lower bound of Δ is above −1.5 pp; at n = 300 the bound is −2.0 pp, so that label does not apply, and accuracy is reported as equal in the point estimate with its interval. A further check with margin −3.5 pp (LB > −3.5, Δ ≥ −1.0, McNemar p ≥ 0.05) is post hoc, not pre-registered; it holds on all three sets. Stock's 249/300 is within one item of the 250/300 of the earlier fast-mode run on the same items. 291 of 300 answers finished sooner; every family is faster (1.74× to 2.13×).

**Earlier runs on test items.** test_300 was registered on 2026-12-03 at 05:40:06 UTC (commit f861ae61, `cloud/tier_subsets_v2_b45c170aa2e0a881.json`). Before that, model outputs existed for 58 of its items (`prior_run_ids.json` here, ids only):
- 10 items (5 IFEval, 3 BFCL, 2 MMLU-Pro): stock Mini and the p2r32 2-loop adapter in capability smoke runs, 2026-12-02 20:34–22:48 UTC. Their IFEval and MMLU-Pro truncation rates informed the shared 3,072-token answer cap that both arms use.
- 49 items: a different model, thinkingmachines/TML-d24-varloop-research, at 1, 2 and 3 loops in a loop-count study, 2026-12-03 01:00–04:12 UTC (one item, mmlupro-7979, is in both lists).

The router's draft length, margin threshold and copy rule were chosen on calibration items only. The 290 and 242 columns leave these items out.

Files: `endpoints.json` (all sets, from `code/endpoints_test300.py`), `analysis_300.json`, `analysis_290.json` and `analysis_242.json` (from `code/analyze_v3.py`), `prior_run_ids.json`. The paired journal is `journals/sealed_test300.pairs.jsonl` in [tarat122/inkling-selfspec-evals](https://huggingface.co/datasets/tarat122/inkling-selfspec-evals): ids, timings, correctness and divergence audits, with output token-id hashes only. To recompute (from the repo root; `code/endpoints_test300.py` reads `code/prior_run_ids.json`, a copy of the file here):

```bash
curl -fL -o sealed_test300.pairs.jsonl https://huggingface.co/datasets/tarat122/inkling-selfspec-evals/resolve/main/journals/sealed_test300.pairs.jsonl
uv run --no-project --with numpy python code/analyze_v3.py sealed_test300.pairs.jsonl --out A300
uv run --no-project --with numpy python code/endpoints_test300.py sealed_test300.pairs.jsonl --out E300
```
