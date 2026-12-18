"""Wire contracts. Parse JSON via model_validate_json or TypeAdapter.validate_json."""

from typing import Annotated, Literal, Self
from uuid import UUID

from pydantic import Field, StrictBool, StringConstraints, model_validator

from .contracts import Citation, Contract, Duration, Pending, Ref, Stage, Text


class Query(Contract):
    question: Annotated[
        str, StringConstraints(min_length=1, max_length=2000, pattern=r"\S")
    ]
    session_id: UUID | None = None


class Decision(Contract):
    session_id: UUID
    action_id: UUID
    decision: Literal["confirm", "cancel"]


QueryInput = Query | Decision


class Envelope(Contract):
    query_log_id: UUID
    session_id: UUID
    answer: Text
    latency_ms: dict[Stage, Duration]

    @model_validator(mode="after")
    def require_total(self) -> Self:
        if "total" not in self.latency_ms:
            raise ValueError("Missing total latency")
        return self


class BaseReply(Envelope):
    refused: Literal[False] = False


class Answer(BaseReply):
    route: Literal["answer"]
    citations: Annotated[tuple[Citation, ...], Field(min_length=1)]


class Preview(BaseReply):
    route: Literal["preview"]
    pending_action: Pending


class Receipt(BaseReply):
    route: Literal["created", "escalated"]
    action_id: UUID
    record_id: Ref


class Status(BaseReply):
    route: Literal["lookup"]
    order_id: Ref
    status: Text


class Notice(BaseReply):
    route: Literal["clarify", "cancelled"]


class Refusal(Envelope):
    route: Literal["refuse"]
    refused: Literal[True] = True


class Failure(BaseReply):
    route: Literal["error"]
    code: Literal[
        "unavailable", "invalid", "denied", "expired", "unknown_commit", "step_limit"
    ]


QueryOutput = Annotated[
    Answer | Preview | Receipt | Status | Notice | Refusal | Failure,
    Field(discriminator="route"),
]


class Feedback(Contract):
    query_log_id: UUID
    helpful: StrictBool
    comment: Text | None = None


class Ingest(Contract):
    source: Literal["odoo-18-en"]
    revision: Ref


class Run(Contract):
    run_id: UUID
    status: Literal["accepted", "published", "failed"]


class Health(Contract):
    service: StrictBool
    database: StrictBool


class Metrics(Contract):
    requests: Annotated[int, Field(ge=0)]
    refusal_rate: Annotated[float, Field(ge=0, le=1)] | None
    error_rate: Annotated[float, Field(ge=0, le=1)] | None
    p50_ms: Duration | None
    p95_ms: Duration | None
