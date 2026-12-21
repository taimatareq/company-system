# EMESA BUSINESS project instructions

Read [AGENTS.md](../AGENTS.md) first and follow it throughout edits and reviews. Read [current state](../docs/CURRENT_STATE.md) for the last handoff; then [business rules](../docs/BUSINESS_RULES.md), [decimal precision](../docs/DECIMAL_PRECISION.md), and [test cases](../docs/TEST_CASES.md) for domain changes.

Do not change accounting, stock, tenant scoping, authentication, permissions, migrations or client data without understanding and testing the associated invariants. Use Decimal / decimal.js, four-place unit prices without trailing zeros, two-place settlements, and cumulative return rounding. Preserve Arabic/English UX (Arabic addresses the user in the masculine form) and existing user changes. For UI, use theme.css tokens, `notify` for messages and `confirmDialog` for questions (see AGENTS.md "UI conventions"). Report actual test results separately from proposed tests. Never deploy, delete records, expose credentials or force-push automatically.

These instructions are also intended for agents that do not automatically discover this file: explicitly point the agent to AGENTS.md and CURRENT_STATE.md when beginning work.
