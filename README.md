# inkling-selfspec

**Inkling-2-Mini answers 1.9× faster at the same accuracy with no extra draft model — plus a 6.3M-parameter Halo KV Bridge that solves cross-loop KV collapse (22% → 84%) and matches stock accuracy at 2.0× inside skip-verification.**

Inkling-2-Mini is a 26.4B looped MoE: 24 physical layers whose middle 12 layers run **three times per token** (48 effective layers). Using **two custom distillation trainers in Halo** (`PassDistillationTrainer` and `KVBridgeDistillationTrainer`), we turn Inkling-2-Mini into its own adaptive-depth accelerator:

1. **Exact self-speculation (`v3`, 1.92×–1.96× across 435 paired items):** a 30.9M-parameter 1-loop LoRA (`p1`) plus free context copies draft tokens that untouched 3-loop Mini verifies in a single forward pass. On the pre-registered **300-item sealed test**, mean answer time drops from **116 s → 60 s (1.92× faster)** with **249/300 correct for both** (*p* = 1.00). Replicated on 75 fresh questions (**1.93×**, 63 → 64/75) and 60 untouched `cal-B` items (**1.96×**, 53/60 each).
2. **Causal loop-memory discovery:** forcing Loops 2 & 3 to read Loop 1's raw KV cache collapses accuracy from **92% → 22%** (46/50 → 11/50), and masking generated-history KV collapses it to **0%** (0/25) — while letting the Loop-1 drafter read Loop-3 KV raises top-1 agreement **+2.2 pp** (89.3% → 91.5%), providing the direct causal mirror image of concurrent **LoopMax** (`arXiv:2612.11533`).
3. **The $10.56 Halo KV Bridge (`KVBridgeDistillationTrainer`):** a 6.3M-parameter rank-64 map (26.4B trunk frozen) trained on Modal H200 ($6.17 v1 + $4.39 v2) translates Loop-1 K/V directly into Loop-2/3 K/V — closing **89% of the copy collapse (22% → 84%, 42/50; 63/75 vs 68/75 pooled)** under 100% replacement, and inside skip-verification matching stock accuracy (**46/50**) at **2.00×** (v2) and reaching **2.26×** at 45/50 (v1).

