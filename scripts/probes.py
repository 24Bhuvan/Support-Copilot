"""Synthetic Ollama checks shared by tests and measurements."""

from time import perf_counter
from typing import Any

import httpx

from app.core.config import Settings
from app.core.models import DIGEST, OPTIONS
from app.schemas.contracts import Lookup

PROMPTS = {
    "support": "In one short sentence, explain what an order tracking number is.",
    "structured": "Where is my order ORD-123? Return the correct tool and exact order_id as JSON.",
}


def metadata(client: httpx.Client, model: str) -> dict[str, Any]:
    for item in client.get("/api/tags").raise_for_status().json()["models"]:
        if item["name"] == model and item["digest"] == DIGEST:
            return dict(item)
    raise ValueError("Pinned Ollama artifact missing")


def generate(client: httpx.Client, settings: Settings, mode: str) -> dict[str, float]:
    body: dict[str, Any] = dict(
        model=settings.model,
        prompt=PROMPTS[mode],
        stream=False,
        options={**OPTIONS, "seed": settings.random_seed},
    )
    if mode == "structured":
        body["format"] = Lookup.model_json_schema()
    start = perf_counter()
    result = client.post("/api/generate", json=body).raise_for_status().json()
    elapsed = perf_counter() - start
    if not result["done"] or not result["response"].strip():
        raise ValueError("Incomplete generation")
    if (
        mode == "structured"
        and Lookup.model_validate_json(result["response"]).order_id != "ORD-123"
    ):
        raise ValueError("Wrong order")
    times = {
        key + "_s": result[key] / 1e9
        for key in (
            "load_duration",
            "prompt_eval_duration",
            "eval_duration",
            "total_duration",
        )
    }
    return dict(
        times,
        seconds=elapsed,
        prompt_tokens=result["prompt_eval_count"],
        tokens=result["eval_count"],
        tokens_s=result["eval_count"] / times["eval_duration_s"],
    )
