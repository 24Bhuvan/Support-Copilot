"""Offline Phase 01 measurements. Run through scripts/benchmark.ps1."""

import json
import platform
import resource
import statistics as stats
import subprocess
import sys
from collections.abc import Callable
from datetime import UTC, datetime
from functools import partial
from importlib.metadata import version
from pathlib import Path
from time import perf_counter, sleep
from typing import Any

import httpx
import numpy as np
import psycopg

from app.core.config import Settings
from app.core.models import DIMENSIONS, OPTIONS, REVISIONS
from scripts.probes import PROMPTS, generate, metadata

ROOT = Path("docs/benchmarks")
RAW = ROOT / "tmp/run.json"
QUERY = "How can I track my shipped order?"
TEXTS = ["Track your shipped order using the tracking link in your shipping email."] + [
    f"Guide {i}: {topic}"
    for i in range(1, 32)
    for topic in [
        (
            "Reset your password from the login screen using Forgot Password.",
            "Update your billing address in the account preferences before payment.",
            "Change your profile picture by selecting a new image in settings.",
        )[i % 3]
    ]
]
Metrics = dict[str, float]
Report = dict[str, Any]


def measure(
    data: Report,
    name: str,
    device: str,
    inputs: Report,
    action: Callable[[], Metrics],
    runs: int = 10,
) -> None:
    samples: list[Report] = []
    for i in range(runs + 1):
        row: Report = {"utc": datetime.now(UTC).isoformat(), "first": i == 0}
        start = perf_counter()
        try:
            row.update(action())
            row.setdefault("seconds", perf_counter() - start)
        except (
            httpx.HTTPError,
            psycopg.Error,
            ValueError,
            RuntimeError,
            KeyError,
            AssertionError,
            ZeroDivisionError,
        ) as exc:
            row.update(error=type(exc).__name__, seconds=perf_counter() - start)
        row["rss_high_water_KiB"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        peak = Path("/sys/fs/cgroup/memory.peak")
        if peak.exists():
            row["container_peak_bytes"] = int(peak.read_text())
        samples.append(row)
    warm = [s for s in samples[1:] if "error" not in s]
    summary = {}
    for key in warm[0] if warm else []:
        if key in ("utc", "first"):
            continue
        values = [s[key] for s in warm]
        summary[key] = dict(
            min=min(values),
            max=max(values),
            mean=stats.mean(values),
            median=stats.median(values),
            sd=stats.pstdev(values),
        )
    failures = sum("error" in s for s in samples)
    data["workloads"][name] = dict(
        device=device,
        inputs=inputs,
        samples=samples,
        warm=summary,
        failed=failures,
        passed=len(samples) - failures,
    )
    print(name, failures, "failures", flush=True)


def language(data: Report, c: Settings) -> None:
    with httpx.Client(
        base_url=c.ollama_base_url, timeout=c.timeout_seconds, trust_env=False
    ) as client:
        data["ollama"] = client.get("/api/version").raise_for_status().json()["version"]
        data["artifact"] = metadata(client, c.model)

        def loaded() -> list[Report]:
            return [
                m
                for m in client.get("/api/ps").raise_for_status().json()["models"]
                if m["name"] == c.model
            ]

        for name, prompt in PROMPTS.items():
            client.post(
                "/api/generate", json=dict(model=c.model, keep_alive=0)
            ).raise_for_status()
            for _ in range(100):
                if not loaded():
                    break
                sleep(0.1)
            else:
                raise RuntimeError("Unload failed")
            measure(
                data,
                name,
                "Ollama",
                dict(prompt=prompt, chars=len(prompt)),
                partial(generate, client, c, name),
                5,
            )
            data["workloads"][name]["resident"] = loaded()
        client.post(
            "/api/generate", json=dict(model=c.model, keep_alive=0)
        ).raise_for_status()


def models(data: Report) -> None:
    import torch
    from huggingface_hub import snapshot_download
    from sentence_transformers import CrossEncoder, SentenceTransformer

    data.update(threads=torch.get_num_threads(), query=QUERY, texts=TEXTS)
    encoder_path, rank_path = [
        snapshot_download(
            model,
            revision=rev,
            allow_patterns=["*.json", "vocab.txt", "model.safetensors"],
            local_files_only=True,
        )
        for model, rev in REVISIONS.items()
    ]

    def embed(encoder: SentenceTransformer, size: int, query: bool = False) -> Metrics:
        texts = [QUERY] if query else TEXTS
        start = perf_counter()
        vectors = np.asarray(
            encoder.encode(
                texts,
                batch_size=size,
                normalize_embeddings=True,
                show_progress_bar=False,
            )
        )
        elapsed = perf_counter() - start
        norms = np.linalg.norm(vectors, axis=1)
        if vectors.shape != (len(texts), DIMENSIONS) or not np.allclose(
            norms, 1, atol=1e-5
        ):
            raise ValueError("Invalid vectors")
        return dict(
            seconds=elapsed,
            chunks_s=len(texts) / elapsed,
            dimensions=vectors.shape[1],
            norm_error=float(abs(norms - 1).max()),
        )

    def rank(count: int) -> Metrics:
        pairs = [(QUERY, t) for t in TEXTS[:count]]
        start = perf_counter()
        scores = np.asarray(
            ranker.predict(pairs, batch_size=count, show_progress_bar=False)
        ).reshape(-1)
        elapsed = perf_counter() - start
        if (
            len(scores) != count
            or not np.isfinite(scores).all()
            or (count > 1 and scores[0] <= max(scores[1:]))
        ):
            raise ValueError("Invalid ranking")
        return dict(seconds=elapsed, pairs_s=count / elapsed)

    start = perf_counter()
    encoder = SentenceTransformer(encoder_path, device="cpu")
    data["encoder_load_s"] = perf_counter() - start
    measure(
        data,
        "query",
        "cpu",
        dict(chars=len(QUERY), chunks=1),
        partial(embed, encoder, 1, True),
    )
    for size in (1, 8, 16, 32):
        measure(
            data,
            f"embed_{size}",
            "cpu",
            dict(batch=size, chunks=len(TEXTS), chars=list(map(len, TEXTS))),
            partial(embed, encoder, size),
        )
    del encoder
    start = perf_counter()
    ranker = CrossEncoder(rank_path, device="cpu")
    data["ranker_load_s"] = perf_counter() - start
    for count in (1, 5, 10, 20, 30):
        measure(
            data,
            f"rank_{count}",
            "cpu",
            dict(pairs=count, chars=list(map(len, TEXTS[:count]))),
            partial(rank, count),
        )


def database(data: Report, c: Settings) -> None:
    def connect() -> psycopg.Connection[tuple[Any, ...]]:
        return psycopg.connect(
            c.database_url.get_secret_value(),
            connect_timeout=c.db_connect_timeout_seconds,
        )

    def handshake() -> Metrics:
        start = perf_counter()
        with connect():
            return {"seconds": perf_counter() - start}

    measure(data, "connect", "db CPU", {}, handshake)
    vectors = np.random.default_rng(c.random_seed).normal(size=(5000, DIMENSIONS))
    vectors /= np.linalg.norm(vectors, axis=1, keepdims=True)
    rows = [
        (i, json.dumps(v.tolist())) for i, v in enumerate(vectors.astype(np.float32))
    ]
    with connect() as db:

        def ping() -> Metrics:
            if db.execute("SELECT 1").fetchone() != (1,):
                raise ValueError("Ping failed")
            return {}

        measure(data, "select", "db CPU", dict(rows=1), ping)
        data["postgres"], data["pgvector"] = db.execute(
            "SELECT current_setting('server_version'),extversion FROM pg_extension WHERE extname='vector'"
        ).fetchall()[0]
        db.execute("CREATE TEMP TABLE bench_vectors(id int, v vector(384))")

        def insert() -> Metrics:
            db.execute("TRUNCATE pg_temp.bench_vectors")
            start = perf_counter()
            with db.cursor().copy("COPY pg_temp.bench_vectors FROM STDIN") as stream:
                for row in rows:
                    stream.write_row(row)
            elapsed = perf_counter() - start
            if db.execute("SELECT count(*) FROM pg_temp.bench_vectors").fetchone() != (
                len(rows),
            ):
                raise ValueError("Row count")
            return dict(seconds=elapsed, rows_s=len(rows) / elapsed)

        def search(k: int) -> Metrics:
            args = (rows[0][1], k)
            start = perf_counter()
            result = db.execute(
                "SELECT id FROM pg_temp.bench_vectors ORDER BY v <=> %s::vector LIMIT %s",
                args,
            ).fetchall()
            elapsed = perf_counter() - start
            if len(result) != k or result[0] != (0,):
                raise ValueError("Nearest neighbor")
            plan = db.execute(
                "EXPLAIN (ANALYZE,FORMAT JSON) SELECT id FROM pg_temp.bench_vectors ORDER BY v <=> %s::vector LIMIT %s",
                args,
            ).fetchall()[0][0][0]
            return dict(seconds=elapsed, server_s=plan["Execution Time"] / 1000)

        inputs = dict(rows=len(rows), dimensions=DIMENSIONS)
        measure(data, "copy", "db CPU", inputs, insert, 5)
        for k in (1, 5, 10):
            measure(
                data,
                f"exact_{k}",
                "db CPU",
                dict(inputs, k=k),
                partial(search, k),
            )


def run() -> None:
    c = Settings()
    data: Report = dict(
        utc=datetime.now(UTC).isoformat(),
        python=platform.python_version(),
        uv=subprocess.check_output(["uv", "--version"], text=True).strip(),
        packages={
            p: version(p)
            for p in ("torch", "sentence-transformers", "numpy", "psycopg")
        },
        seed=c.random_seed,
        options=OPTIONS,
        models=REVISIONS,
        timeout_s=c.timeout_seconds,
        db_timeout_s=c.db_connect_timeout_seconds,
        workloads={},
        errors={},
    )
    tasks: tuple[tuple[str, Callable[[], None]], ...] = (
        ("ollama", lambda: language(data, c)),
        ("models", lambda: models(data)),
        ("database", lambda: database(data, c)),
    )
    for name, task in tasks:
        try:
            task()
        except Exception as exc:
            data["errors"][name] = type(exc).__name__
            print(name, type(exc).__name__, flush=True)
        RAW.write_text(json.dumps(data, indent=2) + "\n")


def report() -> None:
    data = json.loads(RAW.read_text())
    host = json.loads((ROOT / "tmp/host.json").read_text(encoding="utf-8-sig"))
    data["windows"] = host
    host["peaks"] = {
        key: max(s[key] for s in host["samples"] if s.get(key) is not None)
        for key in host["samples"][0]
        if key != "utc" and host["samples"][0][key] is not None
    }
    (ROOT / "hardware_results.json").write_text(json.dumps(data, indent=2) + "\n")
    lines = [
        "| Workload | First ms | Warm median ms | Warm rate/s | Pass | Fail |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for name, w in data["workloads"].items():
        warm = w["warm"]
        rate = next(
            (
                f"{warm[k]['median']:.2f}"
                for k in ("tokens_s", "pairs_s", "chunks_s", "rows_s")
                if k in warm
            ),
            "—",
        )
        first = w["samples"][0]
        cold = "failed" if "error" in first else f"{first['seconds'] * 1000:.3f}"
        median = f"{warm['seconds']['median'] * 1000:.3f}" if warm else "—"
        lines.append(
            f"| {name} | {cold} | {median} | {rate} | {w['passed']} | {w['failed']} |"
        )
    path = ROOT / "hardware_benchmark.md"
    marker = "<!-- generated -->"
    path.write_text(
        path.read_text().split(marker)[0] + marker + "\n\n" + "\n".join(lines) + "\n"
    )
    print(*lines, sep="\n")
    if data["errors"] or any(w["failed"] for w in data["workloads"].values()):
        raise SystemExit(1)


if __name__ == "__main__":
    report() if "--report" in sys.argv else run()
