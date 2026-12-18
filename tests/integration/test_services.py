import httpx
import psycopg
import pytest

from app.core.config import Settings
from app.core.models import ENCODER, LLM, RERANKER
from scripts.probes import generate, metadata

pytestmark = pytest.mark.integration


@pytest.fixture
def settings() -> Settings:
    return Settings()


@pytest.mark.database
def test_database(settings: Settings) -> None:
    with psycopg.connect(
        settings.database_url.get_secret_value(),
        connect_timeout=settings.db_connect_timeout_seconds,
    ) as db:
        assert db.info.server_version // 10000 == 16
        assert db.execute(
            "SELECT extversion FROM pg_extension WHERE extname='vector'"
        ).fetchone() == ("1.0.0",)
        assert db.execute(
            "SELECT vector_dims(array_fill(0.0::real, ARRAY[384])::vector(384))"
        ).fetchone() == (384,)


@pytest.mark.model
@pytest.mark.slow
@pytest.mark.parametrize("mode", ["support", "structured"])
def test_ollama(settings: Settings, mode: str) -> None:
    with httpx.Client(
        base_url=settings.ollama_base_url,
        timeout=settings.timeout_seconds,
        trust_env=False,
    ) as client:
        assert settings.model == LLM
        assert (
            client.get("/api/version").raise_for_status().json()["version"] == "0.40.24"
        )
        assert (
            metadata(client, settings.model)["details"]["quantization_level"]
            == "Q4_K_M"
        )
        assert generate(client, settings, mode)["tokens"] > 0


@pytest.mark.model
@pytest.mark.database
@pytest.mark.slow
def test_model_reconciliation(settings: Settings) -> None:
    from scripts.verify_models import verify

    assert (settings.embedding_model, settings.reranker_model) == (ENCODER, RERANKER)
    verify(save=False)
