# Support Copilot | Preliminary database design

Phase 01 · Step 07 · 18 December 2026  
PostgreSQL 16 with pgvector · Design only

[System design](../../DESIGN.md) · [Module interfaces](interfaces.md) · [Technology stack](technology_stack.md)

## Design decisions

Keep the nine planned tables and add four supporting tables. The application needs to pin a searchable version, resolve a trusted session, remember a write between requests and trace cited passages. Each has a different lifetime.

Use UUIDs for session, request, action and ingestion run IDs. Use stable text references for customer, order, ticket, escalation, index and chunk IDs to match the Python contracts. Use timestamptz for all times, UTC at the API boundary. Keys and required fields are non-null unless marked optional. Use parameterized SQL throughout.

## 1. Knowledge and retrieval

| Table | One row represents | Primary key | Foreign keys and rules |
|---|---|---|---|
| documents | One immutable English source page at a revision | document_id UUID | Unique (canonical_url, revision). Store source digest, licence, attribution and fetch time. |
| index_versions | One complete retrieval build for one chunk configuration | index_id text | Store run_id, corpus revision, chunk size, overlap, embedding revision, BM25 artifact digest, state and active flag. One run may build multiple variants. |
| chunks | One passage in one index version | (index_id, chunk_id) | index_id → index_versions, document_id → documents. Store heading, anchor, text, start and end offsets, vector(384) and generated English tsvector. |
| query_evidence | One retrieved passage for one request, across all ranking stages | (query_log_id, index_id, chunk_id) | (query_log_id, index_id) → query_logs and (index_id, chunk_id) → chunks. Store nullable keyword, vector, fused and reranked ranks, scores and citation number. |

Offsets are zero-based section character positions with an exclusive end. Require 0 ≤ start_offset < end_offset. Generate stable chunk IDs from source identity, section, span and configuration. Exclude holdout material before indexing. Reuse identical builds by a unique manifest digest. Validate the source revision and BM25 ID mapping before publication.

Use a unique partial index on the active flag where active is true. Only a published build may be active. Switch the old and new flags in one transaction after checking the immutable BM25 artifact. Pin the selected index ID for the entire request. Retain historical chunks referenced by evidence. If no index is active, report a service outage for guidance requests.

## 2. Synthetic records and confirmations

| Table | One row represents | Primary key | Foreign keys and rules |
|---|---|---|---|
| customers | One synthetic customer | customer_id text | Synthetic fixtures only. |
| sessions | One server-issued customer context | session_id UUID | customer_id → customers. Store caller binding, expiry and revocation time. Unique (session_id, customer_id). |
| orders | One synthetic order | order_id text | customer_id → customers. Unique (customer_id, order_id). Store status and update time. |
| pending_actions | One proposed write, retained through its final state | action_id UUID | (session_id, customer_id) → sessions. Store tool, canonical arguments, expiry, state and completion time. Unique (customer_id, action_id). |
| tickets | One support case | ticket_id text | customer_id → customers. Optional (customer_id, order_id) → orders. Optional (customer_id, action_id) → pending_actions. Unique (customer_id, ticket_id) and unique action_id. Store summary, status and creation time. |
| escalations | One recorded local handoff | escalation_id text | (customer_id, ticket_id) → tickets and (customer_id, action_id) → pending_actions. Unique action_id. Store reason and creation time. |

Only seeded tickets may lack an action ID. Require one for every application-created ticket. Enforce matching tool and payload in the controlled write path. A ticket can exist without an order. Escalation always references an owned ticket. Set the ticket escalation flag in the same transaction as the escalation insert. No external message is sent.

