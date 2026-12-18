# Support Copilot | System architecture

Phase 01 · Step 05 · 18 December 2026 · Design only

[Scope](docs/requirements/project_scope.md) · [Requirements](docs/requirements/business_requirements.md) · [Stack](docs/architecture/technology_stack.md)

## System boundaries

Run one modular Python application locally. Streamlit displays the conversation and action previews. FastAPI owns session checks, routing, retrieval and tool execution. PostgreSQL 16 with pgvector stores the knowledge base, synthetic records and audit history. Ollama serves the local language model. Embeddings and reranking run in Python. Only ingestion needs to fetch documentation.

Three pipelines share versioned data and trace identifiers. A failed refresh must leave the previous index usable. Answer generation has no business write access. An order lookup can run without a knowledge index.

| User request | Source of truth | Response |
|---|---|---|
| How does Odoo handle a return? | Approved Odoo 18.0 documentation | Cited procedure |
| Is this order shipped? | Owned synthetic order | Recorded status |
| Does this shop allow returns after 45 days? | No approved store policy | Explain the missing policy and offer help |
| Open a ticket about my order | Confirmed local transaction | Committed ticket reference |

## Request flow

~~~mermaid
flowchart TD
    UI[Streamlit] --> API[FastAPI validation and session check]
    API --> D{Explicit confirmation or cancellation?}
    D -->|Yes| P[Resolve pending action]
    D -->|No| R{Route user intent}
    R -->|Guidance| Q[Evidence and citation checks]
    R -->|Action| T[Validate tool and ownership]
    R -->|Unclear or unsupported| C[Clarify or decline]
    P --> O[Response and trace]
    T --> O
    Q --> O
    C --> O
~~~

Create a request ID at entry. Enforce API key scope, rate limits, deadlines and a nonblank query of at most 2,000 characters. Resolve the authorized synthetic customer from server-side session state. A supplied session ID alone grants no access. Classify intent before retrieving documents. If a mixed request leaves the intended action unclear, ask which task to handle first.

## 1. Knowledge ingestion

**Input** — An administrator selects an approved English Odoo 18.0 source revision.  
**Output** — A published index manifest and a reconciliation report.

1. Fetch allowlisted paths only. Validate redirect destinations. Record URL, revision, retrieval date, licence and content hash. Keep held-out pages outside the indexing input.
2. Extract headings, anchors, paragraphs, tables and code. Remove navigation and repeated content. Check duplicates against the holdout set. Quarantine conflicts and log failed paths.
3. Split by section and token count. Preserve stable source offsets and chunk IDs. Start at 400 tokens with 50 overlap. Build independent 256, 400 and 600 token variants for evaluation.
4. Generate normalized BGE embeddings. Verify 384 dimensions. Pool and normalize subwindows for overlength inputs. Build pgvector cosine search and a BM25 artifact with the same chunk IDs. Keep PostgreSQL full-text search separate for diagnostics.
5. Stage each version. Verify source links, complete vector coverage, matching BM25 IDs, zero holdout overlap and 150–400 distinct usable pages. Publish the active manifest pointer in one database transaction only after the immutable artifacts are readable. Pin one version per query.

Record fetched, excluded, duplicate, failed and published counts. Reimporting unchanged content must preserve IDs and row counts. Reject incomplete builds, retain the last good version and return an availability error if none exists.

## 2. Question answering

**Input** — A documentation question and one index version.  
**Output** — A verified answer with clickable section citations, a clarification, a refusal or a service error.

~~~mermaid
flowchart TD
    Q[Question] --> B[BM25]
    Q --> V[pgvector cosine search]
    B --> F[Reciprocal rank fusion]
    V --> F
    F --> R[Cross-encoder reranking]
    R --> E{Enough evidence?}
    E -->|No| W[Decline and offer help]
    E -->|Yes| G[Generate with numbered passages]
    G --> C{Citations supported?}
    C -->|No| W
    C -->|Yes| A[Answer with section links]
~~~

