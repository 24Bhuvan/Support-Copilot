# Support Copilot

A local engineering testbed for an Odoo 18.0 support assistant with verifiable answers and controlled actions.

Store agents need to distinguish published instructions from private order status and store-specific policies. The goal is to cite English documentation, decline unsupported claims and restrict account operations to an authorized synthetic customer.

**Phase 01** provides validated settings, typed contracts, containerized services, model probes, repeatable measurements and tests. There is no running support API, UI, corpus, agent or business write path yet.

## Design

Solid connections show today's tests. Dashed connections show the planned application.

```mermaid
flowchart LR
  Tests --> DB[(PostgreSQL and pgvector)]
  Tests --> CPU[BGE and MiniLM on CPU]
  Tests --> LLM[Ollama]
  Agent[Store agent] -.-> UI[Streamlit]
  UI -.-> API[FastAPI]
  Docs[Odoo pages] -.-> Index[Ingestion]
  Index -.-> DB
  API -.-> Search[Hybrid retrieval and reranking]
  Search -.-> CPU
  Search -.-> DB
  Search -.-> LLM
  LLM -.-> Check[Citation verification or refusal]
  API -.-> Tools[Ownership and confirmation checks]
  Tools -.-> DB
```

See [architecture](DESIGN.md), [interfaces](docs/architecture/interfaces.md), [storage](docs/architecture/database_design.md) and [stack decisions](docs/architecture/technology_stack.md). Python contracts and settings live in `app/`, checks in `tests/` and `scripts/`, database bootstrap in `sql/init/` and evidence in `docs/`. The `ingest/`, `ui/`, `data/` and `eval/` trees reserve space for later work.

## Local setup

Use PowerShell from the repository root on Windows with Git, Docker Desktop running Linux containers, Compose with GPU support for the optional override, and free disk for images, dependencies and model caches. The measured machine had 15.23 GiB usable RAM and an RTX 2050 with 4 GiB. Minimum requirements are untested. The development wrapper pins Python 3.11.18 and uv 0.14.0 by image digest. No host Python installation is needed.

```powershell
git clone https://github.com/24Bhuvan/Support-Copilot.git
Set-Location Support-Copilot
./scripts/dev.ps1 -Online -Command 'uv sync --locked && python scripts/init_env.py'
docker compose config --quiet
docker compose up -d --wait
```

The initializer generates separate local secrets once. Keep `.env` private. [Template](.env.example) values configure database host, port, database, user, Ollama URL, model names, seed, logging and timeouts. Keep service names inside Docker. Existing database volumes retain their original credentials. On a fresh database [bootstrap SQL](sql/init/01_extensions.sql) enables vector automatically. PostgreSQL has no published port. Ollama binds to loopback on 11434 by default.

For NVIDIA acceleration use this command in place of the base startup command. The encoder and reranker always use CPU.

```powershell
docker compose -f docker-compose.yml -f docker-compose.gpu.yml up -d --wait
```

Populate caches once with network access. Skip pulls for already verified artifacts. The integration checks reject an unexpected Qwen digest even if its tag matches.

```powershell
docker compose exec -T ollama ollama pull qwen2.5:3b
./scripts/dev.ps1 -Online -Command 'python -m scripts.verify_models --download'
```

The Ollama volume persists weights. The wrapper mounts named venv, uv and Hugging Face volumes. Without `-Online` it uses the internal backend and offline caches. Keep the same checkout revision and [model pins](docs/benchmarks/model_configuration.md) when comparing runs.

## Verification

```powershell
./scripts/dev.ps1 'sh scripts/verify_config.sh'
./scripts/dev.ps1 'sh scripts/check_quality.sh'
./scripts/dev.ps1 'python -m pytest tests/integration --tb=short'
./scripts/benchmark.ps1
docker compose ps
```

The first command also runs quality checks. The second is the standalone equivalent for development. With dependencies cached, lightweight tests can also run without services via `./scripts/dev.ps1 -Online -Command 'python -m pytest tests/unit tests/smoke'`. Tests use synthetic inputs. [Linux CI](.github/workflows/ci.yml) runs strict mypy over model scripts, so it installs CPU libraries from the same lock and caches packages. It requires no weights or services. Annotate public functions, use snake_case and descriptive exception classes, catch specific failures and keep secrets out of diagnostics.

The benchmark unloads Qwen and rewrites the [results](docs/benchmarks/hardware_results.json) and [table](docs/benchmarks/hardware_benchmark.md). On the reference laptop, warm median support generation took 518 ms versus 11.34 s unloaded. A query embedding took 27 ms, reranking 20 short pairs took 120 ms and exact top-five search across 5,000 synthetic vectors took 3.17 ms. These isolated measurements do not predict end-to-end accuracy or production latency.

## Boundaries and roadmap

- [Domain screening](docs/requirements/domain_selection.md) found 186 candidate pages. Phase 02 must check relevance, reuse conditions, duplicates and holdouts before ingestion.
- Phase 03 will compare lexical and dense retrieval, fusion and reranking. Phase 04 will tune on development cases and freeze settings before evaluation.
- Later work includes citation checks, owned order lookup, confirmed ticket creation and human escalation records. No live Odoo calls, real customer data or external messaging are in scope.
- [Security controls](docs/architecture/security.md) describe planned safeguards. Local containers and redacted settings alone cannot enforce customer authorization. See [requirements](docs/requirements/business_requirements.md), [scope](docs/requirements/project_scope.md) and [validation](docs/validation/).

## Licensing

Original code uses the [MIT licence](LICENSE). Odoo S.A. and contributors publish the [pinned documentation](https://github.com/odoo/documentation/blob/8da9b92db716641200f40191391246987d441f3b/LICENSE) under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Preserve attribution and source links, identify changes, share adapted documentation under the same licence and check exceptions before reuse. Model weights remain subject to their own terms.
