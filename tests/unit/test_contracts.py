import json
from uuid import uuid4

import pytest
from pydantic import TypeAdapter, ValidationError
from typing_extensions import TypeForm

from app.schemas.api import Feedback, Ingest, QueryInput, QueryOutput
from app.schemas.contracts import Chunk, Pending, Proposal, Vector
from app.schemas.ports import Trace

pytestmark = pytest.mark.unit

sid = str(uuid4())
aid = str(uuid4())
decision = {"session_id": sid, "action_id": aid, "decision": "confirm"}
base = {
    "query_log_id": aid,
    "session_id": sid,
    "answer": "OK",
    "latency_ms": {"total": 1},
}
ticket = {"tool": "create_ticket", "summary": "Missing package"}
order = {"tool": "lookup_order", "order_id": "ORD-5"}
escalate = {"tool": "escalate_to_human", "ticket_id": "T-10", "reason": "Needs review"}
pending = {"action_id": aid, "proposal": ticket, "expires_at": "2030-01-01T00:00:00Z"}
citation = {
    "number": 1,
    "chunk_id": "p1",
    "heading": "Orders",
    "url": "https://www.odoo.com/",
}
chunk = {
    "index_id": "v1",
    "chunk_id": "p1",
    "section": {
        "source": {
            "url": citation["url"],
            "revision": "abc",
            "licence": "CC BY-SA",
            "digest": "abc",
        },
        "heading": "Orders",
        "text": "abc",
    },
    "start": 0,
    "end": 3,
}


@pytest.mark.parametrize(
    "schema,value",
    [
        (QueryInput, {"question": "a" * 2000}),
        (QueryInput, decision),
        (QueryInput, decision | {"decision": "cancel"}),
        (Proposal, ticket),
        (Proposal, order),
        (Proposal, escalate),
        (Pending, pending),
        (QueryOutput, base | {"route": "answer", "citations": [citation]}),
        (QueryOutput, base | {"route": "preview", "pending_action": pending}),
        (QueryOutput, base | {"route": "refuse"}),
        (Vector, [0.1] * 384),
        (Chunk, chunk),
    ],
)
def test_accept(schema: TypeForm[object], value: object) -> None:
    adapter: TypeAdapter[object] = TypeAdapter(schema)
    parsed = adapter.validate_json(json.dumps(value))
    assert adapter.validate_json(adapter.dump_json(parsed)) == parsed


@pytest.mark.parametrize(
    "schema,value",
    [
        (QueryInput, {"question": "   "}),
        (QueryInput, {"question": "a" * 2001}),
        (QueryInput, {"question": "hello", "customer_id": "X"}),
        (QueryInput, decision | ticket),
        (QueryInput, decision | {"question": "replace"}),
        (QueryInput, decision | {"decision": True}),
        (QueryInput, {"decision": "confirm"}),
        (Proposal, ticket | {"customer_id": "X"}),
        (Proposal, ticket | {"confirmed": True}),
        (Proposal, decision),
        (Proposal, {"tool": "refund"}),
        (Proposal, order | {"order_id": " "}),
        (Proposal, {"tool": "escalate_to_human", "reason": "Missing ticket"}),
        (Pending, pending | {"proposal": order}),
        (Pending, pending | {"expires_at": "2030-01-01T00:00:00"}),
        (QueryOutput, base | {"route": "answer", "citations": []}),
        (QueryOutput, base | {"route": "created"}),
        (QueryOutput, base | {"route": "refuse", "refused": False}),
        (QueryOutput, base | {"route": "refuse", "latency_ms": {}}),
        (
            Trace,
            {
                "request_id": aid,
                "stage": "tools",
                "elapsed_ms": 1,
                "outcome": "ok",
                "question": "private",
            },
        ),
        (Ingest, {"source": "https://example.org", "revision": "abc"}),
        (Feedback, {"query_log_id": aid, "helpful": "yes"}),
        (Vector, [0.1] * 383),
        (Chunk, chunk | {"end": 4}),
    ],
)
def test_reject(schema: TypeForm[object], value: object) -> None:
    with pytest.raises(ValidationError):
        TypeAdapter(schema).validate_json(json.dumps(value))
