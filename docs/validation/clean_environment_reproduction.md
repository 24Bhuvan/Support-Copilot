# Clean application reproduction

Tested d02b663e0423edec3148d993b2c2d931de42d840 on Windows 11 with Docker Desktop, using the CPU Compose configuration. README commit 9c5be55 differs only in README.md and removal of an empty validation marker. The instructions were exercised from the working draft against the committed code. No local source files were copied.

## Procedure

From the original repository, use a unique unused project and temporary path. The following records the names used in this run.

```powershell
$p='scverifyd02b663'
$target=Join-Path $env:TEMP $p
git clone --no-local --quiet . $target
Set-Location -LiteralPath $target
git rev-parse HEAD
./scripts/dev.ps1 -Project $p -Online -Command 'uv sync --locked --offline && python scripts/init_env.py'
$env:OLLAMA_HOST_PORT='21573'
docker compose -p $p config --quiet
docker compose -p $p create
docker run --rm --network none -v support-copilot_ollama_data:/source:ro -v scverifyd02b663_ollama_data:/dest ghcr.io/astral-sh/uv:python3.11-trixie-slim cp -r /source/models /dest/
docker compose -p $p up -d --wait
docker compose -p $p ps
./scripts/dev.ps1 -Project $p -Command 'sh scripts/verify_config.sh'
./scripts/dev.ps1 -Project $p -Command 'python -m pytest tests/integration --tb=short'
git status --short
```

## Observations

The clone contained no .env. The initializer generated independent credentials. A new venv installed 64 packages from cached uv artifacts, falling back to copies across filesystems. Images and Hugging Face snapshots were cached. Only the models directory was copied from the read-only Ollama mount. No fresh internet download was tested.

Compose created separate backend and downloads networks, service containers and data volumes. The database used the same logical name inside a separate PostgreSQL cluster with no published port. Both containers became healthy. The client validated settings, lock, Ruff lint and formatting, strict mypy on 15 files and 62 lightweight tests in 1.54 s. Four integration cases passed in 52.08 s. The checks covered PostgreSQL 16, automatic vector 1.0.0 initialization, vector width, Qwen identity and generation, normalized embeddings, semantic ranking, reranking and NumPy agreement. No failures, skips or deselections. The clone remained clean.

## Cleanup and retest

After checking the resolved temporary path, HEAD and status, Compose down targeted only scverifyd02b663. Its two networks and containers were removed. Explicit volume removal targeted only scverifyd02b663-venv, scverifyd02b663_postgres_data and scverifyd02b663_ollama_data. The temporary checkout was removed and absence verified. The original five volumes, two project networks, healthy services and cached Qwen remained. All four development integration tests passed again in 52.97 s.
