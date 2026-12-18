# Phase 01 validation

## Scope and evidence

This gate covers infrastructure and feasibility. It excludes ingestion, runtime guardrails, retrieval quality and business impact. Paths under requirements, architecture and benchmarks are relative to docs. Rows 1–12 use repository inspection, including the historical page screen and a direct read of the pinned [Odoo licence](https://github.com/odoo/documentation/blob/8da9b92db716641200f40191391246987d441f3b/LICENSE). The screen demonstrates candidate volume only. Rows 13–23 use local execution. Earlier [Ollama](step_17_ollama.json) and [model](step_18_models.json) probes are historical, including the restart evidence.

## Environment and performance

Windows 11, Ryzen 7 7445HS, 15.23 GiB usable, RTX 2050 4 GiB. Docker 29.10.2 and Compose 5.8.1 hosted Python 3.11.18, uv 0.14.0, Torch 2.16.0+cpu and Sentence Transformers 5.7.0. The [benchmark](../benchmarks/hardware_benchmark.md) at db5f9d1 measured 518 ms median warm support latency, 27 ms query encoding, 120 ms for 20 pairs and 3.17 ms for exact top five. These short synthetic examples cannot establish quality or long-input capacity.

## Verification and corrective actions

Use the [README](../../README.md) setup, then run the following from PowerShell.

```powershell
./scripts/dev.ps1 'sh scripts/check_quality.sh'
./scripts/dev.ps1 'python -m pytest tests/integration --tb=short'
./scripts/benchmark.ps1
```

The existing 54 unit cases passed before changes. At the code state committed through 4cf986c, 58 unit and four smoke tests passed in 1.22 s combined. Four service tests passed in 57.41 s. Each suite had zero failures, skips and deselections. The [isolated reproduction](clean_environment_reproduction.md) repeated both suites. CI uses the same lock to type-check ML scripts without fetching weights.

The first benchmark requested an incomplete offline snapshot. Matching the verified file filter fixed it. Capturing container progress with stdout prevented Windows job errors. Explicitly binding benchmark arguments resolved mypy inference and Ruff closure findings. Windows mode normalization applies to a temporary copy only. The published port exceptions retain their contract names. The legacy reranker spelling resolves to the pinned cache. No credentials were replaced.

## Security and risks

Settings reject missing, reused and malformed credentials and redact representations. The database is internal and Ollama publishes only to loopback. Tests use temporary records. Git review checked ignored files, Python modes, local Markdown targets and staged changes. No weights, private environment, database files or raw corpus were identified in the candidate. Authorization, injection resistance and controlled writes remain design requirements. Cache reuse leaves fresh download availability untested.

## Acceptance checklist

| Test | Expected | Actual | Status | Issue | Fix | Retest |
|---|---|---|---|---|---|---|
| 1 | Domain | Odoo 18 eCommerce, English • requirements/domain_selection.md | PASS | — | — | — |
| 2 | Licence | Pinned LICENSE read directly at 8da9b92db716641200f40191391246987d441f3b, CC BY-SA 4.0 | PASS | — | — | — |
| 3 | Volume screen | Historical domain_selection.md totals 208 files and 186 candidates. Phase 02 must establish 150–400 usable pages. | PASS | — | — | — |
| 4 | Business requirements | requirements/business_requirements.md, 20a5504 | PASS | — | — | — |
| 5 | Scope | requirements/project_scope.md, 20a5504 | PASS | — | — | — |
| 6 | Technology stack | architecture/technology_stack.md, a6f7099 | PASS | Legacy name | Canonical alias | Integration passed |
| 7 | Architecture | Root DESIGN.md, 32df538 | PASS | — | — | — |
| 8 | Typed interfaces | app/schemas plus 36 contract tests | PASS | — | — | — |
| 9 | Preliminary database design | architecture/database_design.md, 4ddaec6 | PASS | — | — | — |
| 10 | Security design | architecture/security.md, 4ddaec6 | PASS | — | — | — |
| 11 | Git initialized | main history starts at 242bc33 | PASS | — | — | — |
| 12 | Layout | git ls-files and 2534307 | PASS | — | — | — |
| 13 | Locked dependencies | 68 resolved, 64 installed on Linux | PASS | — | — | — |
| 14 | Configuration | 20 tests and fresh settings load | PASS | — | — | — |
| 15 | Compose | Isolated and development services healthy | PASS | — | — | — |
| 16 | PostgreSQL | 16.16, Python connection verified | PASS | — | — | — |
| 17 | pgvector | 1.0.0, vector(384) and score reconciliation | PASS | — | — | — |
| 18 | LLM | Ollama 0.40.24, both completion shapes verified | PASS | — | — | — |
| 19 | Encoder | Normalized 384-wide vectors and relevant passage first | PASS | — | — | — |
| 20 | Reranker | Expected document ranked first on CPU | PASS | — | — | — |
| 21 | Benchmark | 183 successful observations in benchmarks/hardware_results.json | PASS | Offline filter | Match cached files | 183 passed |
| 22 | Model settings | benchmarks/model_configuration.md | PASS | — | — | — |
| 23 | Tests | 62 lightweight and 4 integration passed locally | PASS | Binding errors | Explicit partials | Strict checks passed |
| 24 | CI | Run [50268140801](https://github.com/24Bhuvan/Support-Copilot/actions/runs/50268140801) on b7622f850783951409d607f42577ab898b7ae7f9 | PASS | — | — | — |
| 25 | Reproduction | See clean_environment_reproduction.md | PASS | — | — | — |
| 26 | Documentation | README 9c5be55, benchmark and validation reports | PASS | — | — | — |
| 27 | Git sync | Clean synchronized main at b7622f850783951409d607f42577ab898b7ae7f9 | PASS | — | — | — |

## Phase gate

27/27 passed, 0 failed, 0 blocked, 0 pending. Completion 100.00%. **PASS**. The recorded gate covers the cited commit. Any later evidence-only commit requires its own remote check before tagging.
