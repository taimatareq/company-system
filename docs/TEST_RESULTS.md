# Test results and evidence

Snapshot based on user-reported terminal/UI evidence, not independent execution in this workspace. Test IDs map to relevant catalog rows but a partial observation is not a full test pass. Historical local invoices below are evidence only, not required IDs for future tests.

## Automated / build
| Date | Command / action | Observed result |
|---|---|---|
| Dec 18 | python manage.py check | No issues (0 silenced) |
| Dec 18 | makemigrations purchases returns; migrate | purchases 0018, returns 0006 applied OK |
| Dec 18 | python manage.py test purchases returns | 40 found, 40 passed; 11.133s |
| Dec 18 | makemigrations sales returns; migrate | sales 0017, returns 0007 applied OK |
| Dec 18 | python manage.py test sales purchases returns | 40 found, 40 passed; 10.880s |
| Dec 17 | npm install decimal.js --legacy-peer-deps | Success; decimal.js 10.6.0 confirmed, peer conflicts and audit warnings |
| Dec changes | npm run build | Reported successful with warnings; reproduce on clean install |

These runs do not prove all modules or 80 distinct tests; no full-suite result or complete new precision regression test implementation evidenced.

## Automated runs 2026-12-19 / 2026-12-20 (executed in the development workspace)
All backend runs use Django's temporary test database (created and destroyed by `manage.py test`), synthetic fixtures only. The client database was not used.

| Date / commit | Command / action | Result |
|---|---|---|
| 12-19, 85b73d2 | `python manage.py test notifications` | 13 tests OK (NOT-01/02/03, RPT-02/03, duplicate-count regression, 401 without auth) |
| 12-19, 6bba2fa | `python manage.py test sales returns.test_sales_returns_decimal` | 25 + 16 OK. Found and fixed refund receipt `UnboundLocalError` (RET-15) |
| 12-19, d4f2bd4 | `python manage.py test purchases returns.test_purchase_returns_decimal` | 24 + 13 OK. Four gaps first written as expected failures (negative cost, SYP trust KI-07, empty invoice, missing rate 500), confirmed failing for the right reason, then fixed |
| 12-19, d4f2bd4 | `python manage.py test` (full) | **140 tests OK**, no expected failures left |
| 12-19 | `python manage.py check`; `makemigrations --check --dry-run` | No issues; no changes |
| 12-19, 9dcb842 | Jest `src/invoiceStatus.test.js` | 5 OK |
| 12-20, 6a31c0b | `python manage.py test returns sales purchases expenses` | 124 OK (after receipt template font change) |
| 12-20, 9635757 | Jest `invoiceStatus`, `notify`, `serverMessages` | 17 OK |
| 12-20 | `npm run build` (each change) | Compiled; only pre-existing warnings (KI-16) |

## Full pre-delivery check 2026-12-21 / 2026-12-22 (development workspace, temporary test DB)
| Step | Command / action | Result |
|---|---|---|
| Baseline | `manage.py check`; `makemigrations --check --dry-run` | No issues; no changes |
| Route audit | script comparing 129 frontend `apiFetch` calls with the 93 backend routes | 0 unmatched |
| FK audit | review of `on_delete` for master data | Cascading deletes of financial history found (KI-28) |
| New tests, before fixes | `manage.py test` (full) | 191 tests, 7 failures, all real findings: 5 deletion cascades (KI-28), superuser creation (KI-04), company admin 403 on user update |
| Frontend, before fixes | Jest | 17/18; the failure was the stale CRA `App.test.js` |
| After fixes | `manage.py test` (full) | **211 tests OK** |
| After fixes | `manage.py check`; `makemigrations --check --dry-run` | No issues; no changes (no migrations needed) |
| After fixes | Jest (all 4 suites) | **19 tests OK** |
| After fixes | `npm run build` | Compiled; only pre-existing warnings (unused vars, duplicate i18n keys KI-16) |

| v1.0.1 (2026-12-22) | `manage.py test` (full); `check`; drift; Jest; build | **213 tests OK**; no issues; no changes; **26 Jest OK**; compiled (only pre-existing warnings) |

| Sales discount (2026-12-22, branch `feature/sales-discount`) | `manage.py test` (full); `check`; drift; Jest; build | **227 tests OK** (14 new); no issues; no changes after `sales 0018`; **38 Jest OK** (12 new); compiled (only pre-existing warnings) |

| Item names (2026-12-29, branch `feature/item-bilingual-names`) | `manage.py test` (full); drift; Jest; build | **237 tests OK** (10 new); no changes after `items 0007`; **39 Jest OK**; compiled (only pre-existing warnings) |

Areas covered by automated tests: login/tokens, item names in two languages, sales discount (amount / percent, rejections, returns share, receipts), Google sign-in refused, user management and passwords, sales, sales payments and returns, purchases, purchase payments and returns, expenses, cash boxes, exchange rates, items/customers/suppliers/branches/warehouses, inventory and warehouse items, stock transfers (TRF-01/02/03/05), damages (DMG-01/02), POS stations, notifications, dashboard and reports (receivables, payables, top selling, monthly trend, average/last prices), all printed receipts in Arabic and English, authentication required on every receipt.
Not automated: visual layout, printing on the client printer, Google sign-in, email. Owner to run UI-01..UI-08 and the profile / set-password screens in the running app.

