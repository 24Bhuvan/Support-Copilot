"""Shared values for ingestion, retrieval, generation and tool proposals."""

from typing import Annotated, Literal, Self
from uuid import UUID

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    FiniteFloat,
    HttpUrl,
    StringConstraints,
    model_validator,
)

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Ref = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9][A-Za-z0-9_-]{0,127}$")]
Duration = Annotated[FiniteFloat, Field(ge=0)]
Stage = Literal[
    "total",
    "routing",
    "retrieval",
    "fusion",
    "reranking",
    "generation",
    "validation",
    "tools",
    "ingestion",
]
Vector = Annotated[tuple[FiniteFloat, ...], Field(min_length=384, max_length=384)]


class Contract(BaseModel):
    model_config = ConfigDict(
        extra="forbid", frozen=True, strict=True, hide_input_in_errors=True
    )


class Session(Contract):
    """Construct only after server-side authentication and session resolution."""

    session_id: UUID
    customer_id: Ref


class Lookup(Contract):
    tool: Literal["lookup_order"]
    order_id: Ref


class Ticket(Contract):
    tool: Literal["create_ticket"]
    summary: Text
    order_id: Ref | None = None


class Escalation(Contract):
    tool: Literal["escalate_to_human"]
    ticket_id: Ref
    reason: Text


Write = Annotated[Ticket | Escalation, Field(discriminator="tool")]
Proposal = Annotated[Lookup | Ticket | Escalation, Field(discriminator="tool")]


class Pending(Contract):
    action_id: UUID
    proposal: Write
    expires_at: AwareDatetime


class Source(Contract):
    url: HttpUrl
    revision: Ref
    licence: Text
    digest: Ref


class Section(Contract):
    source: Source
    heading: Text
    text: Text


class Chunk(Contract):
    chunk_id: Ref
    index_id: Ref
    section: Section
    start: Annotated[int, Field(ge=0)]
    end: int

    @model_validator(mode="after")
    def check_span(self) -> Self:
        if not self.start < self.end <= len(self.section.text):
            raise ValueError("Expected a nonempty span within the section")
        return self

    @property
    def passage(self) -> str:
        return self.section.text[self.start : self.end]


class Hit(Contract):
    chunk: Chunk
    score: FiniteFloat


class Claim(Contract):
    sentence: Text
    references: Annotated[tuple[Annotated[int, Field(gt=0)], ...], Field(min_length=1)]


class Draft(Contract):
    claims: Annotated[tuple[Claim, ...], Field(min_length=1)]


class Citation(Contract):
    number: Annotated[int, Field(gt=0)]
    chunk_id: Ref
    url: HttpUrl
    heading: Text