- Start with 30 unique hits per retriever. Sum 1 / (60 + rank) across lists using one-based ranks. Break ties by stable chunk ID. Rerank 20 candidates and initially supply five passages.
- If the evidence threshold fails, skip answer generation. Treat retrieved text as untrusted evidence. It cannot change permissions or trigger a tool.
- Require a passage reference for each factual sentence. Reject missing, unknown or mismatched citations. Resolve URLs and headings from stored metadata. Similarity checks can miss contradictions, so audit claims manually during evaluation.
- An unavailable index, failed retrieval branch or model timeout produces a service error. Do not silently substitute a model-only answer or count an outage as a knowledge refusal.

These settings are starting values. Compare BM25, vector, hybrid and reranked hybrid on the 24 development cases. Tune evidence checks and context size there. Reserve the 56 held-out cases for the frozen configuration.

## 3. Controlled tool execution

**Input** — User intent, validated arguments and an authorized session.  
**Output** — An owned order status, action preview, confirmed receipt, cancellation or controlled error.

The model can propose one allowlisted operation. Application code validates its schema, rejects extra fields, supplies trusted identity and checks ownership with parameterized SQL. Ask for missing references. Stop after at most three agent steps per request. A confirmation arrives as a separate explicit UI event.

| Tool | Required checks | Effect |
|---|---|---|
| lookup_order | Match order ID and session customer in one query | Return status only. Use the same response for absent and inaccessible orders. |
| create_ticket | Check summary and ownership of any linked order | After approval, insert one ticket and return its ID. |
| escalate_to_human | Check ticket ownership and reason | After approval, flag the ticket and insert the escalation atomically. Return the local reference. No person is contacted. |

**Escalation decision.** Follow the blueprint’s ticket-based contract. A user can request escalation without a ticket. Ask for a ticket ID or offer to create one first. Ticket creation and escalation each require separate approval.

~~~mermaid
flowchart TD
    V[Validated write] --> P[Preview and store pending action]
    P --> D{User decision}
    D -->|Cancel or expire| X[Close without business write]
    D -->|Edit| N[Invalidate and preview again]
    N --> P
    D -->|Confirm| L[Lock and recheck action]
    L --> S{Already committed?}
    S -->|Yes| R[Return stored receipt]
    S -->|No and valid| T[Commit effect and audit together]
    T --> R
~~~

Bind an opaque action ID to the session, customer, tool, canonical arguments and expiry. On confirmation, lock the pending row and recheck session binding and ownership. Reject changed, cancelled or expired pending actions. Enforce a unique action ID on the business effect. Store the receipt, audit entry and consumed state in the same transaction. If commit status is unknown, reconcile by action ID before retrying. Never infer success from model text.

## Operations and failure handling

| Pipeline | Record | Recovery |
|---|---|---|
| Ingestion | Run ID, source revision, counts, index version, stage durations | Retry transient fetch failures within limits. Preserve the previous index. |
| Answers | Request ID, route, index version, chunk IDs, scores, model and prompt versions, token counts, citation outcome | Bound model retries by the request deadline. Withhold failed citations. |
| Tools | Request ID, opaque action ID, tool, authorization outcome, confirmation state, transaction outcome | Roll back on failure. If audit persistence fails, abort the write. Reconcile uncertain commits. |

Emit structured JSON events and store request summaries in PostgreSQL. Measure total elapsed time from API entry through response preparation and time each stage separately. Exclude raw questions, private summaries, secrets, session credentials and customer details. If telemetry storage fails, emit a redacted local error. Preserve mandatory transactional audit checks.

Expose POST /query for requests and explicit action decisions, POST /feedback for a session-owned query, admin-only POST /ingest, GET /health for service readiness and restricted GET /metrics for aggregate counts, refusals, failures and latency percentiles.

## Architecture checks planned

- Repeat an import, interrupt a refresh and verify that concurrent queries use one complete index version.
- Test a weak match, a fabricated citation and a document instructing the model to create a ticket. Verify the generation call count and database state.
- Test cross-customer access, cancellation, expiry, changed arguments, simultaneous confirmations and a lost commit response. Compare rows before and after each test.
- Trace one answer, refusal, action and outage end to end. Verify that logs contain no sensitive inputs and that outages are counted separately.

These checks are planned acceptance tests. No runtime or benchmark result is claimed.
