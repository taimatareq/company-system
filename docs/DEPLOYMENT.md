# Deployment / client update

## Context
Current client runs locally on Windows, historically in `C:\company_system\company-system-feature-ui-redesign` (older develop folder may coexist). Desktop launcher reported as EMESA BUSINESS.bat; actual startup paths, Python executable, frontend and DB port must be checked. Client may not have Git or VS Code. Client PostgreSQL was reported at localhost:5433 with database `company_system_update_test`; despite name it contains real business data. Never use it as a scratch DB. No evidence that December four-place changes have been installed on client.

## Release gates (before touching client)
1. Verify local branch/commit, review staged/unstaged changes. Resolve expected business rules and high-risk open issues; no accidental notification changes.
2. Run full targeted and broad regressions, local build, test migration on copy, safety checks. Record commit hash and exact outputs. Include dependency lockfile and new migrations/template tags.
3. Coordinate maintenance window; stop client processes cleanly only with owner authorization. Identify exact active backend/frontend and database without displaying passwords.
4. Make fresh DB custom-format backup and code snapshot; test restore to separate DB. Keep .env/secret files private and unchanged.
5. Prepare release with source/runtime changes, exclude local .env, .git, venv/node_modules, DB dumps and test artifacts. Do not overwrite client-specific runtime configuration or files blindly. Compare manually applied client fixes and merge them.
6. Install compatible dependencies (including decimal.js; use reviewed lockfile and compatible npm flags), activate correct Python environment, check database target, review migration plan, apply forward migrations once. No fake migration.
7. Start both services using verified launcher/config. Smoke test login, dashboard, existing historical invoice, permitted user behavior, print; do synthetic writes only in isolated staging/restore or explicitly approved test DB.
8. Reconcile counts/stock/cash and confirm acceptance. Log release and backup location securely, not credentials.

## Rollback
Prefer corrective forward change and verified backup. Before new live activity, restore matching previous code/database as approved if needed; after real transactions have occurred, restoring old backup would lose data. Pause and plan reconciliation, not blind restore or downgrade. A 4->2 decimal migration can lose precision. Never restore over live data without explicit owner approval and verified backups.

## Future
Move toward versioned release artifacts, environment examples without secrets, CI and a documented deployment script; Docker existed on SaaS work but not assumed deployed. Public hosting requires separate security and configuration review. Do not expose Django dev server or CRA development server to public internet.
