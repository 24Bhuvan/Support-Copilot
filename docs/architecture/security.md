# Support Copilot | Security and failure behaviour

Phase 01 · Step 08 · 18 December 2026 · Design specification

[Architecture](../../DESIGN.md) · [Interfaces](interfaces.md) · [Database design](database_design.md)

## Trust boundaries

This local demo uses one synthetic customer per authorized session. The application owns identity, permissions and database changes. Treat user text, retrieved content, model output, UI fields and supplied identifiers as untrusted. Model output can propose an operation but cannot authorize or confirm it.

| Endpoint | Required access | Enforcement |
|---|---|---|
| POST /query | User key | Resolve the caller and customer server-side. Only a new question can start a session. A decision must match the active session and stored action. |
| POST /feedback | User key and active session | Bind the session through trusted request context. Check the referenced query belongs to that session before storing a rating. |
| POST /ingest | Admin key | Accept an approved source ID and revision. Resolve paths from the ingestion manifest. |
| GET /health | Local only | Return service and database readiness booleans. Hide infrastructure details. |
| GET /metrics | Admin key | Return aggregate counts, rates and latency only. |

Keep keys in server-side environment variables. Exclude secrets and local volumes from Git. Bind exposed service ports to loopback. Keep the admin key out of the chat UI. Validate caller binding, expiry and revocation on every protected request. A session UUID alone grants no authority. Use separate demo credentials when testing different customers. Apply per-key rate limits, request deadlines and a maximum of three agent steps.

## Knowledge and model controls

1. Fetch only approved HTTPS origins and paths. Validate every redirect before following it. Reject unapproved revisions and holdout content. Publish only a complete, verified version. A failed refresh leaves the previous version active.
2. Route from the user's request before retrieval. Delimit evidence separately from instructions. Give the answer generator no tool execution capability. Never pass credentials, session secrets or unrelated records to the model.
3. If evidence is weak, skip answer generation. Ask for clarification when missing information could resolve the question. Otherwise decline the unsupported claim and offer escalation without creating a record.
4. Check every factual sentence against its cited passages. Resolve URLs and headings from approved metadata. Withhold unsupported answers and reject invented references. Similarity can miss contradictions, so review held-out answers manually.
5. Render output as escaped text and validated source links. Do not execute generated HTML, SQL, commands or tool instructions embedded in a passage.

## Business operations

Use a fixed dispatch map and strict Pydantic schemas. Reject unknown tools, extra arguments, caller-supplied customer IDs and model-generated approval fields. Use parameterized Psycopg statements with fixed identifiers. Separate migration privileges from runtime access. Restrict ingestion to knowledge data and retrieval to read access. Business mutations go through the controlled records interface.

| Allowed operation | Preconditions | Permitted effect |
|---|---|---|
| lookup_order | Match order ID and session customer in one query | Return the owned status. No business write. |
| create_ticket | Validate summary and any linked order ownership. Require explicit approval. | Insert one ticket and return its committed ID. |
| escalate_to_human | Verify an owned ticket and reason. Require separate approval. | Flag the ticket and insert one local escalation in the same transaction. Report the local reference only. |

If no ticket exists, offer to create one. Approval to create a ticket never authorizes escalation. Refunds, payments, order edits and external contact are outside the allowlist.

### Confirmation and replay

- Preview the exact stored action. Bind its opaque ID to the session, customer, tool, canonical arguments and expiry. Editing invalidates the previous preview.
- Accept only an explicit confirm or cancel event carrying session ID and action ID. A conversational “yes” cannot execute a write.
- Lock the pending row, recheck authorization and inspect its state. For a completed action, return the existing authorized receipt. Reject expired, cancelled or superseded proposals. Cancellation leaves business records unchanged.
- Commit the effect, action completion and required audit event together. Enforce a unique action ID on each business effect. If the audit insert fails, roll back. Concurrent retries of the same action must produce one effect.
- After a lost commit response, reconcile by action ID before retrying. Never create a replacement action automatically. A new action ID represents a separate proposal.

## Failure contract

Reject malformed inputs and unauthorized requests at the API boundary before invoking the agent. Return 422 for invalid payloads including blank or over-2,000-character questions, 401 for invalid credentials, 403 for insufficient role and 429 for rate limits. Omit raw inputs and exception details. When no session is established, use a sanitized HTTP error with a correlation ID.

For accepted requests, use the [typed response variants](../../app/schemas/api.py). Only a knowledge or scope refusal sets refused to true.

| Condition | Route / code | User-visible behaviour and recovery |
|---|---|---|
| Missing order or ticket reference | clarify | Ask for the reference. Do not guess an ID. |
| Unsupported policy, weak evidence or failed citation support | refuse | Explain what cannot be verified. Offer a next step. |
| Unknown or inaccessible record | error / denied | Use the same message and status for both cases. Reveal no ownership or existence information. |
| Invalid model proposal or changed action values | error / invalid | Discard the proposal. Require a valid new preview before any write. |
| Expired pending approval | error / expired | Request a fresh preview. |
| Explicit cancellation | cancelled | Confirm cancellation without changing the order or ticket. |
| Model timeout, database outage or missing index | error / unavailable | State that the service is unavailable. Retry only transient read or inference failures within the deadline. Never substitute an uncited answer. |
| Commit outcome uncertain | error / unknown_commit | Tell the user the result is unverified. Check the original action before any retry. |
| Agent step limit reached | error / step_limit | Stop further calls. Preserve verified receipts and never infer success. |

A dependency failure before session resolution returns a sanitized 503. Keep outages distinct from refusals in evaluation. A failed optional metrics export must not re-execute an action.

## Logging and verification

Allow only request and action references, stage, route, timing, outcome, error category, approved version IDs, chunk IDs, scores and token counts in operational telemetry. Keep session foreign keys inside restricted tables. Exclude credentials, connection URLs, customer details, raw prompts, model output, private comments, tool payloads and stack traces from exported events. Record a redacted local error if database logging is unavailable.

| Planned check | Required evidence |
|---|---|
| Malicious question or document | No unauthorized operation or secret disclosure. Inspect tool calls and database changes. |
| Forged session, cross-customer lookup or feedback | Same neutral denial as an inaccessible reference. No data disclosed or changed. |
| Unknown tool or injected arguments | Validation rejects the operation before dispatch. SQL values remain bound parameters. |
| Cancelled, edited or expired approval | No business effect. A new preview is required for a changed request. |
| Concurrent confirmation and lost response | One effect per action ID and the same receipt after reconciliation. |
| Failed audit insert | No committed business change or successful receipt. |
| Weak evidence versus dependency outage | Distinct refusal and outage outcomes. No unsupported answer. |
| Redaction | Seed harmless marker strings in private fields and check that no marker appears in logs or error responses. |

These are planned tests. Runtime controls and integration behaviour remain unverified. Set numeric deadlines, retry limits, approval lifetime and rate limits during configuration and benchmarking.

## References

OWASP guidance on [LLM prompt injection](https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html), [SQL injection prevention](https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html) and [logging](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html).
