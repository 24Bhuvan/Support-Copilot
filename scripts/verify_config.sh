#!/bin/sh
set -eu
uv sync --locked
export PATH="${UV_PROJECT_ENVIRONMENT:-$PWD/.venv}/bin:$PATH"
python scripts/init_env.py
python -c 'from app.core.config import Settings; Settings(); print("Local settings validated")'
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cp -r app tests scripts pyproject.toml mypy.ini .env.example "$work/"
cd "$work"
find app tests scripts -type f -name '*.py' -exec chmod 644 {} +
python -m pytest -q -p no:cacheprovider tests/unit
ruff check --no-cache app tests scripts
ruff format --check --no-cache app tests scripts
mypy --strict --explicit-package-bases app tests scripts
