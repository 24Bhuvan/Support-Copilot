# Phase 01 operating point

[Artifact pins](../../app/core/models.py) and [validated settings](../../app/core/config.py) define the defaults. The [recorded run](hardware_results.json) used seed 42 and four Torch threads.

| Choice | Evidence and tradeoff |
|---|---|
| qwen2.5:3b Q4_K_M, digest 357c53fb659c5076de1d65ccb0b397446227b71a42be9d1603d46168015c9e4b | Six completions and six schema checks passed. Prefer GPU Ollama with automatic placement. CPU fallback has no timing guarantee. |
| 2048 context, 96 generated tokens, temperature 0 | Reuse the measured short response budget. Fixed decoding limits variation. Longer answers require new tests. |
| BAAI/bge-small-en-v1.5 at 5c38ec7c405ec4b44b94cc5a9bb96e735b38267a | 384 normalized dimensions on CPU. Batch 32 delivered 128.88 short chunks/s versus 119.86 at 16. Reduce for longer sequences. |
| cross-encoder/ms-marco-MiniLM-L6-v2 at 233902d25c440f23af6f7d6e94d2946bac0bee0a | CPU batch 20 reached 166.81 pairs/s and kept VRAM available. Scores express rank only. Legacy L-6 spelling maps to this cache. |
| 30 per retriever, rerank 20, supply five | Preserve DESIGN.md pending Phase 04. Twenty took 120 ms versus 188 ms for thirty. Quality is unknown. |
| HTTP timeout 120 s, database connection 10 s | Retain startup headroom over 11.34 s and 19 ms observed first calls. HTTPX timeouts apply per operation. |

These are measured defaults for short synthetic probes. They establish neither optimality nor retrieval accuracy.
