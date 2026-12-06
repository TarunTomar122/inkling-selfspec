# Code

These files come from our fork of [White Circle Halo](https://github.com/whitecircle/halo). They are licensed under the **Halo License** (Apache-2.0 with supplemental terms); the full copy is in [LICENSE-HALO](LICENSE-HALO).

| File | What it is |
|---|---|
| `inkling2_specdec.py` | The router's decoder: the 1-loop LoRA draft with its margin stop (K 12, tau 3.0), prompt-lookup copy rounds (n = 4..2, ≤ 15 tokens), one-forward verification by stock 3-loop Inkling-2-Mini, and cache rollback. |
| `specdec_smoke.py` | The live paired harness: stock and router on the same GPU and timer, rotating arm order, divergence replays, the partition check, and resumable journals. |
| `analyze_v3.py` | The paired, family-stratified bootstrap analysis behind every interval in the README. |
| `build_chat.py` | Builds the 30-prompt everyday-chat set from OpenAssistant oasst2 (Apache-2.0). |

The decoder runs inside the Halo evaluation harness (`scripts/benchmarks/inkling2_elastic_eval.py` in the fork), which loads Inkling-2-Mini with the draft adapter merged into a GPU weight bank. The full harness, with its reproduce command, ships in the competition submission branch of the public fork.
