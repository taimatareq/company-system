# Coding-agent instructions

Scope: this repository. Read this file and `docs/CURRENT_STATE.md` at the start of every task. The owner is continuing development from a long manual debugging/testing session; avoid regressing established behavior.

## Before editing

- Inspect Git branch, status, staged and unstaged diffs, last commit, actual dependency files, relevant source and existing tests. Preserve all unrelated user edits. Never assume the last staged change was pushed.
- Read `docs/BUSINESS_RULES.md`, `docs/DECIMAL_PRECISION.md`, the applicable use cases and test IDs. Documentation is a dated handover, not proof of current implementation; verify code and reconcile discrepancies explicitly.
- State the problem, smallest necessary change, affected files, test plan, and any data/migration consequences. Prefer focused changes over broad rewrites.
- Use local/test environment and synthetic data. No production access, deployments, deletions, restore, migration rollback, force-push, destructive Git commands, or credential changes without explicit owner approval. Never run tests against the client's live DB.

## Non-negotiable invariants

- Python Decimal for persisted financial computation; decimal.js for frontend calculations. Use exact decimal strings across API boundaries where supported. No binary-float money math, no silent truncation.
- Unit prices/costs on sales, purchases and return lines: at most 4 decimal places, ROUND_HALF_UP, preserve 16 integral digits. Display without unnecessary trailing zeros (22, 22.347, 1.2346). Invoice totals, payments, refunds and cash movements: 2 places. Round aggregate totals once; do not alter rounding policy in isolation.
- Returns use original invoice prices/rate; cumulative rounding must reconcile full return to original total. Preserve recorded historic transactions. Only confirmed returns affect stock, debts or cash.
- Cash invoice creates its settlement and cash transaction once; credit invoice requires due date; partial payment cannot exceed remaining debt. A return needs a same-branch cash box only when actual refund is positive. Sales refunds are cash out; purchase refunds cash in. Do not invent a purchase cash sufficiency restriction.
- Inventory is latest per warehouse/item cumulative snapshot, not sum of snapshot quantities. Products affect stock, services do not. Prevent over-sale, over-transfer, over-return and double posting. Do not change whole-quantity policy without owner approval.
- Keep organization scoping and authorization in backend even though current client is single-company. UI visibility is not security. Do not bypass permissions or grant system-admin privileges. Owner decision (2026-12-19): do not **add** new organization filters in fixes while the system serves one company; do not remove existing ones either.
- Preserve Arabic/English translation keys, RTL/LTR behavior, existing functionality and class names unless specifically redesigning. Check all invoice/receipt render paths and printed values.
- No secret, token, credential, .env, client backup or real customer data in commits or logs.

## UI conventions (since 2026-12-20)

- Styling goes in `frontend/src/styles/theme.css` (brand tokens `--emesa-*`, loaded after `app.css`). Keep existing class names; prefer overriding in theme.css to editing pages.
- Messages: `notify.success/error/warning/info/apiError` from `frontend/src/notify.js`. Questions: `await confirmDialog({...})`. Never `alert()`, `window.confirm()`, raw `react-hot-toast`, or `JSON.stringify(errorBody)` shown to users.
- Date fields: use `components/common/DateInput.jsx`, not native `<input type="date">` / `datetime-local`.
- New backend error messages: add the Arabic translation to `frontend/src/serverMessages.js`.
- Arabic UI text uses the masculine form of address. Primary buttons are brand teal, not black.
- Fonts are self-hosted (`@fontsource`); do not add online font or CDN imports (client may be offline). Receipt windows use `withSystemFonts(html)`.
- See ARCHITECTURE "Frontend UI layer" for definitions, and CURRENT_STATE for the phase-by-phase redesign plan (each phase reviewed by the owner).

## Verification and delivery

- Add focused automated tests for fixed defects, including negative cases, permission checks and accounting/stock/cash reconciliation. Prefer Django tests with PostgreSQL and frontend tests against decimal helpers.
- Run relevant tests, `python manage.py check`, migration drift check, frontend build, and manual targeted scenarios from `docs/TEST_CASES.md`. Run full suite before release; report exact counts and commands. Never claim tests you did not run.
- Review diffs and migration operations. Do not recreate already-applied migrations or use fake migration to hide drift.
- Report files changed, evidence, unresolved risks, and follow-up. Update CURRENT_STATE, TEST_RESULTS, CHANGELOG and affected rules/tests when behavior changes. Ask before changing accounting, permissions, deployment or client data policy.
- Git commit/push only when requested. Keep notifications edits separate unless reviewed and intentionally included.
