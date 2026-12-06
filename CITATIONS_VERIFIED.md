# Verified prior work (checked 2026-12-06 on arXiv / HF / GitHub; only these may be cited)

| Work | Citation | URL | How it relates to our router |
|---|---|---|---|
| LoopSpec | Cho et al., "LoopSpec: Pipelined Self-Speculative Decoding for Looped Transformers", arXiv 2609.17184 (2026; NeurIPS 2026 listing) | https://arxiv.org/abs/2609.17184 | Early loop passes draft (training-free), the full depth verifies, with pipelining; lossless, up to 6.83×. Closest prior art for our 1-loop self-draft. |
| WaveFront | Ha & Kim, "WaveFront Decoding: Parallelized Self-Speculative Decoding for Looped Language Models", arXiv 2609.23033 (2026) | https://arxiv.org/abs/2609.23033 | Intermediate-loop drafts with diagonal depth batching; training-free; 2.42–4.81× on Ouro/Huginn. |
| LoopAhead | Liu et al., "LoopAhead: Speculating Ahead for Faster Decoding in Looped Language Models", arXiv 2610.21594 (2026) | https://arxiv.org/abs/2610.21594 | A small TRAINED drafter on early-loop states, verified at full depth; up to 7.82×, lossless. Closest to our LoRA-tuned 1-loop drafter. |
| CopyLoop | Du & Chung, "CopyLoop: Fast Looped Transformer Decoding via Context Copying and Shallow Screening", arXiv 2610.38822 (2026) | https://arxiv.org/abs/2610.38822 | Copies context spans as drafts; a shallow pass only SCREENS (filters) them; full-depth verify; 2.98–10.70× on base models. Not "copy + shallow draft". |
| Recurrent depth | Geiping et al., "Scaling up Test-Time Compute with Latent Reasoning: A Recurrent Depth Approach", NeurIPS 2025, arXiv 2502.05171 | https://arxiv.org/abs/2502.05171 | §6.4 proposes zero-shot self-speculative decoding with fewer recurrences; idea only, no numbers. |
| DFlash2 (Inco AI) | incoai/Inkling-2-Mini-DFlash2, HF model card (0.5B BF16 drafter, Apache-2.0) | https://huggingface.co/incoai/Inkling-2-Mini-DFlash2 | A separate draft model for Inkling-2-Mini; vendor-reported best case 2.77× (MBPP, concurrency 1, one H200, SGLang). The direct Inkling-2-Mini baseline. |
| LayerSkip | Elhoushi et al., ACL 2024, arXiv 2404.16710 | https://arxiv.org/abs/2404.16710 | Early-exit self-speculative decoding (non-looped analogue). |
| Draft & Verify | Zhang et al., arXiv 2309.08168 (ACL 2024) | https://arxiv.org/abs/2309.08168 | Layer-skipping self-speculative decoding. |
| Prompt lookup | Saxena, "Prompt Lookup Decoding", GitHub 2023; Yang et al., "Inference with Reference", arXiv 2304.04487 | https://github.com/apoorvumang/prompt-lookup-decoding · https://arxiv.org/abs/2304.04487 | Copy drafting from context, as used in our lookup rounds. |
| Speculative decoding | Leviathan, Kalman, Matias, ICML 2023, arXiv 2211.17192; Chen et al., arXiv 2302.01318 (2023) | https://arxiv.org/abs/2211.17192 · https://arxiv.org/abs/2302.01318 | Lossless draft-then-verify foundations. |

**Not opened, so do not cite unless checked:** LoopSkim 2611.19896 (a snippet says it found prompt lookup slower than LoopSpec), LoopFill, PackLoop, LoopCache, DLoop, and "Looped Models are Fast Multi-Token Predictors".

**Framing rule:** no novelty claim for the 1-loop self-draft, nor for copy drafting.
- **What may be new:** a LoRA-tuned 1-loop drafter combined with copy drafting, on Inkling-2-Mini (a production looped model), with pre-registered, same-GPU paired, lossless evidence on fresh items and chat, plus reported negatives.
- **Speed context:** our 1.9× is measured in an eager Hugging Face harness at batch 1, not an optimised server. Prior speedups are on other models or runtimes, and DFlash2's is a vendor best case in SGLang.
