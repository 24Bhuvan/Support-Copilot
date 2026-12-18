#!/bin/sh
set -eu
uv sync --locked
export PATH="${UV_PROJECT_ENVIRONMENT:-$PWD/.venv}/bin:$PATH"
python scripts/init_env.py
python -c 'from app.core.config import Settings; Settings(); print("Local settings validated")'
sh scripts/check_quality.sh
