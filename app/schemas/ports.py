"""Typed module boundaries. Implementations belong to their owning modules."""

from typing import Literal, Protocol
from uuid import UUID

from .api import (
    Decision,
    Feedback,
    Health,
    Ingest,
    Metrics,
    QueryInput,
    QueryOutput,
    Run,
)
from .contracts import (
    Chunk,
    Citation,
    Contract,
    Draft,
    Duration,
    Hit,
    Lookup,
    Pending,
    Proposal,
    Ref,
    Section,
    Session,
    Source,
    Stage,
    Text,
    Vector,
    Write,
)


class PipelineError(Exception):
    """Base for expected failures. Keep details out of client responses."""


class DependencyUnavailable(PipelineError): ...


class InvalidIndex(PipelineError): ...


class InsufficientEvidence(PipelineError): ...


class InvalidModelOutput(PipelineError): ...


class AccessDenied(PipelineError): ...


class InvalidAction(PipelineError): ...


class CommitUnknown(PipelineError): ...


class StepLimit(PipelineError): ...


class Settings(Protocol):
    @property
    def timeout_seconds(self) -> float: ...
    @property
    def model(self) -> str: ...


class Ingestion(Protocol):
    def extract(self, source: Source) -> tuple[Section, ...]: ...
    def split(
        self, section: Section, index_id: str, tokens: int
    ) -> tuple[Chunk, ...]: ...
    def refresh(self, request: Ingest) -> Run: ...


class Encoder(Protocol):
    def embed(self, text: str) -> Vector: ...


Hits = tuple[Hit, ...]


class Retrieval(Protocol):
    def keyword(self, query: str, index_id: str, limit: int) -> Hits: ...
    def semantic(self, vector: Vector, index_id: str, limit: int) -> Hits: ...
    def fuse(self, keyword: Hits, semantic: Hits, k: int) -> Hits: ...
    def rerank(self, query: str, hits: Hits, limit: int) -> Hits: ...


Intent = Literal["guidance", "clarify", "refuse"] | Proposal


class Model(Protocol):
    def classify(self, question: str) -> Intent: ...
    def draft(self, question: str, passages: tuple[str, ...]) -> Draft: ...


class Verified(Contract):
    answer: Text
    citations: tuple[Citation, ...]


class Guardrails(Protocol):
    def select(self, hits: Hits) -> Hits: ...
    def verify(self, draft: Draft, evidence: Hits) -> Verified: ...


class Generation(Protocol):
    def answer(self, question: str, hits: Hits) -> Verified: ...


class OrderResult(Contract):
    order_id: Ref
    status: Text


class WriteResult(Contract):
    action_id: UUID
    tool: Literal["create_ticket", "escalate_to_human"]
    record_id: Ref


class Records(Protocol):
    def lookup_owned(self, session: Session, order_id: str) -> OrderResult: ...
    def stage(self, session: Session, proposal: Write) -> Pending: ...
    def resolve_atomic(
        self, session: Session, event: Decision
    ) -> WriteResult | Literal["cancelled"]: ...


class Tools(Protocol):
    def lookup(self, session: Session, request: Lookup) -> OrderResult: ...
    def preview(self, session: Session, request: Write) -> Pending: ...
    def decide(
        self, session: Session, event: Decision
    ) -> WriteResult | Literal["cancelled"]: ...


class Agent(Protocol):
    def run(
        self, session: Session, request: QueryInput, request_id: UUID
    ) -> QueryOutput: ...


class Trace(Contract):
    request_id: UUID
    stage: Stage
    elapsed_ms: Duration
    outcome: Literal["ok", "error", "denied", "refused", "pending", "cancelled"]
    chunk_ids: tuple[Ref, ...] = ()
    action_id: UUID | None = None


class Observability(Protocol):
    def record(self, event: Trace) -> None: ...
    def metrics(self) -> Metrics: ...


class Client(Protocol):
    def query(self, request: QueryInput) -> QueryOutput: ...
    def feedback(self, request: Feedback) -> None: ...
    def health(self) -> Health: ...


class AdminClient(Protocol):
    def ingest(self, request: Ingest) -> Run: ...
    def metrics(self) -> Metrics: ...


class Evaluation(Protocol):
    def recall(
        self, ranked_ids: tuple[str, ...], groups: tuple[frozenset[str], ...], k: int
    ) -> float: ...
