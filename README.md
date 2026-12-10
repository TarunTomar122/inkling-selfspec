# inkling-selfspec

**Inkling-2-Mini runs 1.9× faster at the same accuracy across 435 paired items, and up to 2.3× faster with a $10.56 Halo KV Bridge that fixes cross-loop memory collapse, with no separate draft model.**

Inkling-2-Mini is a 26.4B looped MoE: 24 physical layers whose middle 12 layers run three times per token (48 effective layers). I built two custom distillation trainers in Halo (`PassDistillationTrainer` and `KVBridgeDistillationTrainer`) so the model can speed itself up without loading an external draft model:

| Stage | What we built | Speedup vs stock | Accuracy | What we learned |
|---|---|---:|---:|---|
| **1. Exact self-spec (`v3`)** | `PassDistillationTrainer` (30.9M 1-loop LoRA `p1` + free copies) | **1.92×–1.96×** | **Same accuracy across 435 paired items** (249/300, 64/75, 53/60) | Loop 1 already predicts 89.3% of stock tokens, and 3-loop Mini verifies batches cleanly |
| **2. Loop-memory ablation** | Causal KV tests (`KV_COPY_ALL`, `KV_MASK_ALL`) | — | **92% → 22%** (copy), **0%** (masked) | Skipping loops 2 and 3 naively fails because loops 2 and 3 break on loop 1's raw KV cache |
| **3. Halo KV Bridge** | `KVBridgeDistillationTrainer` (6.3M rank-64 map, $10.56 Modal) | — | **22% → 84%** (42/50, **89% recovered**) | A small frozen-trunk map translates loop-1 K/V into loop-2/3 K/V |
| **4. Skip-verify + Bridge** | `BridgeSkipBackend` (drops 3-loop catch-up on 62–65% of tokens) | **2.00× (v2), 2.26× (v1)** | **46/50 tie with stock (v2)**, **45/50 (v1)** | Removes 3-loop KV catch-up on accepted 1-loop tokens without an external draft model |

