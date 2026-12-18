#!/bin/sh
set -eu
uv lock --check
uv sync --locked
export PATH="${UV_PROJECT_ENVIRONMENT:-$PWD/.venv}/bin:$PATH"
if [ "${WINDOWS_BIND:-0}" = 1 ]; then
    work=$(mktemp -d)
    trap 'rm -rf "$work"' EXIT
    cp -r app tests scripts pyproject.toml mypy.ini .env.example "$work/"
    cd "$work"
    find app tests scripts -type f -name '*.py' -exec chmod 644 {} +
fi
ruff check app tests scripts
ruff format --check app tests scripts
mypy app tests scripts
python -m pytest tests/unit tests/smoke
