# Local support workload benchmark

Run `./scripts/benchmark.ps1` from PowerShell after [setup](../../README.md).
[Raw samples](hardware_results.json) include UTC times, input sizes, versions and population standard deviations.
First means verified unloaded for Ollama, first invocation per shape for CPU models and first client operation per case for PostgreSQL. OS and database caches remain intact. CPU constructors are timed separately once. Warm rates count generated tokens, chunks, pairs or copied rows per second. Search uses exact cosine distance and a separate EXPLAIN ANALYZE replay. COPY excludes truncation and commit.
Windows samples start before Docker launch and repeat after 500 ms plus probe cost. Short peaks can be missed. RSS is the Python process lifetime high water mark, including imports and prior workloads. GPU allocation differs from utilization.

## Interpretation of the December 18 baseline

The objective is local capacity planning for synthetic support queries. Windows 11, Ryzen 7 7445HS (6 cores, 12 threads), 15.23 GiB usable RAM and RTX 2050 (4 GiB, driver 610.91) hosted Docker 29.10.2 / Compose 5.8.1. Python 3.11.18, uv 0.14.0, Torch 2.16.0+cpu and Sentence Transformers 5.7.0 ran alongside PostgreSQL 16.16, vector 1.0.0 and Ollama 0.40.24.

Qwen loading dominated cold support time (10.23 s of 11.34 s). Reuse a loaded model when memory permits. Ollama reported its full 2,081,779,875 bytes in VRAM. Layer placement was unavailable from the API. Sampled system peaks were 2,075 MiB VRAM, 93% GPU activity, 88% CPU and 14,696,944 KiB RAM in use. Python peaked at 714,860 KiB RSS. The benchmark cgroup records charged memory separately and can exclude shared cached pages. Service-specific peaks were unavailable inside the isolated client.

CPU encoder and ranker loads took 0.557 and 0.184 seconds. Use [short-text batches](model_configuration.md) to amortize CPU overhead. Exact search took only a few milliseconds at 5,000 rows. This provides no evidence for HNSW or long-context performance. Repeated prompts can benefit from prefix caching. Refresh this interpretation separately when regenerating the table.

<!-- generated -->

| Workload | First ms | Warm median ms | Warm rate/s | Pass | Fail |
|---|---:|---:|---:|---:|---:|
| support | 11342.763 | 518.058 | 49.33 | 6 | 0 |
| structured | 7362.877 | 571.730 | 44.59 | 6 | 0 |
| query | 75.462 | 27.122 | 36.87 | 11 | 0 |
| embed_1 | 980.676 | 931.118 | 34.37 | 11 | 0 |
| embed_8 | 294.226 | 295.919 | 108.15 | 11 | 0 |
| embed_16 | 279.212 | 267.012 | 119.86 | 11 | 0 |
| embed_32 | 239.712 | 248.289 | 128.88 | 11 | 0 |
| rank_1 | 115.132 | 16.587 | 60.29 | 11 | 0 |
| rank_5 | 41.130 | 45.953 | 108.81 | 11 | 0 |
| rank_10 | 80.380 | 68.878 | 145.21 | 11 | 0 |
| rank_20 | 134.783 | 119.969 | 166.81 | 11 | 0 |
| rank_30 | 185.080 | 188.161 | 159.44 | 11 | 0 |
| connect | 19.083 | 10.221 | — | 11 | 0 |
| select | 4.495 | 0.257 | — | 11 | 0 |
| copy | 501.778 | 500.808 | 9983.86 | 6 | 0 |
| exact_1 | 8.112 | 3.460 | — | 11 | 0 |
| exact_5 | 4.101 | 3.170 | — | 11 | 0 |
| exact_10 | 5.082 | 3.356 | — | 11 | 0 |