~~~mermaid
erDiagram
    customers ||--o{ sessions : authorizes
    customers ||--o{ orders : owns
    customers ||--o{ tickets : owns
    sessions ||--o{ pending_actions : binds
    orders o|--o{ tickets : concerns
    pending_actions o|--o| tickets : creates
    pending_actions ||--o| escalations : records
    tickets ||--o{ escalations : receives
~~~

### Confirmation transaction

1. Resolve the caller and active session server-side. Scope order lookups by both customer ID and order ID. Give absent and inaccessible orders the same response.
2. Validate a proposed write, save its immutable arguments under an opaque action ID and show the preview. Editing cancels the original proposal and requires a fresh preview.
3. On a decision, lock the matching action row with SELECT FOR UPDATE inside a transaction. Recheck the session binding and ownership. For a completed action, return the existing authorized record ID by action ID without applying the effect again.
4. Reject expired or cancelled proposals. A cancellation changes only the proposal state and audit trail. For a confirmation, execute exactly the stored tool using the stored arguments. Never accept replacement arguments from the decision request.
5. Insert the business row, update the action state and insert the successful tool audit event atomically. Roll back together on failure. Reconcile an uncertain commit by action ID before retrying. The uniqueness constraints handle repeat use of the same action ID. A new proposal is a separate request.

## 3. Tracing and feedback

| Table | One row represents | Primary key | Foreign keys and rules |
|---|---|---|---|
| query_logs | One authenticated query or decision request | query_log_id UUID | session_id → sessions. Optional index_id → index_versions. Unique (query_log_id, index_id) supports the evidence FK. Record route, outcome, refusal flag, model and prompt versions, token counts, stage durations and total milliseconds. |
| tool_logs | One attempted tool operation or decision | tool_log_id UUID | query_log_id → query_logs. Optional action_id → pending_actions. Record tool, authorization result, outcome, error code and elapsed time. Multiple attempts can share an action ID. |
| feedback | One current rating for a request | query_log_id UUID | Primary key also references query_logs. Store helpful boolean, optional private comment and update time. Verify session ownership before inserting or updating. |

Create the request row before writing dependent records. Finalize latency and outcome after processing. Keep the same request ID across traces. Restrict stored session references to internal joins. Omit raw prompts, summaries, comments, credentials and action arguments from telemetry. Restrict private fields to operational tables. Use structured local error events during a database outage. Fail closed when a write cannot be audited.

~~~mermaid
erDiagram
    documents ||--o{ chunks : supplies
    index_versions ||--o{ chunks : groups
    index_versions o|--o{ query_logs : serves
    sessions ||--o{ query_logs : initiates
    query_logs ||--o{ query_evidence : traces
    chunks ||--o{ query_evidence : supports
    query_logs ||--o{ tool_logs : records
    query_logs ||--o| feedback : receives
~~~

## 4. Index strategy

Primary and unique keys supply their own indexes. Add the following indexes for specific access patterns and verify plans with EXPLAIN (ANALYZE, BUFFERS) on representative synthetic data.

| Access pattern | Proposed index or strategy |
|---|---|
| Source refresh and lookup | B-tree on chunks(document_id). Use the existing chunks primary key for version-scoped IDs. |
| Semantic retrieval | Start with exact cosine search filtered by index_id. Benchmark HNSW using vector_cosine_ops per evaluated build. Check filtered result counts, recall against exact search, build time, memory and p95 latency. |
| Keyword lookup | GIN on chunks.search_vector for SQL text diagnostics. Keep the BM25 benchmark artifact versioned separately. |
| Reconstruct citations | Unique (query_log_id, citation_number) where citation_number is present. Require positive ranks and citation numbers. |
| Session and action cleanup | B-tree on sessions(expires_at) and pending_actions(expires_at) for pending rows only. |
| Customer case history | B-tree on tickets(customer_id, created_at DESC) and escalations(customer_id, ticket_id, created_at DESC). |
| Monitoring and audit | B-tree on query_logs(created_at), query_logs(session_id, created_at DESC), tool_logs(query_log_id) and tool_logs(action_id) for non-null actions. |

Restrict deletion of referenced business records, published evidence and audit history. Reset synthetic fixtures only in isolated test databases. Do not index private free text.

## 5. Verification still required

- Apply migrations on fresh PostgreSQL 16 with pgvector. Verify keys, vector width and generated text search columns.
- Reject cross-customer order links and ticket escalations, orphan evidence and evidence from a different index version.
- Replay two concurrent confirmations. Expect one business effect and the same receipt. Force audit failure and verify rollback.
- Test cancelled, edited and expired proposals. Verify separate approvals for ticket creation and escalation.
- Reimport unchanged content and interrupt a refresh. Confirm stable counts and that the old index remains usable.
- Verify one current feedback row per query, session ownership and redaction of logs.

No migrations, live database tests or performance measurements were executed in this design step.
