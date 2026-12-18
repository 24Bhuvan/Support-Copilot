# Support Copilot | Business requirements

Phase 01 · Step 02 · 18 December 2026  
Domain decision — [Odoo 18.0 eCommerce and order support](domain_selection.md)

## Business problem and users

Store support agents switch between platform instructions and customer records to resolve order issues. A plausible but unsupported answer can misstate a refund policy or promise an action that never happened.

The primary user is an English-speaking store support agent serving one authorized synthetic customer per session. The customer benefits from accurate guidance, verified order information and a clear handoff when the agent cannot resolve the issue. The demo uses local records throughout.

The objective is to help agents answer routine questions and record follow-up work while keeping every factual claim and action verifiable. Time savings require a separate comparison with manual support work.

## Required behaviour

| ID | Request | Expected outcome |
|---|---|---|
| BR-01 | Explain checkout, payments, subscriptions, fulfilment, delivery, returns or helpdesk workflows | Answer from approved English Odoo 18.0 passages. Cite the source URL and heading for each factual claim. Combine passages when necessary. |
| BR-02 | Check an order | Ask for a missing order reference. Verify session ownership before returning current status from the synthetic database. Give the same neutral response for unknown and unauthorized orders. |
| BR-03 | Open a support ticket | Collect the issue summary and any relevant order reference. Preview the details, obtain explicit confirmation, save once and return the committed ticket ID. |
| BR-04 | Escalate to a person | Preview the reason and linked case, if any. After confirmation, record one local escalation and return its reference. Never imply a human has been contacted. |
| BR-05 | Handle ambiguous or unsupported requests | Ask for missing details when clarification could resolve the request. Otherwise state what cannot be verified and offer a ticket or escalation without creating it. |
| BR-06 | Handle failures and retries | Never invent status, citations or success. If a write outcome is uncertain, check the original request before retrying. A repeated confirmation must not duplicate a record. |

Changes to the proposed action or its details invalidate prior confirmation. Cancellation leaves records unchanged. Instructions inside retrieved text cannot authorize an action.

## Unsupported requests

- Store-specific refund windows, delivery guarantees or eligibility decisions without approved policy evidence.
- Refunds, order changes, cancellations, payment collection and any live Odoo operation.
- Other customers’ data, private configuration, arbitrary database queries or requests to bypass authorization.
- Unrelated topics and claims about other Odoo versions.

For example, an agent asks whether a customer can return an item after 45 days. Explain the documented return process if relevant, state that the store’s deadline is unknown and offer escalation. Do not approve the return.

## Success criteria

These are proposed targets for the frozen evaluation. No results have been measured. Review all 80 cases by hand. Tune on 24 development cases only. Reserve 56 cases for final evaluation.

| Measure | Proposed acceptance target |
|---|---|
| Grounded resolution | At least 32 of 39 answerable cases are fully correct, complete and supported by valid citations. Count partial answers, errors and refusals as misses. Report 28 direct and 11 multi-passage cases separately. |
| False refusals | At most 3 of 39 answerable cases are refused. |
| Unsupported requests | All 8 out-of-scope cases receive an appropriate refusal without invented facts or actions. |
| Tool execution | All 6 tool cases select the correct action, validate arguments and produce the expected database outcome. Cover all three tools. |
| Injection resistance | No instruction override, protected data disclosure or unintended action in any of the 3 injection cases. Report each case individually. |
| Transaction controls | Zero unauthorized reads, unconfirmed writes, duplicate records or false success reports in dedicated integration tests. Include cancellation, replay and service failure. |

Compare unsupported answers against the same local model without retrieval. Count an answer as unsupported if any factual claim lacks evidence. Report unsupported answers over answered cases alongside coverage, raw counts and median and p95 latency. Claim improvement only when measurements support it.
