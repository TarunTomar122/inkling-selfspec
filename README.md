# inkling-selfspec

**Inkling-2-Mini answers up to 2.3× faster without an external drafter.**

Inkling-2-Mini is a 26.4B looped MoE that runs its 12 middle layers three times for every token. I built two custom distillation trainers in Halo so the model can speed itself up with no separate draft model. The first trainer teaches loop 1 to draft for loops 2 and 3, cutting answer time nearly in half across 435 paired items (1.92× to 1.96×) with the same accuracy. Pushing further led to a surprise: skipping loops 2 and 3 naively fails because their attention cache breaks on loop-1 memory (accuracy drops from 92% to 22%). The second trainer fixes that with a 6.3M-parameter KV Bridge, recovering 89% of the drop and reaching **2.00× at stock accuracy (46/50)** and **2.26× at 45/50**.

| | Speed compared with stock Inkling-2-Mini | Accuracy |
|---|---:|---|
| Stock Inkling-2-Mini (all three loops for every token) | 1.00× | baseline |
| **Part 1:** loop 1 drafts, all three loops check | **1.92×–1.96×** | the same as stock on 435 paired questions |
| **Part 2:** confident tokens skip the check, the KV Bridge fills in their memory | **up to 2.26×** | 45/50 (bridge v1); bridge v2 gives 2.00× at 46/50, the same as stock |

