# Support Copilot | Domain selection

**Phase 01 · Step 01 · 18 December 2026**

Choose **Odoo 18.0 eCommerce and order support**. A store support agent works within one authorized synthetic customer session. Use English documentation only. The local demo needs no live Odoo account.

## Sources and boundaries

| Request | Source and behaviour |
|---|---|
| How do returns work? | Cite [order handling](https://www.odoo.com/documentation/18.0/applications/websites/ecommerce/order_handling.html) or [after-sales guidance](https://www.odoo.com/documentation/18.0/applications/services/helpdesk/advanced/after_sales.html). Decline unsupported store policy claims. |
| Where is my order? | Verify ownership and read current status from synthetic PostgreSQL records. |
| Open a ticket | Confirm details before an idempotent local insert. [Helpdesk](https://www.odoo.com/documentation/18.0/applications/services/helpdesk.html) supplies workflow context. |
| Escalate | Confirm before recording a local escalation. Never claim a person was contacted. |

No refunds, cancellations or live Odoo writes.

## Documentation volume

The [official snapshot](https://github.com/odoo/documentation/tree/8da9b92db716641200f40191391246987d441f3b/content/applications) covers storefront, payment, fulfilment and support workflows for the same agent. The eCommerce section alone falls short of 150 pages.

| Path under content/applications | Files | Passed screen |
|---|---:|---:|
| websites/ecommerce | 12 | 11 |
| websites/website | 23 | 19 |
| websites/livechat | 6 | 6 |
| sales/sales | 44 | 38 |
| sales/subscriptions | 9 | 8 |
| finance/payment_providers | 18 | 17 |
| inventory_and_mrp/inventory | 85 | 78 |
| services/helpdesk | 11 | 9 |
| **Total** | **208** | **186** |

Count .rst files including section roots. Skip blank lines, lines containing a slash and lines starting after trimming with two dots or a colon. Extract lowercase alphabetic tokens with [a-z]+. Require 100 or more tokens and deduplicate identical token sequences.

Phase 02 must verify topical relevance, canonical URLs, licence exceptions, near duplicates and holdout separation. Keep 150–400 usable pages after filtering. Review inventory first because it includes warehouse administration.

## Reuse

The [source licence](https://github.com/odoo/documentation/blob/8da9b92db716641200f40191391246987d441f3b/LICENSE) is [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Preserve [copyright notices](https://github.com/odoo/documentation/blob/8da9b92db716641200f40191391246987d441f3b/COPYRIGHT), credit Odoo S.A. and contributors, link the original pages and licence, identify changes and share adapted documentation under CC BY-SA 4.0. Keep the code licence separate. Exclude images and separately licensed content unless cleared.

## Alternatives

- [PrestaShop 8 English documentation](https://github.com/PrestaShop/user-documentation-v8-en/tree/ee3d8a91ea7e9e0a23e3738aa4a6d749f7731dcb) contained only 130 Markdown files before filtering.
- FastAPI documentation does not cover the store's order and ticket workflows.
