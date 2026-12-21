# Project context

## Product and customer
EMESA BUSINESS is a working ERP/WMS MVP intended to support purchase-to-stock-to-sale operations and day-to-day cash handling. A company can maintain many branches and warehouses. Initial deployment is one company's local Windows laptop, not a publicly hosted SaaS. The owner wants ordinary authorized company employees to be able to perform practical operations, without unnecessarily hiding buttons. This does **not** authorize cross-organization access or system administrator escalation.

## Evolution
- Original Django/React system: products, warehouses, branches, suppliers/customers, purchase and sale invoices, payments, POS configuration, exchange rates and inventory.
- Later work integrated returns, cash refund receipts, damages/expenses, stock transfers, reports and dashboards.
- SaaS branch introduced organizations, membership, organization-aware relationships, JWT and Google login experiments, Docker configuration. Keep these structures for future growth. Google login was turned off for the delivered single-company installation.
- UI redesign branched from SaaS work. Branding uses EMESA BUSINESS and the company's visual identity (teal, white, readable dashboard, Arabic/English). Preserve functionality/class names when editing styles.
- Client demonstration and documentation: login, dashboard, master data, invoices, returns, cash movements, debt alerts, printed receipts, reports. Transfers and expenses pages were visible; full workflow tests remained due.
- December precision incident: client purchase creation failed on prices/conversion with more than 2 fractional digits. Reproduced locally. The owner chose up to 4 decimal places for unit costs/prices and no forced trailing zeros, with exact arithmetic.
- Current development transitions from manual chat/CMD edits to an editor coding agent. This handover is the durable shared context, not a source dump or substitute for code review.

## Actors
| Actor | Purpose |
|---|---|
| Company owner / administrator | Authorized account management, configuration, oversight |
| Company employee | Day-to-day operations with approved role and price override permissions |
| System administrator | Deployment/tenant administration; not the normal company user |
| Customer / supplier | External parties represented by records |
| Developer / tester | Isolated testing and development; no automatic client changes |

## Requirements versus evidence
Documented user preferences and intended rules are described in BUSINESS_RULES. Historical client tests and local December tests are in TEST_RESULTS. The full test catalog is a plan, not a certification. Exact current checkout and client version must be verified.

## Source context
- Earlier user-supplied model, serializer, service, view, admin and React excerpts; terminal output and UI results from November 30 through December 19, 2026.
- Earlier client-facing guide: EMESA_BUSINESS_Final_Guide.html (December 7).
- Earlier client UAT sequence: EMESA_Test_Process_Updated.html (December 7), incorporated into USE_CASES.
- No real client credentials, contact details or database dumps are included here.
