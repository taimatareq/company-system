# Known issues and areas requiring verification

Priority labels are proposed for triage, not a completed security audit. Historical snippets are evidence of possible gaps; inspect current checkout before acting.

| ID | Priority | Finding / risk | Next action |
|---|---|---|---|
| KI-01 | P0 | Purchase decimal failure fixed and committed (70ea912, d4f2bd4) with automated tests; **client install still not done**. | Safe client release per DEPLOYMENT. |
| KI-02 | Done (tests) | Sales return decimal workflow covered by 16 automated tests (6bba2fa): 22.35 / 22.34 / 47.72, full reconciliation, stock and cash. Manual UI run on the client not done. | Optional manual check before client release. |
| KI-03 | P0 (deferred) | Tenant scoping gaps suspected in notifications, last purchase price, warehouse items, report/average-price and purchase payment queryset. **Owner decision 2026-12-19: single company for now; do not add new organization filters in fixes.** | Audit every list/detail/action before SaaS; test two tenants then. |
| KI-04 | P0 | Historical UserSerializer create might permit staff/superuser from request; user update self-disable check may only catch literal bool. | Verify writable fields, tenant/role controls and deactivation; restrict privileged operations securely. |
| KI-05 | P0 | Google sign-in was disabled on client; older view experiments had possible email linking, inactive and no membership concerns. | Keep disabled for client; verify single post entrypoint; if enabled later, secure identity linking, active membership and token audience/origin. |
| KI-06 | P0 | Inventory snapshot concurrency: independent invoice locks may not serialize stock deductions for same warehouse/item. | Test simultaneous sales/returns/transfers; enforce correct locking/atomicity without corrupting history. |
| KI-07 | Fixed | Purchase service trusted SYP from the frontend. Since d4f2bd4 the server derives `unit_cost_syp` = USD × invoice exchange rate (4dp, ROUND_HALF_UP) and ignores the client value; missing/unknown rate -> 400. Rate tenant scope not added (single company). | Keep tests in purchases/tests.py passing. |
| KI-08 | P1 | Return previews can become stale; full return after legacy rounding can exceed or mismatch stored totals. | Test locks, stale draft and legacy fixtures; define approved allocation policy, never rewrite prior financial entries. |
| KI-09 | P1 | Exact aggregate invoice total may differ 0.01 from sum of rounded visible line totals; cumulative return totals may differ from printed subtotal. | Keep aggregate policy; agree on transparent rounding note/adjustment display. |
| KI-10 | P1 (progress) | Full backend suite now 140 tests (notifications 13, sales 25, sales returns 16, purchases 24, purchase returns 13, plus existing). Stock transfers, damages, expenses, reports still thinly covered. | Add tests for remaining modules from TEST_CASES. |
| KI-11 | P1 | Django admin apply paths historically bypass API posting semantics, not reliably atomic; payment/cash and service behavior uncertain. Admin JS may not load (Media commented), previews used binary floats. | Audit if admin used for transactions; route through safe services or disable financial posting with owner approval. |
| KI-12 | P1 | Catalog prices, rate, tax, commission, expense, cash and quantity scales not audited by 4dp invoice patch. | Inventory all DecimalFields and UI/API conversions; approve each domain-specific scale. |
| KI-13 | P1 | npm dependency peer conflict. Install reported 79 vulnerabilities (5 low, 40 moderate, 30 high, 4 critical), not independently triaged. | Reproduce clean install/build, review audit and production reachability; no forced upgrades. |
| KI-14 | P1 | Client manual source changes and local Git may differ. Notifications unstaged, deployment uncertain. | Compare checked source/build and release, merge intentionally. |
| KI-15 | P2 | POSPage Edit button had no onClick; openEditModal unused. POS station setup is not a POS transaction flow. | Verify and fix separately if requested. |
| KI-16 | P2 | CRA warnings remain (unused API_URL/token/icons, ~50 duplicate translation keys in i18n.js). The empty "Top selling items" chart was a real bug (string quantities), fixed in d4a88bb. | Triage warnings; dedupe i18n keys carefully (later definition wins today). |
| KI-17 | P2 | Legacy reports or duplicate receivables/payables paths may calculate raw gross values; due summary and statements consistency uncertain. | Consolidate to balance services after verifying exact report contract. |
| KI-18 | P2 | User password-change UI deferred; owner-managed authorized CLI option used historically. | Define safe flow, self/administrator policy, token invalidation; do not store credentials. |
| KI-19 | P2 | AI agent and Docker were feature-branch experiments; not necessarily part of client release. | Verify feature branch before continuing; manage API keys in private config. |
| KI-20 | P1 | Cash box ledger columns appeared reordered in pasted RTL table; no confirmed visual defect. | Verify actual Arabic UI headers/values rather than assuming paste order. |
| KI-21 | Decision | An unpaid credit invoice fully covered by returns keeps stored status `paid`. Display label "Fully returned" added (9dcb842). | Keep display-only unless owner asks for a stored status. |
| KI-22 | P2 | Cash sale automatic payment row is created with `cash_box = null` (cash transaction itself is correct). Observed in tests. | Decide whether to link the box; no data rewrite without approval. |
| KI-23 | P1 | Below 992px width `app.css` hides the whole sidebar, so navigation, logout and the language button disappear on small windows/tablets. | UI phase 2: add a ☰ toggle menu. |
| KI-24 | P2 | Zero unit price is accepted on sales/purchase lines. | Owner decision: allow (free items) or reject. |
| KI-25 | P2 | API error messages are English. The UI translates known messages via `frontend/src/serverMessages.js`; new backend messages need an entry. Errors rendered inline in forms (not through `notify`) are not translated. | Add entries when adding backend messages; route inline errors through `translateServerText`. |
| KI-26 | Decision | Stock transfer drafts can be saved with quantities above source stock (UI shows a non-blocking warning). Execution re-checks every line and fails atomically, nothing moves. Working as designed. | Owner to choose: keep (add a confirm on save) or block saving. |
| KI-27 | P2 | `frontend/src/assets/login-background.png` no longer used after the login redesign; not deleted. | Remove when login phase 3 is final. |

## Do not change without a decision
Stock transfer draft policy (KI-26), zero-price lines (KI-24), adding tenant filters while single-company (KI-03), cash sufficiency restriction, price override defaults, fractional quantity policy, legacy invoice rounding/refund rules, tax and commission computation, staff roles or cross-tenant visibility. These may alter business outcomes. Use issue IDs in commits/tests and record actual results.
