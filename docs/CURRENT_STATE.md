# Current state — continuation point, 2026-12-22

Previous continuation point (2026-12-19) asked to resume sales return decimal regression. That work is done and covered by automated tests; the project then moved to bug fixes and a UI redesign. Details of each change: [CHANGELOG](../CHANGELOG.md). Evidence: [TEST_RESULTS](TEST_RESULTS.md).

## Highest priority
- **In progress (2026-12-29): item names in Arabic and English** on branch `feature/item-bilingual-names` (from `feature/sales-discount` 6e2d16a), tried by the owner and committed / pushed 2027-01-02. Adds migration `items 0007`.
- **In progress (2026-12-22): sales invoice discount** on branch `feature/sales-discount` (from `feature/ui-redesign` 60f3609), committed and pushed 2026-12-29. Owner tried cash/credit/percent/service/returns in the running app (all correct); printed invoice / receipts still to check. Also on this branch: cash box table headers (KI-20), return success messages, due date format, invoice details print layout. Adds migration `sales 0018` (needed on the client at the next update). Questions for the client's manager were sent (discount limits, cartons, stock count adjustment, invoice editing); answers pending. Accounting system plan is on hold.
0. Full pre-delivery check done 2026-12-21/22 (TEST_RESULTS); fixes for KI-04, KI-24, KI-28, KI-29, KI-30 and the user-update 403 committed and pushed (668769a, bac4d27, f8ad6e8, 99d3e28). Owner to try the profile "Change password" card and the users page "Set new password" in the running app.
1. Owner to review buttons, alerts and Arabic server messages in the running app (UI-01..UI-08 in TEST_CASES).
2. Decided 2026-12-21: stock-transfer drafts may exceed source stock; saving one asks for confirmation (KI-26).
3. Continue the UI redesign plan (phases below), each phase reviewed by the owner before commit.
4. **Client updated to v1.0.1 on 2026-12-22** (owner via AnyDesk): `pg_dump` backup taken and listed (46 tables with data) and copied off the laptop; old folder kept as `company-system-feature-ui-redesign_old_2026-12-22`; `.env` copied, `venv` and `frontend/node_modules` moved; `migrate --plan` showed only purchases 0018, returns 0006/0007, sales 0017, all applied OK; `npm install --legacy-peer-deps` (no audit fix). Owner checked after start: totals, stock and last invoices unchanged, login, password change. Waiting for the client's own use. Rollback: rename folders back and move `venv` / `node_modules` back (migrations only widen fields).

## Git checkpoint
- Branch `feature/ui-redesign`, tracking and pushed to `origin/feature/ui-redesign`.
- Last code commit: `9635757 Unify alerts, translate server messages, restyle buttons, use masculine Arabic`, followed by the documentation commit that added these docs to the repository.
- Commits since the 2026-12-19 handover (all pushed):

| Commit | Summary |
|---|---|
| 70ea912 | Support 4-decimal unit prices and accurate financial rounding in sales, purchases and returns (the staged set described in the previous handover) |
| 85b73d2 | Notifications: remove duplicated nested loop; use net balances (`get_sales_invoice_balance` / `get_purchase_invoice_balance`) |
| 6bba2fa | Sales + sales-return decimal regression tests; fix refund receipt crash (`UnboundLocalError` in `SalesReturnViewSet.refund_receipt`) |
| d4f2bd4 | Purchases: derive SYP cost on server (KI-07), reject negative cost / empty items / missing exchange rate; purchase + purchase-return tests |
| 9dcb842 | Frontend: "fully returned" status label (display only) |
| e182a0f | EMESA brand theme, self-hosted fonts, login redesign, glass sidebar brand, language button moved to sidebar footer |
| d4a88bb | Dashboard "Top selling items" chart fix |
| 6a31c0b | Printed receipts use the system fonts (Inter + Tajawal) |
| 9635757 | Unified alerts (notify / confirmDialog), Arabic server messages, teal buttons, masculine Arabic wording |
| 3c612f2 | Documentation: AGENTS.md, README.md, CHANGELOG.md, .github/copilot-instructions.md and docs/ added to the repository |
| 668769a | Stock transfer draft shortage confirmation (KI-26) + transfer tests |
| bac4d27 | Full-check fixes: superuser escalation, admin user editing, passwords, delete protection, zero price, whole damage quantities + tests |
| f8ad6e8 | Themed date picker, profile/password screens, clearer purchase messages |
| 99d3e28 | Documentation of the full check and decisions |
| eb40646 | Latin digits regardless of the client locale (KI-33); tagged `v1.0.0` |
| (v1.0.1) | Client manual edits carried into the code: server refuses Google sign-in, sidebar "System administration" removed; tagged `v1.0.1` |