Read the [paper (PDF)](paper/main.pdf) or the [interactive Hugging Face Space](https://huggingface.co/spaces/tarat122/inkling-selfspec).

![Stock Inkling-2-Mini 126 s per answer vs 65 s with the router: 1.9× faster, 84.0% vs 85.3% correct](paper/figs/fig_bars.png)

*Mean seconds per answer on 75 fresh questions, stock and router on the same GPU. All 75 got faster; [per-question plot](paper/figs/fig_scatter.png).*

---

## Headline results

### 1. Exact self-speculation (`v3`, 435 graded items + 30 chats)

| Evaluation | Stock Inkling-2-Mini | With the router (`v3`) | Change |
|---|---|---|---|
| **Sealed test set (`test_300`, 300)** | 116 s · 83.0% (249/300) | **60 s · 83.0% (249/300)** | **1.92× faster** (48.0% less `[45.3, 50.7]`) · +0.0 pts `[-2.7, +2.7]` |
| **Fresh reasoning, math & code (75)** | 126 s · 84.0% (63/75) | **65 s · 85.3% (64/75)** | **1.93× faster** (48.2% less `[43.5, 52.4]`) · +1.3 pts `[-2.7, +5.3]` |
| **Untouched `cal-B` replication (60, A6000×2)** | 1.00× · 88.3% (53/60) | **0.51× · 88.3% (53/60)** | **1.96× faster** `[1.79, 2.17]` · +0.0 pts `[-5.0, +5.0]` |
| **Everyday chat (30 oasst2)** | 172 s · 90.0% valid | **112 s · 90.0% valid** | **1.54× faster** (35.0% less `[24.6, 43.7]`) |

All seven task families sped up on `test_300` (1.74×–2.13×), with 291/300 answers finishing sooner (8 discordant each way, exact McNemar *p* = 1.00; one-sided 95% lower bound −2.0 pts beside the registered −1.5 pts label threshold). Excluding the 10 items with pre-registration Mini smoke outputs gives **1.91×** `[1.82, 2.02]` (84.5% each, 290 items); excluding all 58 items with any pre-registration output gives **1.90×** `[1.80, 2.00]` (83.9% vs 83.1%, 242 items).

### 2. Cross-loop KV discovery & Halo KV Bridge (A6000 pairs, 0 non-finite)

| Experiment | Stock | Baseline / Comparison | Halo KV Bridge | Outcome |
|---|---:|---:|---:|---|
| **100% KV replacement (50 items)** | 46/50 (92%) | Raw Loop-1 copy: **11/50 (22%)** | **v2: 42/50 (84%)** · v1: 41/50 (82%) | **+62 pp over copy; 89% of collapse closed** (63/75 pooled across 75 items vs 68/75 stock) |
| **Skip-verify + Bridge v2 (50 items)** | 46/50 (1.00×) | Plain skip-verify: 45/50 (1.94×) | **46/50 (2.00×)** | **Exact tie with stock on both sets (22/25 + 24/25) at 2.00×** |
| **Skip-verify + Bridge v1 (50 items)** | 46/50 (1.00×) | Plain skip-verify: 45/50 (1.92×) | **45/50 (2.26×)** | **15% faster than plain skip-verify at equal accuracy** (12% fewer tokens) |
| **Opt-in plain skip-verify (60 `cal-B`)** | 53/60 (1.00×) | `v3`: 53/60 (1.96×) | Skip T=1.96: 51/60 (**2.23×**) | Faster opt-in dial (−3.3 pp); `v3` stays the exact-accuracy headline |

---

## Published artifacts

- **Interactive writeup & live replay Space:** [tarat122/inkling-selfspec](https://huggingface.co/spaces/tarat122/inkling-selfspec)
- **Halo fork (`PassDistillationTrainer` + `KVBridgeDistillationTrainer`):** [TarunTomar122/halo (`inkling-selfspec`)](https://github.com/TarunTomar122/halo/tree/inkling-selfspec)
- **p1 draft adapter (30.9M LoRA):** [tarat122/inkling-selfspec-p1-draft](https://huggingface.co/tarat122/inkling-selfspec-p1-draft)
- **p1 training traces (1,237 verified):** [tarat122/inkling-selfspec-p1-traces](https://huggingface.co/datasets/tarat122/inkling-selfspec-p1-traces)
- **KV Bridge weights (6.3M params, v2 + v1):** [tarat122/inkling-selfspec-kv-bridge](https://huggingface.co/tarat122/inkling-selfspec-kv-bridge)
- **KV Bridge training data (1,173 train + 64 held-out):** [tarat122/inkling-selfspec-kv-bridge-data](https://huggingface.co/datasets/tarat122/inkling-selfspec-kv-bridge-data)
- **Evaluation journals:** [tarat122/inkling-selfspec-evals](https://huggingface.co/datasets/tarat122/inkling-selfspec-evals)
- **Audited agent trajectories (73.2 MB, 167 sessions):** [tarat122/inkling-selfspec-trajectories](https://huggingface.co/datasets/tarat122/inkling-selfspec-trajectories)

## Related work & positioning

We build on speculative decoding [Leviathan et al. 2023; Chen et al. 2023], self-speculative decoding [LayerSkip; Draft & Verify], prompt lookup [Saxena 2023], and looped-transformer decoding [Geiping et al. 2025; LoopSpec; WaveFront; LoopAhead; CopyLoop]. Concurrent **LoopMax** [Lu, Chen & Wang, `arXiv:2612.11533`, Dec 2026] trains 403M–892M parameter block drafters on 1.4M chats across 8× H200s for 1.4B–3.5B looped models (Ouro, Huginn), showing shallow drafters gain 16–30% acceptance from reading deep-loop KV. Our work operates in a complementary, ultra-low-budget 26.4B frontier-MoE regime (30.9M LoRA + 6.3M Halo KV Bridge trained for $10.56) and demonstrates the causal mirror image: deep loops collapse on shallow KV (92% → 22%), and a tiny Halo-trained bridge closes 89% of that gap.

## Platforms used

| Platform | What ran | Cost |
|---|---|---|
| Hugging Face Jobs (H200) | Offline gate; first live pilot; fresh questions batch 1 (42) | about $0.50 + $15.6 + $27 |
| Modal (H200) | Flagged-decision re-check; fresh batch 2 (33); KV Bridge v1 & v2 training; DSpark parity & 4-item pilot | ~3.7 GPU-h + $10.56 + $6.57 |
| Nebius (spot H200) | v4 draft retrain & gate; everyday chat (30) | about $7 |
| University Slurm cluster (H200 MIG & A6000 pairs) | p1 adapter training; `test_300`; `cal-B` replication; loopthink & KV Bridge evals | university allocation |

## Team & License

Team lead: @TarunTomar122 (X: @tarat_211). Built for the White Circle Halo Competition. Base model `thinkingmachines/Inkling-2-Mini` and chat prompts `oasst2` are Apache-2.0; code from our Halo fork is under the Halo License; docs, paper, and figures are Apache-2.0.
