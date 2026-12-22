# Development roadmap

Priorities suggested based on handover, subject to owner approval.

## Progress 2026-12-20
Done: Git scope verified and committed (70ea912); notifications reviewed and fixed (85b73d2); SI-0081-equivalent sales returns and credit scenarios automated; permanent decimal regression tests for sales, purchases and both return types (140 backend tests); purchase SYP server derivation (KI-07). UI redesign phase 1 done (theme, fonts, buttons, unified alerts, Arabic server messages). See CURRENT_STATE for the UI phase plan.

## P0 — Resume and protect correctness
- Verify Git state and commit scope; do not clobber existing changes. Inspect notifications separately.
- Finish SI-0081 equivalent sales partial/full return scenario; verify receipt, stock, cash, net totals both currencies. Complete credit scenarios (payment, return with zero/positive refund).
- Add permanent automated decimal regression tests including float artifact, >4 input, rounding boundary, original unit snapshot, cumulative returns, ledger and stock reconciliation.
- Check all tenant boundaries, account privilege fields, inactive user/membership and concurrency where stock/cash are posted.
- Confirm release readiness and owner decisions; do not publish until tested.

## P1 — Full-program regression and release
- Run TEST_CASES for every module and precision matrix; inspect all numeric fields including catalog price, exchange rate, transactions, expenses, taxes/commission, quantities; don't indiscriminately use 4dp for money.
- Verify reports/dashboard/notifications against actual DB net balances; fix inconsistencies with tests.
- Check print/PDF in both languages, RTL directions and display trimming; clarify rounding discrepancy on UI where needed.
- Review dependency conflict and audit; clean build; CI tests.
- Prepare safe client update artifact. New backup, test restore, reconcile client manually modified files and verify migration plan; owner approves update. Record exact release commit and smoke tests.

## P1 — UI redesign (owner-reviewed phases)
- Phase 2 sidebar/header with ☰ menu below 992px (KI-23); phase 3 login in site identity; phase 4 dashboard; phase 5 list pages; phase 6 forms; phase 7 reports/notifications; phase 8 receipts/print layout. Each phase: build, screenshots EN/AR, owner review, then commit.
- Owner decision pending: zero-price lines (KI-24). Stock transfer draft policy decided (KI-26).

## P2 — Maintainability
- Document exact API/schema after repository inspection; add generated API schema if appropriate.
- Extract shared backend precision/balance helpers only if tests protect existing semantics; do not introduce divergent rounding.
- Fix verified POS edit and warnings, UX field error messages, accessible controls, password change.
- Improve repeatable staging/test fixtures, Windows launcher, release process and monitoring.

## Later (separate projects)
- SaaS: full tenant isolation, secure account onboarding/Google, deployment hardening, backups, CI. Single-company client needs no cross-tenant access.
- AI branch: historical Gemini gemini-2.5-flash via google-genai API v1 worked after OpenAI billing issue; verify current feature/ai-agent implementation separately. Keep API keys private; treat AI output as untrusted, permission-scoped and read-only unless explicitly designed/tested.
- Don't conflate public SaaS/AI experiments with current client release.