### Contents of 9635757 (2026-12-20)
- **Masculine Arabic wording**: all feminine forms (اختاري، حددي، تأكدي، هل تريدين، هل أنتِ متأكدة) replaced with masculine forms in `i18n.js`, returns pages, stock transfer pages and the two Django admin confirm templates.
- **Unified alerts**: `notify.js`, `confirmDialog.js`, `components/common/AppToaster.jsx`, `DialogHost.jsx`; `alert()`, `window.confirm()`, `react-hot-toast` calls, `AlertModal` and success modals converted (see ARCHITECTURE "Frontend UI layer").
- **Server message translation**: `serverMessages.js` translates English API errors to Arabic inside `notify`; returns pages no longer show raw JSON.
- **Buttons**: primary buttons changed from ink (black) to brand teal; consistent 6px radius; print and pagination buttons use the secondary style.
- Tests added: `notify.test.js`, `serverMessages.test.js`.
- Documentation now lives in the repository root (`AGENTS.md`, `README.md`, `CHANGELOG.md`, `.github/`, `docs/`). It was reviewed before committing: no credentials, contact details or customer names; the local user path was replaced with `%USERPROFILE%`. **The GitHub repository is public**: never add client data, backups, credentials or screenshots with real records to these files. The original `EMESA_BUSINESS_Agent_Handover/` folder and zip stay untracked.

First commands for the next session:
```cmd
git status -sb
git log -5 --oneline
git diff --stat
```

## Last verified local state (2026-12-22)
- Full backend suite: **211 tests OK**; Jest 19 OK; build compiles; `check` and migration drift clean. No migrations added.

## Previous verified state (2026-12-20)
- `python manage.py check`: no issues. `python manage.py makemigrations --check --dry-run`: no changes (no migrations added since 70ea912).
- Full backend suite `python manage.py test`: **140 tests, OK** (after d4f2bd4). Later subset `python manage.py test returns sales purchases expenses`: 124 OK (after receipt template change).
- Frontend: `npm run build` compiles (only pre-existing warnings: unused vars, duplicate i18n keys). Jest: `invoiceStatus`, `notify`, `serverMessages` — 17 tests pass.
- Tests run on Django's temporary test database. The client database (local copy on port 5433) was **not** used for tests.

## Owner decisions recorded in this period
- **Single company for now** (2026-12-19): do not add new organization/tenant filters to fixes. Existing scoping code is kept, not removed. Revisit before SaaS (KI-03).
- **Fully returned invoices**: an unpaid credit invoice whose returns cover its total keeps stored status `paid` (no remaining debt). The UI shows the label "Fully returned / مرتجعة بالكامل" instead. Display-only; no data change.
- **Google sign-in** stays hidden on the login page (`GOOGLE_LOGIN_ENABLED = false`) and, since 2026-12-22 (v1.0.1), the server refuses it too (`users/views.py` `GOOGLE_LOGIN_ENABLED = False`), as the client had patched by hand.
- **Sidebar "System administration"** item removed (2026-12-22, as on the client).
- **UI identity** follows https://emesaanalytica.com/ (paper/ink/teal/gold palette, Inter / Space Grotesk / Tajawal / JetBrains Mono), with teal primary buttons instead of ink at the owner's request.
- **Arabic UI addresses the user in the masculine form.**
- **Alerts**: notifications are toasts (top-center), confirmations are one shared dialog.
- **Stock transfer drafts** (2026-12-21): may be saved with quantities above source stock after a confirmation; execution still blocks.
- **Zero prices rejected; damages whole numbers only; exchange rates stay editable by any signed-in user** (2026-12-21).
- **Date picker** (2026-12-22): one themed `DateInput` component replaces every native date/date-time field (f8ad6e8).
- **Passwords** (2026-12-21): own change needs the current password; an administrator may set another user's password (all current users are company admins); no forced change at next login.

## UI redesign plan (owner-approved, phase by phase)
| Phase | Scope | Status |
|---|---|---|
| 1 | Global theme: colors, fonts, cards, buttons, inputs, tables, modals | Done (e182a0f, 9635757) |
| 2 | Sidebar / header; add a ☰ menu for screens < 992px (sidebar is hidden there today, KI-23) | Partly: glass brand + language button done |
| 3 | Login page in the site identity (ink background, grid, teal glow, sharp card, gold eyebrow) | Pending (current login uses an aurora/glass design) |
| 4 | Dashboard | Pending (top-selling chart fixed) |
| 5 | List pages (incl. row-action button sizing) | Pending |
| 6 | Forms | Pending |
| 7 | Reports / notifications | Pending |
| 8 | Receipts / print (careful: printed values) | Fonts done; layout pending |

## Client status
Unchanged: the December precision update and everything after it is **not** deployed to the client. Do not modify the client until backup, restore drill, Git/version reconciliation, full tests and owner approval.

## Documents to maintain
Update this file, TEST_RESULTS, CHANGELOG and affected rules after every meaningful task. Keep failures/pending distinct from verified passes.
