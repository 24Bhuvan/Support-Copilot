import os
from pathlib import Path
from urllib.parse import unquote, urlsplit

import pytest
from pydantic import ValidationError

from app.core.config import Settings
from app.schemas.ports import Settings as SettingsPort
from scripts.init_env import initialize

pytestmark = pytest.mark.unit

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def local(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.chdir(tmp_path)
    for key in tuple(os.environ):
        if key.lower() in Settings.model_fields:
            monkeypatch.delenv(key)
    (tmp_path / ".env.example").write_bytes((ROOT / ".env.example").read_bytes())
    return tmp_path


def test_missing(local: Path) -> None:
    with pytest.raises(ValidationError) as exc:
        Settings()
    assert {e["loc"][0] for e in exc.value.errors()} == {
        "user_api_key",
        "admin_api_key",
        "postgres_password",
    }


def test_template_fails_closed(local: Path) -> None:
    (local / ".env").write_bytes((local / ".env.example").read_bytes())
    with pytest.raises(ValidationError):
        Settings()


def test_initialize_once(local: Path) -> None:
    assert initialize(local)
    before = (local / ".env").read_bytes()
    assert not initialize(local)
    assert before == (local / ".env").read_bytes()
    settings: SettingsPort = Settings()
    assert settings.model == "qwen2.5:3b" and settings.timeout_seconds == 120


def test_redaction_and_dsn(local: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    initialize(local)
    password = "a" * 32 + "@:/#%?"
    monkeypatch.setenv("POSTGRES_PASSWORD", password)
    settings = Settings()
    url = urlsplit(settings.database_url.get_secret_value())
    assert unquote(url.password or "") == password
    assert (url.hostname, url.port, url.path) == ("db", 5432, "/support_copilot")
    for secret in (
        settings.postgres_password,
        settings.admin_api_key,
        settings.user_api_key,
        settings.database_url,
    ):
        assert secret.get_secret_value() not in repr(
            settings
        ) + settings.model_dump_json() + str(settings.database_url)


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("POSTGRES_PORT", "0"),
        ("POSTGRES_PORT", "65536"),
        ("POSTGRES_HOST", "remote"),
        ("OLLAMA_BASE_URL", "https://example.org"),
        ("RANDOM_SEED", "-1"),
        ("TIMEOUT_SECONDS", "nan"),
        ("TIMEOUT_SECONDS", "0"),
        ("DB_CONNECT_TIMEOUT_SECONDS", "121"),
        ("MODEL", " "),
        ("LOG_LEVEL", "VERBOSE"),
        ("EMBEDDING_BATCH", "0"),
        ("RERANK_BATCH", "31"),
        ("APP_ENV", "production"),
        ("USER_API_KEY", "short"),
    ],
)
def test_invalid(
    local: Path, monkeypatch: pytest.MonkeyPatch, key: str, value: str
) -> None:
    initialize(local)
    monkeypatch.setenv(key, value)
    with pytest.raises(ValidationError):
        Settings()


def test_reused_credentials(local: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    initialize(local)
    secret = "f" * 64
    monkeypatch.setenv("ADMIN_API_KEY", secret)
    monkeypatch.setenv("USER_API_KEY", secret)
    with pytest.raises(ValidationError) as exc:
        Settings()
    assert secret not in str(exc.value)


def test_unknown_key(local: Path) -> None:
    initialize(local)
    with (local / ".env").open("a") as stream:
        stream.write("TYPO_KEY=123\n")
    with pytest.raises(ValidationError):
        Settings()