Read the [paper (PDF)](paper/main.pdf) or try the [interactive Hugging Face Space](https://huggingface.co/spaces/tarat122/inkling-selfspec).

![Inkling-2-Mini answers up to 2.3× faster without an external drafter: stock 1.00×; Part 1, loop-1 drafting, 1.92× at 249/300 correct, the same as stock; Part 2, skip the check plus KV Bridge v2, 2.00× at 46/50, the same as stock; KV Bridge v1, 2.26× at 45/50](paper/figs/fig_speed.png)

---

## Part 1: loop 1 drafts and the full model checks every token, for 1.9× at the same accuracy

With a small LoRA adapter on top (`p1`, 30.9M parameters, trained with our Halo `PassDistillationTrainer` on 1,237 checked answers), Inkling-2-Mini running a single loop picks the same token as the full model about 9 times out of 10. Loop 1 drafts up to 12 tokens ahead (or we copy up to 15 tokens when the last few words already appeared earlier), and the unmodified three-loop model checks the whole draft in one forward pass, keeping every token it agrees with. Because the full model approves every token, the answers match stock up to bf16 rounding.

| Evaluation | Stock Inkling-2-Mini | With loop-1 drafting | Change |
|---|---|---|---|
| **Sealed test set (`test_300`, 300)** | 116 s · 83.0% (249/300) | **60 s · 83.0% (249/300)** | **1.92× faster** (48.0% less time [45.3, 50.7]) · +0.0 pts [−2.7, +2.7] |
| **Brand-new questions (75)** | 126 s · 84.0% (63/75) | **65 s · 85.3% (64/75)** | **1.93× faster** (48.2% less time [43.5, 52.4]) · +1.3 pts [−2.7, +5.3] |
| **Held-back `cal-B` questions (60, A6000 pair)** | 1.00× · 88.3% (53/60) | **0.51× · 88.3% (53/60)** | **1.96× faster** [1.79, 2.17] · +0.0 pts [−5.0, +5.0] |
| **Everyday chat (30 oasst2)** | 172 s · 90.0% valid | **112 s · 90.0% valid** | **1.54× faster** (35.0% less time [24.6, 43.7]) |
| **The reproduce command, run 3 times (Modal H200)** | 207.8 s mean · 6/6 × 3 | **113.9 s mean · 6/6 × 3** | **1.81× / 1.83× / 1.84×** |

All seven task families sped up on `test_300` (1.74× to 2.13×), with 291/300 finishing sooner. All 9 flagged divergences across 405 H200 answers were bf16 numeric near-ties. Leaving out the 10 test items with pre-registration Mini smoke outputs gives **1.91×** [1.82, 2.02] (84.5% each, 290 items); leaving out all 58 items with any pre-registration output gives **1.90×** [1.80, 2.00] (83.9% vs 83.1%, 242 items).

## Part 2: skipping the check broke the model's memory, and a trained KV Bridge brought it back for up to 2.3×

Trusting loop 1 on confident tokens and skipping the check leaves loops 2 and 3 without their own KV cache for those tokens. Filling it with loop 1's cache dropped accuracy from **92% to 22%** (46/50 to 11/50), and blocking it took accuracy to 0/25: loops 2 and 3 matter most for what they write into memory for later tokens. Our second Halo trainer, `KVBridgeDistillationTrainer`, keeps the 26.4B model frozen and trains a 6.3M-parameter rank-64 map from loop-1 K/V to loop-2/3 K/V. With the bridge supplying that memory for every token, accuracy comes back to **84%** (42/50).

Same 50 questions (25 cal-A + 25 fresh), every method paired per question on one A6000 pair:

| Method | Correct (out of 50) | Speed compared with stock |
|---|---:|---:|
| Stock Inkling-2-Mini | 46 | 1.00× |
| Skip the check, no bridge | 45 | 1.92×–1.94× |
| **Skip the check + KV Bridge v1** | **45** | **2.26×** |
| **Skip the check + KV Bridge v2** | **46, the same as stock** | **2.00×** |

On the 60 held-back cal-B questions, skipping the check without any bridge ran 2.23× faster at 51/60 correct (stock 53/60).

In the other direction, letting the loop-1 drafter read loop-3 memory raises its agreement with the full model from 89.3% to 91.5% of tokens.

## How this compares with DSpark and LoopMax

| | DSpark (ships with Inkling-2-Mini) | LoopMax (arXiv:2612.11533, Dec 7, 2026) | Ours |
|---|---|---|---|
| Extra model at run time | Yes, a ~636 MB drafter | Yes, 403M to 892M parameters | None: 37.2M parameters of adapters on the model itself |
| Training | By the model's makers | 1.4M chats on 8 H200s | 1,237 checked answers for `p1`; one short H200 run per KV Bridge |
| Models | Inkling-2-Mini | 1.4B to 3.5B looped models | Inkling-2-Mini, 26.4B |
| Where the time saving comes from | Fewer full-model runs | Fewer full-model runs | Fewer full-model runs (Part 1) and fewer loops per token (Part 2) |
| What it shows about loops | Not studied | Shallow drafters improve when they read deep-loop memory | The same effect, plus the reverse: deep loops break on shallow memory, and a 6.3M bridge repairs most of it |

---

## Published models, datasets and code

- **Interactive Hugging Face Space:** [tarat122/inkling-selfspec](https://huggingface.co/spaces/tarat122/inkling-selfspec)
- **Halo fork (`PassDistillationTrainer` + `KVBridgeDistillationTrainer`):** [TarunTomar122/halo (`inkling-selfspec`)](https://github.com/TarunTomar122/halo/tree/inkling-selfspec)
- **p1 draft adapter (30.9M LoRA):** [tarat122/inkling-selfspec-p1-draft](https://huggingface.co/tarat122/inkling-selfspec-p1-draft)
- **p1 training traces (1,237 verified):** [tarat122/inkling-selfspec-p1-traces](https://huggingface.co/datasets/tarat122/inkling-selfspec-p1-traces)
- **KV Bridge weights (6.3M params, v2 + v1):** [tarat122/inkling-selfspec-kv-bridge](https://huggingface.co/tarat122/inkling-selfspec-kv-bridge)
- **KV Bridge training data (1,173 train + 64 held-out):** [tarat122/inkling-selfspec-kv-bridge-data](https://huggingface.co/datasets/tarat122/inkling-selfspec-kv-bridge-data)
- **Evaluation journals:** [tarat122/inkling-selfspec-evals](https://huggingface.co/datasets/tarat122/inkling-selfspec-evals)
- **Audited agent trajectories (73.2 MB, 167 sessions):** [tarat122/inkling-selfspec-trajectories](https://huggingface.co/datasets/tarat122/inkling-selfspec-trajectories)

## Platforms used for training and evaluation

| Platform | What ran | Cost |
|---|---|---|
| Hugging Face Jobs (H200) | Offline gate; first live pilot; fresh questions batch 1 (42) | about $0.50 + $15.6 + $27 |
| Modal (H200) | Flagged-decision re-check; fresh batch 2 (33); KV Bridge v1 & v2 training; DSpark parity & 4-item pilot; `REPEATS=3` smoke | ~3.7 GPU-h + $10.56 + $6.57 + $2.22 |
| Nebius (spot H200) | v4 draft retrain & gate; everyday chat (30) | about $7 |
| University Slurm cluster (H200 MIG & A6000 pairs) | `p1` adapter training; `test_300`; `cal-B` replication; loopthink & KV Bridge evals | university allocation |

## Team lead and license

Team lead: @TarunTomar122 (X: @tarat_211). Built for the White Circle Halo Competition. Base model `thinkingmachines/Inkling-2-Mini` and chat prompts `oasst2` are Apache-2.0; code from our Halo fork is under the Halo License; docs, paper, and figures are Apache-2.0.
