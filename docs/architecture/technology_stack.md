# Support Copilot | Technology stack

Phase 01 · Step 04 · 18 December 2026

**Decision** — Build a local Python application backed by PostgreSQL and Ollama. Keep retrieval, model calls and business actions independently testable. The [scope](../requirements/project_scope.md) sets a ₹0 budget. The [business requirements](../requirements/business_requirements.md) define evaluation targets.

## Selected components

| Layer | Choice | Responsibility |
|---|---|---|
| Runtime | Python 3.11, uv | Use one Python minor version across development and CI. Lock dependencies and separate development tools. |
| Ingestion | Python, HTTPX, Beautiful Soup 4 | Fetch approved English Odoo 18.0 HTML, preserve heading anchors and source revisions, remove navigation and deduplicate text. |
| Data | PostgreSQL 16, Psycopg 3, pgvector and pgvector-python | Store passages, vectors, synthetic records and audit events. Use parameterized SQL, versioned migrations and transactions. |
| Keyword search | rank-bm25 (BM25Okapi) | Build an in-memory keyword index per corpus and chunk version. Preserve the mapping from result positions to stable chunk IDs. |
| SQL text search | PostgreSQL tsvector and GIN | Support independent text searches and ingestion checks. Keep this ranking separate from the BM25 benchmark. |
| Embeddings | Sentence Transformers, PyTorch, BAAI/bge-small-en-v1.5 | Encode passages and queries locally. Verify output width before creating vector(384). |
| Vector search | pgvector cosine distance | Use exact search as a reference. Compare a cosine HNSW index with that reference on the same embeddings. |
| Fusion and reranking | Python reciprocal rank fusion (RRF), cross-encoder/ms-marco-MiniLM-L6-v2 | Merge by rank, break ties by stable ID, then score query–passage pairs. |
| Generation | Ollama over HTTPX, initial candidate qwen2.5:3b | Run local inference with deadlines. Validate structured responses before acting. |
| Agent and validation | Explicit Python routing, Pydantic v2, pydantic-settings | Validate configuration, citations and tool arguments. Limit orchestration to three steps. |
| API and UI | FastAPI, Uvicorn, Streamlit | Keep authorization and business logic behind the API. Display citations, action previews, confirmations and outcomes in the UI. |
| Observability | Python logging, JSON events, PostgreSQL, psutil | Record request IDs, stage timings, errors, tool outcomes and benchmark resource use. Exclude raw questions, secrets and sensitive record contents. |
| Evaluation | Python, JSONL, pandas, NumPy | Preserve per-case results and regenerate comparison tables from saved runs. |
| Quality | pytest, Ruff, mypy | Test behaviour, lint and format code, and check types on public interfaces. |
| Reproduction | Docker Compose, Git, GitHub, GitHub Actions | Run PostgreSQL and Ollama locally. Run locked lightweight checks in CI within the free allowance. Keep model downloads and hardware tests local. |

## Decisions to verify

1. **Does hybrid search earn its cost?** Compare BM25, vector, hybrid and hybrid plus reranking on the same 24 development cases. For answerable cases, measure required evidence found at rank five. Use latency to break ties. Record per-query rankings so failures can be traced to a stage.
2. **Does HNSW help at this scale?** Compare top-k overlap with exact cosine search, p50 and p95 latency, index size and build time. Verify the actual query plans. Index overlap measures approximation error. Gold evidence recall measures relevance. Keep exact search if indexing provides no useful benefit.
3. **Can the assistant act safely?** Use allowlisted Python functions for order lookup, ticket creation and escalation. Bind ownership to trusted session state. Require single-use confirmation for both writes and enforce uniqueness in PostgreSQL. Test concurrent retries, cancellation and failed commits.
4. **Does grounding improve answers?** Compare the same local model with and without retrieval on the frozen 56-case test set. Report unsupported answers alongside coverage and false refusals. Keep all test cases out of tuning.

## Provisional settings

- **Steps 12 and 15** — Pin the exact Python environment, package versions and container images. Record model revisions and the Ollama digest when downloaded.
- **Steps 17–20** — Benchmark the candidate models on the target laptop. Record quantization, context, batch size, timeouts, memory and throughput before choosing runtime defaults.
- **Phase 03** — Start with 30 hits per retriever, RRF constant 60, 20 reranking candidates and five context passages. The BGE encoder accepts 512 tokens including special tokens. For oversized inputs such as the 600-token variant, pool subwindow embeddings and normalize the result. Record cross-encoder truncation separately.
- **Phase 04** — Select retrieval settings using development evidence. Keep the final test configuration frozen for evaluation.

## Technical references

[pgvector search and indexing](https://github.com/pgvector/pgvector#querying) · [BGE model card](https://huggingface.co/BAAI/bge-small-en-v1.5) · [Reranker model card](https://huggingface.co/cross-encoder/ms-marco-MiniLM-L6-v2) · [Ollama model](https://ollama.com/library/qwen2.5:3b)

This decision records the selected stack. See the [hardware baseline](../benchmarks/hardware_benchmark.md) for measured components. Retrieval quality remains unverified.
