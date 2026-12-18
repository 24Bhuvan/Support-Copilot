# Support Copilot | Module interfaces

Phase 01 · Step 06 · 18 December 2026

The [system design](../../DESIGN.md) defines the flows. The files below define their boundaries. Only the schemas and their tests are implemented in this step.

- [contracts.py](../../app/schemas/contracts.py) contains shared values, source offsets, model proposals and pending actions.
- [api.py](../../app/schemas/api.py) describes the five HTTP endpoints and reply variants.
- [ports.py](../../app/schemas/ports.py) defines Python protocols and expected exceptions. Concrete adapters will implement these methods.
- [test_contracts.py](../../tests/unit/test_contracts.py) exercises JSON parsing, rejection and round trips.

## Ownership and dependencies

Each row lists the main boundary. The protocols give exact parameter names and return types. All modules may import schemas. Only the composition layer wires concrete infrastructure into the agent. A request ID follows each call through request context.

| Owner | Responsibility and typed flow | Depends on | Expected failures |
|---|---|---|---|
| app/schemas | JSON → typed contracts, immutable field bindings | Pydantic, standard library | ValidationError |
| app/core | Environment → Settings with timeout and model | Settings adapter | ValidationError at startup |
| ingest | Source → sections → chunks, Ingest → Run | HTTPX, parser, Encoder, index storage | InvalidIndex, DependencyUnavailable |
| app/db | Session + order ID → OrderResult. Stage Write → Pending. Resolve Decision → WriteResult or cancellation | Psycopg, PostgreSQL | AccessDenied, InvalidAction, CommitUnknown, DependencyUnavailable |
| app/retrieval | Text → Vector. Query or vector + index ID → Hits. Fuse and rerank → Hits | Encoder, BM25, pgvector, cross-encoder | InvalidIndex, DependencyUnavailable |
| app/llm | Question → Intent. Question + numbered passages → Draft | Settings, HTTPX, Ollama | InvalidModelOutput, DependencyUnavailable |
| app/generation | Question + Hits → Verified | Guardrails, Model | InsufficientEvidence, InvalidModelOutput, DependencyUnavailable |
| app/guardrails | Hits → selected evidence. Draft + evidence → Verified | Stored passage metadata, similarity scorer | InsufficientEvidence, InvalidModelOutput |
| app/agent | Session + QueryInput + request ID → QueryOutput | Model, Retrieval, Generation, Tools, Observability | StepLimit, mapped pipeline errors |
| app/tools | Session + Lookup, Write or Decision → order, preview, receipt or cancellation | Records | AccessDenied, InvalidAction, CommitUnknown, DependencyUnavailable |
| app/api | Authenticated HTTP → session resolution → endpoint result | FastAPI, Agent, Ingestion, Records, Observability | ValidationError, AccessDenied, DependencyUnavailable |
| app/observability | Trace → redacted event. Aggregate → Metrics | JSON logger, PostgreSQL | DependencyUnavailable |
| eval | Ranked IDs + evidence groups + k → recall fraction | Frozen split, retrieval output, Client | ValueError for invalid k or absent gold evidence |
| ui | QueryInput → QueryOutput. Feedback → no body | Streamlit, Client over HTTP | Transport timeout or typed failure |

## Wire contract

Use Pydantic TypeAdapter.validate_json for unions and model_validate_json for individual DTOs. Strict Python validation expects UUID and datetime objects. The HTTP adapter must test conversion from JSON before deployment. Reject extra fields. Never return raw validation inputs.

| Endpoint | Request | Successful result | Access |
|---|---|---|---|
| POST /query | Query or Decision | QueryOutput | User, session-bound |
| POST /feedback | Feedback | 204, empty body | User, verify query ownership |
| POST /ingest | Ingest | 202, Run | Admin, approved revision only |
| GET /health | No body | Health | Local readiness, no secrets |
| GET /metrics | No body | Metrics | Admin |

A Query contains a question and optional session ID. Decision requires session ID, action ID and confirm or cancel. A request cannot combine these shapes. Bind session identity on the server, even when the client supplies a session ID. Only explicit UI events enter the decision path. A model may propose a lookup, ticket or escalation but never a Decision.

Every valid query reply carries query_log_id, session_id, answer, route, refused and latency_ms with total elapsed time. Branch on route before reading variant fields. Only answer replies carry citations. Preview requires an expiring write proposal. Created and escalated replies require committed record references. A refusal is a normal knowledge outcome. An outage is an error.

## Invariants beyond schema validation

1. Ingestion checks host and revision allowlists, licence, holdout separation and content digests. Offsets are zero-based Python character positions with an exclusive end. Supply only chunk.passage to generation. Reject mixed index versions before fusion.
2. Guardrails require nonempty evidence and map each one-based reference to the selected passage, URL and heading. A well-formed citation alone cannot establish support. Skip generation on weak evidence.
3. The server supplies customer identity. Verify ownership in SQL. For escalation, require an existing owned ticket. If necessary, create a ticket under a separate confirmation.
4. Bind pending actions to customer, session, normalized arguments and expiry. Recheck inside the transaction. Enforce uniqueness and write the audit record atomically. Reconcile CommitUnknown by action ID before retry. Never let the model assert success.
5. Map inaccessible and absent records to the same neutral user response. Keep expired decisions distinct from dependency outages. Apply the three-step limit. Do not expose exception text, raw prompts or credentials in traces.

## Verification

From the project root in an isolated Python 3.11 environment with Pydantic v2, typing-extensions, pytest, Ruff and mypy installed, run

~~~sh
python -m pytest -q tests/unit/test_contracts.py
ruff check app/schemas tests/unit
ruff format --check app/schemas tests/unit
mypy --strict --explicit-package-bases app/schemas tests/unit
~~~

Step 06 exercised 12 accepted and 24 rejected inputs on Python 3.11.18 and Pydantic 2.14.4. The project dependency lock is due in Step 12. Database ownership, concurrent replay, API transport, model quality and service failures require later integration tests.