Read the [paper (PDF)](paper/main.pdf) or try the [interactive Hugging Face Space](https://huggingface.co/spaces/tarat122/inkling-selfspec).

![Stock Inkling-2-Mini 126 s per answer vs 65 s with the router: 1.9× faster, 84.0% vs 85.3% correct](paper/figs/fig_bars.png)

---

## How this compares to bundled DSpark and LoopMax

| Approach | Extra draft weights | Training cost | What it cuts | Takeaway |
|---|---|---|---|---|
| **Bundled DSpark (`mtp.safetensors`)** | ~636 MB separate drafter | Pre-trained by model lab | Number of 3-loop passes (still runs all 3 loops per verify) | Strong external drafter (~2.54× in our 4-item HF probe, ~2.67×+ in vLLM), orthogonal to depth-skipping |
| **LoopMax (`arXiv:2612.11533`, Dec 7, 2026)** | 403M–892M trainable params | 1.4M chats on 8× H200s (1.4B–3.5B models) | Parallel block drafting reading final-loop KV | Shows shallow drafters gain 16–30% from deep KV; we test the causal mirror image on a 26.4B MoE |
| **inkling-selfspec + Halo KV Bridge (ours)** | **No extra model** (30.9M LoRA + 6.3M bridge) | **$10.56 Modal** for KV Bridge + 1,237 traces for `p1` | **Both** 3-loop pass count (`v3`) **and** loop depth itself (KV Bridge) | **1.92×–1.96× exact across 435 items**, **2.00×–2.26×** with KV Bridge, and orthogonal to external drafters |

---

## Verified results

### 1. Exact self-speculation (`v3`, 435 graded items + 30 chats + `REPEATS=3`)

| Evaluation | Stock Inkling-2-Mini | With the router (`v3`) | Change |
|---|---|---|---|
| **Sealed test set (`test_300`, 300)** | 116 s · 83.0% (249/300) | **60 s · 83.0% (249/300)** | **1.92× faster** (48.0% less `[45.3, 50.7]`) · +0.0 pts `[-2.7, +2.7]` |
| **Fresh reasoning, math & code (75)** | 126 s · 84.0% (63/75) | **65 s · 85.3% (64/75)** | **1.93× faster** (48.2% less `[43.5, 52.4]`) · +1.3 pts `[-2.7, +5.3]` |
| **Untouched `cal-B` replication (60, A6000×2)** | 1.00× · 88.3% (53/60) | **0.51× · 88.3% (53/60)** | **1.96× faster** `[1.79, 2.17]` · +0.0 pts `[-5.0, +5.0]` |
| **Everyday chat (30 oasst2)** | 172 s · 90.0% valid | **112 s · 90.0% valid** | **1.54× faster** (35.0% less `[24.6, 43.7]`) |
| **Reproduce smoke (`REPEATS=3`, Modal H200)** | 207.8 s mean · 6/6 × 3 | **113.9 s mean · 6/6 × 3** | **1.81× / 1.83× / 1.84×** (45.2% mean saved) |

All seven task families sped up on `test_300` (1.74× to 2.13×), with 291/300 finishing sooner (McNemar *p* = 1.00). All 9 flagged divergences across 405 H200 items passed a 39-construction partition check as bf16 numeric. Excluding 10 items with pre-registration Mini smoke outputs gives **1.91×** `[1.82, 2.02]` (84.5% each, 290 items); excluding all 58 items with any pre-registration output gives **1.90×** `[1.80, 2.00]` (83.9% vs 83.1%, 242 items).

### 2. Loop memory ablations & Halo KV Bridge (A6000 pairs, 0 non-finite)

| Experiment | Stock | Comparison arm | Halo KV Bridge | Outcome |
|---|---:|---:|---:|---|
| **100% KV replacement (50 items)** | 46/50 (92%) | Raw Loop-1 copy: **11/50 (22%)** | **v2: 42/50 (84%)**, v1: 41/50 (82%) | **+62 pp over copy; 89% recovered** (63/75 pooled across 75 items vs 68/75 stock) |
| **Skip-verify + Bridge v2 (50 items)** | 46/50 (1.00×) | Plain skip-verify: 45/50 (1.94×) | **46/50 (2.00×)** | **Exact tie with stock on both sets (22/25 + 24/25) at 2.00×** |
| **Skip-verify + Bridge v1 (50 items)** | 46/50 (1.00×) | Plain skip-verify: 45/50 (1.92×) | **45/50 (2.26×)** | **15% faster than plain skip-verify at equal accuracy** (12% fewer tokens) |
| **Opt-in plain skip-verify (60 `cal-B`)** | 53/60 (1.00×) | `v3`: 53/60 (1.96×) | Skip T=1.96: 51/60 (**2.23×**) | Faster opt-in setting (−3.3 pp); `v3` stays the exact-accuracy headline |

---

## Published artifacts

- **Interactive Hugging Face Space:** [tarat122/inkling-selfspec](https://huggingface.co/spaces/tarat122/inkling-selfspec)
- **Halo fork (`PassDistillationTrainer` + `KVBridgeDistillationTrainer`):** [TarunTomar122/halo (`inkling-selfspec`)](https://github.com/TarunTomar122/halo/tree/inkling-selfspec)
- **p1 draft adapter (30.9M LoRA):** [tarat122/inkling-selfspec-p1-draft](https://huggingface.co/tarat122/inkling-selfspec-p1-draft)
- **p1 training traces (1,237 verified):** [tarat122/inkling-selfspec-p1-traces](https://huggingface.co/datasets/tarat122/inkling-selfspec-p1-traces)
- **KV Bridge weights (6.3M params, v2 + v1):** [tarat122/inkling-selfspec-kv-bridge](https://huggingface.co/tarat122/inkling-selfspec-kv-bridge)
- **KV Bridge training data (1,173 train + 64 held-out):** [tarat122/inkling-selfspec-kv-bridge-data](https://huggingface.co/datasets/tarat122/inkling-selfspec-kv-bridge-data)
- **Evaluation journals:** [tarat122/inkling-selfspec-evals](https://huggingface.co/datasets/tarat122/inkling-selfspec-evals)
- **Audited agent trajectories (73.2 MB, 167 sessions):** [tarat122/inkling-selfspec-trajectories](https://huggingface.co/datasets/tarat122/inkling-selfspec-trajectories)

## Platforms used

| Platform | What ran | Cost |
|---|---|---|
| Hugging Face Jobs (H200) | Offline gate; first live pilot; fresh questions batch 1 (42) | about $0.50 + $15.6 + $27 |
| Modal (H200) | Flagged-decision re-check; fresh batch 2 (33); KV Bridge v1 & v2 training; DSpark parity & 4-item pilot; `REPEATS=3` smoke | ~3.7 GPU-h + $10.56 + $6.57 + $2.22 |
| Nebius (spot H200) | v4 draft retrain & gate; everyday chat (30) | about $7 |
| University Slurm cluster (H200 MIG & A6000 pairs) | `p1` adapter training; `test_300`; `cal-B` replication; loopthink & KV Bridge evals | university allocation |

## Team & License

Team lead: @TarunTomar122 (X: @tarat_211). Built for the White Circle Halo Competition. Base model `thinkingmachines/Inkling-2-Mini` and chat prompts `oasst2` are Apache-2.0; code from our Halo fork is under the Halo License; docs, paper, and figures are Apache-2.0.
