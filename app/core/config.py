"""Validated settings for local development. Read secrets only at startup."""

from typing import Annotated, Literal, Self
from urllib.parse import quote

from pydantic import (
    Field,
    SecretStr,
    StringConstraints,
    field_validator,
    model_validator,
)
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.core.models import ENCODER, LLM, RERANKER

Identifier = Annotated[str, StringConstraints(pattern=r"^[a-z_][a-z0-9_]{0,62}$")]
ModelName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8-sig",
        extra="forbid",
        frozen=True,
        hide_input_in_errors=True,
        allow_inf_nan=False,
    )
    app_env: Literal["development", "test"] = "development"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    postgres_host: Literal["db", "localhost", "127.0.0.1"] = "db"
    postgres_port: int = Field(default=5432, ge=1, le=65535)
    postgres_db: Identifier = "support_copilot"
    postgres_user: Identifier = "copilot"
    postgres_password: SecretStr = Field(repr=False, exclude=True)
    user_api_key: SecretStr = Field(repr=False, exclude=True)
    admin_api_key: SecretStr = Field(repr=False, exclude=True)
    ollama_base_url: Literal[
        "http://ollama:11434", "http://localhost:11434", "http://127.0.0.1:11434"
    ] = "http://ollama:11434"
    model: ModelName = LLM
    embedding_model: ModelName = ENCODER
    reranker_model: ModelName = RERANKER
    embedding_batch: int = Field(default=32, ge=1, le=32)
    rerank_batch: int = Field(default=20, ge=1, le=30)
    retrieval_candidates: int = Field(default=30, ge=1)
    rerank_candidates: int = Field(default=20, ge=1)

    @field_validator("reranker_model")
    @classmethod
    def canonical_name(cls, value: str) -> str:
        # Accept the spelling in existing generated development environments.
        return RERANKER if value == "cross-encoder/ms-marco-MiniLM-L-6-v2" else value

    timeout_seconds: float = Field(default=120, gt=0)
    db_connect_timeout_seconds: int = Field(default=10, gt=0)
    random_seed: int = Field(default=42, ge=0, le=2**32 - 1)

    @field_validator("postgres_password", "user_api_key", "admin_api_key")
    @classmethod
    def check_secret(cls, secret: SecretStr) -> SecretStr:
        value = secret.get_secret_value()
        if len(value) < 32 or any(c.isspace() for c in value):
            raise ValueError("Use at least 32 characters without whitespace")
        return secret

    @model_validator(mode="after")
    def validate_settings(self) -> Self:
        if len({self.user_api_key, self.admin_api_key, self.postgres_password}) != 3:
            raise ValueError("Each credential must be distinct")
        if self.db_connect_timeout_seconds > self.timeout_seconds:
            raise ValueError("Database timeout exceeds request deadline")
        return self

    @property
    def database_url(self) -> SecretStr:
        password = quote(self.postgres_password.get_secret_value(), safe="")
        return SecretStr(
            f"postgresql://{self.postgres_user}:{password}@"
            f"{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )
