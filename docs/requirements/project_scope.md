# Support Copilot | Project scope

**Phase 01 · Step 03 · Frozen for the first release · 18 December 2026**

[Domain selection](domain_selection.md) · [Business requirements](business_requirements.md)

## Product boundary

Build a ₹0 local assistant for an English-speaking support agent working with one authorized synthetic customer per session. Use Odoo 18.0 documentation for platform guidance and local PostgreSQL records for customer-specific facts. The assistant may explain how a refund works. It cannot decide eligibility or issue a refund.

## Included work

| Area | First-release deliverable |
|---|---|
| Documentation ingestion | Collect 150–400 usable English pages after filtering. Record revision, attribution, licence, URL and heading. Clean, deduplicate, chunk and embed the content. Keep held-out material outside the index. |
| Retrieval | Combine keyword and vector search, fuse rankings and apply a cross-encoder reranker. Compare keyword, vector, hybrid and reranked hybrid retrieval. |
| Answer generation | Use a local model. Check evidence before generation and validate citations against retrieved passages. Ask for missing details or decline unsupported claims. |
| Controlled actions | Expose only the three actions below. Use typed arguments, trusted session identity and application-level ownership checks. Limit the agent loop to three steps. |
| User experience | Provide a FastAPI service and Streamlit chat interface with visible citations, action previews, confirmation, cancellation and clear failure messages. |
| Observability | Trace routing, retrieved passage IDs, timings, tool outcomes and errors by request ID. Exclude secrets, raw customer details and sensitive free text. |
| Evaluation | Review 80 cases by hand. Use 24 for development and reserve 56 for final testing. Compare against the same model without retrieval. Report answer quality, refusals, injection cases, tool effects and latency. |
| Reproduction | Provide locked dependencies, Docker Compose, synthetic seed and reset scripts, automated tests, lightweight GitHub Actions CI, setup instructions and a local demo. |

## Permitted actions

| Action | Authorization and effect |
|---|---|
| Look up an order | Verify ownership before returning status. Read only. Give the same response for unknown and unauthorized orders. |
| Create a ticket | Preview the issue and any linked order. After explicit confirmation, create one local ticket and return the committed ID. |
| Escalate to a human | Preview the reason and any linked case. After explicit confirmation, record one local escalation. State that no person has been contacted. |

Bind each confirmation to the session, proposed values and expiry. Cancel it if the values change. Repeated confirmation must never create duplicate records. Report success only after verifying the database outcome.

## Excluded work

- Paid APIs, paid keys and cloud application infrastructure, including AWS, GCP and Azure. GitHub is limited to repository hosting and CI within the free allowance.
- Real customer data, live Odoo access, external messaging and staffed handoffs.
- Refunds, cancellations, payment collection, order edits, arbitrary SQL and any other business action outside the three listed above.
- Store-specific policy decisions, other platform versions and multilingual support.
- Multi-tenant authentication, model fine-tuning, voice support and Kubernetes.

## Verification boundary

The scope defines planned work. The [business requirements](business_requirements.md) contain proposed evaluation targets. Record actual results separately. Finalize model settings after hardware benchmarking and retrieval settings after development evaluation.
