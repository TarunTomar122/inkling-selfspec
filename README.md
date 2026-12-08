# inkling-selfspec

**Inkling-2-Mini answers 1.9× faster with the same accuracy, and no extra model. The full 3-loop model still checks every token.**

Inkling-2-Mini is a looped model: it runs 12 of its 24 layers three times for every token it writes. Most tokens don't need all that work. **The router** lets the model use less of it wherever it can. At each step it either copies a span from earlier in the text (free) or drafts a few tokens with a single loop plus a small LoRA. Stock 3-loop Mini then checks the whole guess in one pass and keeps only what it would have written itself. On the pre-registered **300-item sealed test set**, the mean answer takes **60 s instead of 116 s (1.92× faster)**, and both answer **83.0%** correctly (249 of 300 each). On 75 fresh reasoning, maths and code questions the mean is 65 s instead of 126 s, at 85.3% vs 84.0% accuracy. Every run was pre-registered before its first result.

Read the [paper (PDF)](paper/main.pdf) or the [one-page summary](https://taruntomar122.github.io/inkling-selfspec/).

![Stock Inkling-2-Mini 126 s per answer vs 65 s with the router: 1.9× faster, 84.0% vs 85.3% correct](paper/figs/fig_bars.png)

*Mean seconds per answer on 75 fresh questions, stock and router on the same GPU. All 75 got faster; [per-question plot](paper/figs/fig_scatter.png).*

---

## Headline results

| | Stock Inkling-2-Mini | With the router | Change |
|---|---|---|---|
| **Sealed test set** (300) | 116 s per answer · 83.0% correct | **60 s per answer · 83.0% correct** | **1.92× faster** (48.0% less time [45.3, 50.7]) · accuracy +0.0 pts [−2.7, +2.7] |
| **Fresh reasoning, maths & code questions** (75) | 126 s per answer · 84.0% correct | **65 s per answer · 85.3% correct** | **1.93× faster** (48.2% less time [43.5, 52.4]) · accuracy +1.3 pts [−2.7, +5.3] |
| **Everyday chat** (30 prompts) | 172 s per answer | **112 s per answer** | **1.54× faster** (35.0% less time [24.6, 43.7]) |

The brackets are 95% confidence intervals. Each question is answered by stock and by the router on the same GPU, in the same process, timed by the same clock. The sealed test ran on H200 3g MIG slices and the other rows on full H200s, so seconds compare within a row.

**Sealed test, in detail.** All seven task families got faster (1.74–2.13×), and 291 of the 300 answers finished sooner. 8 items only the router got right and 8 only stock got right (exact McNemar p = 1.00). The pre-registered rule labels accuracy as held when the one-sided 95% lower bound of the difference is above −1.5 pts; at 300 items the bound is −2.0 pts, so we report the equal point accuracy with its interval rather than that label.

**Earlier runs on test items, disclosed.** The test set was registered on 3 Dec at 05:40 UTC. Before that, 10 of its items (5 IFEval, 3 BFCL, 2 MMLU-Pro) were answered by stock Mini and a 2-loop adapter in capability smoke runs, whose IFEval and MMLU-Pro truncation rates informed the shared 3,072-token answer cap; 49 were answered by a different model (TML-d24-varloop-research) in a loop-count study. The router's draft length, margin threshold and copy rule were chosen on calibration items only. Leaving out the 10 Mini items: 1.91× faster [1.82, 2.02] on 290 items, 84.5% correct for both. Leaving out all 58 items with any earlier output: 1.90× faster [1.80, 2.00] on 242 items, 83.9% vs 83.1% correct (−0.8 pts [−3.7, +2.1]).

---

## What it is

- **No extra model.** The draft is Inkling-2-Mini itself, run at one loop with a small LoRA ("p1": r64 on the 120 attention modules, 30.9M parameters, distilled from 3-loop Mini). The checker is the untouched release, `thinkingmachines/Inkling-2-Mini` at revision `fcd43a4241eb71e9f56f5f4d4bb125438cc613d9`.
- **Free copies.** Answers often repeat their question or themselves. When the last few tokens appeared earlier, the router proposes what came next at no cost.
- **Stock's own greedy choices.** Every token kept is one the 3-loop model picks greedily in its verify forward. Text can still differ from serial stock decoding where bf16 rounding flips a near or exact tie (35 of 300 sealed-test answers are token-identical; see *Evidence and rigor*).

## How it works

```mermaid
flowchart LR
    C["Text so far"] --> Q{"Seen these last<br/>few tokens before?"}
    Q -- "yes" --> L["Copy what came next<br/>(free, ≤ 15 tokens)"]
    Q -- "no" --> D["Draft with 1 loop + LoRA<br/>(≤ 12 tokens, stop when unsure)"]
    L --> V["Stock 3-loop Mini checks<br/>the whole guess in ONE pass"]
    D --> V
    V --> E["Keep the part it agrees with<br/>+ one token of its own"]
    E --> C
```

1. **Copy.** If the last 4, 3 or 2 tokens occurred earlier in the prompt or answer, propose the up to 15 tokens that followed.
2. **Draft.** Otherwise run one loop with the LoRA and propose up to 12 tokens. Stop early at the first token where the draft is unsure (top-1 minus top-2 logit below 3.0).
3. **Check.** Stock 3-loop Mini runs one forward over the whole guess. Checking 16 tokens costs about the same as writing 1 (179–184 ms vs 179 ms on an H200). It keeps the longest prefix it agrees with, plus its own next token.

So the router decides, token by token, how much of the model to spend: a free copy, one loop, or all three. On the fresh questions each check commits 3.2 tokens on average. The 3-loop model checks every token, but only 31% are its own pick: 27% are free copies and 42% are 1-loop drafts it accepted.

---

## Evidence and rigor

- **Pre-registered.** Before each run's first result we wrote down its settings, items, endpoints and pass/fail rules ([`PREREG_v3_calB.md`](docs/prereg/PREREG_v3_calB.md), [`PREREG_v4.md`](docs/prereg/PREREG_v4.md), [`PREREG_router_test300.md`](docs/prereg/PREREG_router_test300.md)). The router's settings (draft length, margin threshold, copy rule) were chosen on a separate calibration set, never on the 300 sealed items or the 75 fresh questions. Items with earlier model outputs are disclosed above.
- **Fair timing.** Stock and router answer each question in the same process, on the same GPU, under the same timer, in alternating order. The intervals come from a paired bootstrap (10,000 resamples), stratified by question type. The 75 questions ran in two batches on two H200 hosts, and the batches agree: 49.5% and 46.2% less time.
- **Checked for losslessness.** Wherever the router's text differs from stock's, we replayed the first differing token and classified it:

  | | Sealed test (300) | Fresh questions (75) | Chat (30) |
  |---|---:|---:|---:|
  | Identical to stock, token for token | 35 | 17 | 0 |
  | First difference is a near tie (within bf16 rounding) | 158 | 41 | 16 |
  | First difference is an exact tie | 103 | 13 | 13 |
  | Flagged as a possible bug, then re-checked | 4 → **all numeric** | 4 → **all numeric** | 1 → **numeric** |

  Each flag was recomputed from 39 other valid ways of building the same model state: 3 fixed constructions, 24 random chunkings and 12 chunkings with rollbacks. The 27 rollback-free constructions define the numeric range; the 12 rollback constructions are a diagnostic. Every flagged decision fell inside that range, and no non-finite logit was recorded in the 265 sealed-test divergence replays. The replay logger records the leader returned by `topk(2)`, which differs from the argmax only at an exact top-2 tie; this happens on 13 fresh, 13 chat and 103 sealed-test items, all counted as exact ties, so no count changes. "Lossless" therefore means the same greedy choices as stock, up to bf16 numerics. It does not mean bit-identical text.

**Scope and observations** (every pre-registered outcome):
- **A longer answer budget.** With a 4,608-token cap the router stayed well inside stock's time (43.8% less) at the same accuracy (+0.0 pts [−4.8, +4.8]); the 4 answers that reached 3,072 tokens also reached 4,608. The router keeps the 3,072-token cap.
- **Draft retraining (v4).** One more epoch of distillation moved draft agreement from 89.31% to 89.38% (pre-registered bar 91.0%), so the released draft stays p1.
- **Chat.** We expected everyday chat to gain less than reasoning. It gained 35% overall, with 23 of the 30 answers finishing sooner (the others took at most 1.25× stock's time).
- **Setting.** All speed-ups are batch-1 greedy decoding in an eager Hugging Face harness.

---

## Reproduce

The code is in `code/` here and in our Halo fork, branch [`inkling-selfspec`](https://github.com/TarunTomar122/halo/tree/inkling-selfspec), with the training pipeline:
- `scripts/benchmarks/inkling2_specdec.py`: the decoder. The router is the arm `specp1:12:3.0:look2x15`.
- `research/elastic_loop/router_v2/specdec_smoke.py`: the paired stock-vs-router harness. Its docstring lists the commands.

```bash
python research/elastic_loop/router_v2/specdec_smoke.py --ids calB_ids.txt --data cal_mixed_360.jsonl \
    --p1 P1_ADAPTER_DIR --arms specp1:12:3.0:look2x15 --n 40 --shard 0/4 --out OUT
python research/elastic_loop/router_v2/specdec_smoke.py merge --ids calB_ids.txt --data cal_mixed_360.jsonl --out MERGED OUT...
python research/elastic_loop/router_v2/analyze_v3.py MERGED/pairs.jsonl --out ANALYSIS
```

To recompute the results from the released journals, see [`docs/test300/README.md`](docs/test300/README.md) for the sealed test and the *Reproduce* section of the [writeup](https://huggingface.co/spaces/tarat122/inkling-selfspec) for the fresh questions and chat; both use `code/analyze_v3.py`. [`numbers.json`](numbers.json) maps every number on this page to its source file and key; `tools/` holds the scripts that built it inside the original research tree.

- **Draft adapter:** [tarat122/inkling-selfspec-p1-draft](https://huggingface.co/tarat122/inkling-selfspec-p1-draft)
- **Eval journals and id lists:** [tarat122/inkling-selfspec-evals](https://huggingface.co/datasets/tarat122/inkling-selfspec-evals)
- **Training traces** (the full training data of the adapter): [tarat122/inkling-selfspec-p1-traces](https://huggingface.co/datasets/tarat122/inkling-selfspec-p1-traces)

---

## Related work

None of the ideas here is new. Speculative decoding drafts cheaply and has the full model verify without changing its output [Leviathan et al. 2023; Chen et al. 2023]. Self-speculative decoding drafts with part of the same network, via early exit or layer skipping, in non-looped models [LayerSkip, Elhoushi et al. 2024; Draft & Verify, Zhang et al. 2024].

For looped models, Geiping et al. (2025, §6.4) proposed drafting with fewer recurrences, as an idea without measurements. Several 2026 papers measure it:
- **LoopSpec** [Cho et al.]: training-free early-loop drafts with pipelining, up to 6.83×.
- **WaveFront** [Ha & Kim]: diagonal depth batching, 2.42–4.81× on Ouro and Huginn.
- **LoopAhead** [Liu et al.]: a small trained drafter on early-loop states, up to 7.82×. This is the closest to our LoRA-tuned 1-loop draft.
- **CopyLoop** [Du & Chung]: copies context spans and uses a shallow pass only to screen them, 2.98–10.70× on base models.

Copy drafting itself is prompt lookup decoding [Saxena 2023; Yang et al. 2023].

For Inkling-2-Mini specifically, the alternative is a separate drafter: **DFlash2** (Inco AI) is a 0.5B draft model whose model card reports a best case of 2.77× (MBPP, concurrency 1, one H200, SGLang).

What this project adds is a careful measurement of one practical combination on a production looped model:
- a LoRA-tuned 1-loop self-draft plus free copies, with no extra model to serve;
- pre-registered, same-GPU paired, lossless evidence on a 300-item sealed test, fresh questions and chat;
- every pre-registered outcome, reported as measured.

**Speed context.** Our 1.9× was measured in an eager Hugging Face harness at batch 1, not an optimised server. The speed-ups above come from other models or runtimes, and DFlash2's is a vendor best case in SGLang, so none of them is a head-to-head comparison.

<details><summary>References</summary>

- Leviathan, Kalman, Matias. Fast Inference from Transformers via Speculative Decoding. ICML 2023. arXiv:2211.17192
- Chen et al. Accelerating Large Language Model Decoding with Speculative Sampling. arXiv:2302.01318 (2023)
- Elhoushi et al. LayerSkip. ACL 2024. arXiv:2404.16710
- Zhang et al. Draft & Verify. ACL 2024. arXiv:2309.08168
- Geiping et al. Scaling up Test-Time Compute with Latent Reasoning: A Recurrent Depth Approach. NeurIPS 2025. arXiv:2502.05171
- Cho et al. LoopSpec: Pipelined Self-Speculative Decoding for Looped Transformers. arXiv:2609.17184 (2026)
- Ha & Kim. WaveFront Decoding: Parallelized Self-Speculative Decoding for Looped Language Models. arXiv:2609.23033 (2026)
- Liu et al. LoopAhead: Speculating Ahead for Faster Decoding in Looped Language Models. arXiv:2610.21594 (2026)
- Du & Chung. CopyLoop: Fast Looped Transformer Decoding via Context Copying and Shallow Screening. arXiv:2610.38822 (2026)
- Saxena. Prompt Lookup Decoding. GitHub, 2023. https://github.com/apoorvumang/prompt-lookup-decoding
- Yang et al. Inference with Reference. arXiv:2304.04487 (2023)
- Inco AI. Inkling-2-Mini-DFlash2 (model card). https://huggingface.co/incoai/Inkling-2-Mini-DFlash2

</details>

---

## Platforms used

| Platform | What ran | Cost |
|---|---|---|
| Hugging Face Jobs (H200) | Offline gate; first live pilot; fresh questions, batch 1 (42) | about $0.50 + $15.6 + $27 |
| Modal (H200) | Re-check of the flagged decisions; fresh questions, batch 2 (33) | about 32 GPU-min + 3.2 GPU-h |
| Nebius (spot H200) | v4 draft retrain and gate; everyday chat (30) | about $7 |
| University Slurm cluster (H200 MIG slices) | Draft adapter training; the 300-item sealed test | university allocation |

## Team

Team lead: @TarunTomar122 (X: @tarat_211)

Built for the White Circle Halo Competition.

## License

- **Base model:** `thinkingmachines/Inkling-2-Mini`, Apache-2.0. The p1 adapter is a derivative of it.
- **Chat prompts:** OpenAssistant oasst2 (2023-11-05 release), Apache-2.0, used with attribution.
- **Questions** come from public benchmarks (GSM8K, MATH, CRUXEval, IFEval, MMLU-Pro, BFCL) and a procedural generator. The released journals hold token ids, timings and verdicts, never question text; the sealed-test journal holds ids, timings, correctness, router output hashes and first-divergence diagnostics, including the token ids at that decision.
- **Code** (`code/`): from our Halo fork, under the Halo License (Apache-2.0 with supplemental terms; full copy in `code/LICENSE-HALO`). Docs, paper and figures: Apache-2.0 (`LICENSE`).