Visual checks (headless Chrome screenshots of the built app or static previews using the built CSS): login EN/AR desktop + 390px mobile, theme components, sidebar EN/AR, Arabic receipt fonts loading inside a blank window, toast/dialog look in RTL, buttons. Authenticated pages were **not** screenshotted (would need a running backend + data); owner to review in the running dev server.

Key scenario values proven by tests:
- Sales SI-0081 equivalent (rate 157; 3×22.347, 2×10.1234, 1×5.1235): total $92.41 / SYP 14508.57; returns 22.35 → 22.34 → 47.72; net 0; stock back to 34/25/25; cash delta 0.
- Purchases PI-0057 equivalent: $1050.31, SYP 164898.04; RET-02 refunds 22.35 / 22.34 / 1005.62 reconcile to the invoice; server-derived SYP e.g. 22.347 × 157 = 3508.4790.

## Purchase decimal incident and results
- Original error: "Ensure that there are no more than 2 decimal places" on unit_cost_usd/syp. Network payload example 22.35 × 157 -> 3508.9500000000003 (binary float). Simple price control succeeded. Confirmed defect before fix.
- PI-0057 cash purchase after fix: rate 157, quantities 30/24/24/24/24, prices 22.347/5.94/7.21/1.875/0.804. Exact USD 1050.306 -> $1050.31; cash withdrawal $1050.31 observed.
- PR-0009 returned one first-item unit: +$22.35 refund; net $1027.96.
- PR-0010 returned next first-item unit: +$22.34 refund; net $1005.62.
- PR-0011 remaining purchase return: +$1005.62. Sum of refunds = $1050.31; user showed four offsetting cash entries and returned stock corroborated pre-existing quantities (30/24/24/24/24). This validates cash purchase/partial cumulative return/full financial reconciliation for this scenario. SYP cumulative results not reported separately.
- PI-0058 three units (one each), normalized 1.2346,5.1234,22; SYP 193.8322,804.3738,3454; totals $28.36 and SYP 4452.21. UI display preserved needed decimals and integer 22. PDF printed (prior attachment). Separate cash movement evidence not shown for this invoice. Visible USD line sums .01 below aggregate, expected under aggregate policy.
- PI-0059 credit purchase 3 × 10.1234, unit SYP 1589.3738, totals $30.37 and 4768.12 SYP, unpaid. Payment receipt PR-0069 for $10.00, remaining $20.37. Full settlement/credit return with precise prices not shown.

## Sales decimal result (Dec 19)
SI-0081 cash, rate 157:
| Qty | Unit USD | Unit SYP | Display total USD | Display total SYP |
|---:|---:|---:|---:|---:|
| 3 | 22.347 | 3508.479 | 67.04 | 10525.44 |
| 2 | 10.1234 | 1589.3738 | 20.25 | 3178.75 |
| 1 | 5.1235 | 804.3895 | 5.12 | 804.39 |
| Total | | | 92.41 | 14508.57 |

- Saved detail, printable cash sale invoice and received total $92.41 verified. Cash history showed +$92.41 once.
- Inventory sale movement -3,-2,-1 and after-stock 31,23,24. Implied opening 34,25,25; verify current data before continuing.
- **Update 2026-12-19:** sales returns after the 4-place patch, refunds/receipt, credit sale payment and return, SYP totals and reconciliation are now covered by automated tests (see "Automated runs" above). A manual UI run on the client is still not done.

## Earlier client acceptance evidence (before precision update)
- Local login, account creation, deactivation/reactivation verified for designated authorized accounts.
- Cash purchase/return and sale/payment/return workflows and linked cash/stock changes verified in earlier client trials. Customer balance example gross $42, confirmed return $28, paid $10, remaining $4 (previous gross-only $32 fixed).
- Dashboard/report visual checks and selected debt/report reconciliation reported. Transfer and expenses screens accessible, not full functional workflows confirmed.
- Approved test cleanup dry run rolled back successfully, then cleanup success; verified preservation of older records and stock 43. Backup creation confirmed; current restore drill pending.
- No evidence that newer decimal patch was installed on client. No complete full-system UAT or multi-tenant security sign-off.

## Record future runs
| Date/commit | Test ID | Environment and fixture | Expected | Actual and evidence | Status | Issue |
|---|---|---|---|---|---|---|
| | | | | | NOT RUN | |

Status: PASS only when all expected checks executed, FAIL with evidence, BLOCKED with reason, NOT RUN, or PARTIAL. Record test command output, screenshots/redacted request JSON, relevant record references and cash/stock before/after. Avoid client names, passwords, or personal data in Git. Retain fixture setup and cleanup/recreation instructions.
