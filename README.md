# EMESA BUSINESS — Company System

ERP / warehouse management system for a company operating multiple branches, warehouses and cash boxes. The current client deployment is single-company; the code retains organization membership and tenant-aware foundations for a future SaaS offering.

**Handover baseline:** 2026-12-19, updated 2026-12-20 (tests, fixes, UI redesign — see CHANGELOG and CURRENT_STATE). **Development branch:** `feature/ui-redesign`, code commit `9635757` plus the documentation commit. Repository: https://github.com/taimatareq/company-system

This documentation consolidates the previous development conversations, the December client acceptance guide, source excerpts and reported command/test outputs. It is not a fresh source-code audit. Confirm every path, permission, endpoint and Git state against the actual checkout. Planned tests are not recorded as passed.

## Start here

1. Open the repository root in Visual Studio Code / your coding agent.
2. Read [AGENTS.md](AGENTS.md) and [current state](docs/CURRENT_STATE.md) before editing.
3. Follow [development setup](docs/DEVELOPMENT_SETUP.md) to run an **isolated** development database and the React interface.
4. Review [business rules](docs/BUSINESS_RULES.md) and [decimal contract](docs/DECIMAL_PRECISION.md) before altering accounting or inventory.
5. Follow the [test catalog](docs/TEST_CASES.md) and record evidence in [test results](docs/TEST_RESULTS.md).
6. Use [roadmap](docs/DEVELOPMENT_ROADMAP.md) for the next task. Do not deploy to the client until the release gates pass.

## Main functionality

- Authentication, user management, organization membership and roles
- Branches, warehouses, products/services, customers, suppliers, sales representatives, POS station configuration
- Purchases and sales (cash / credit), partial and full payments, receivables and payables
- Draft and confirmed sales/purchase returns, cash refunds and receipts
- Inventory balances and movement history; transfers and damage
- Cash boxes and transactions, expenses and categories, exchange rates
- Dashboard, reminders, notifications, operational and financial reports
- Arabic/English UI, RTL/LTR layout, printable invoices and receipts

## Stack

| Component | Last observed |
|---|---|
| Backend | Python 3.13.3, Django 6.0.4, Django REST Framework 3.17.1, JWT |
| Database | PostgreSQL 18 locally |
| Frontend | React 19.2.5, Create React App / react-scripts 5.0.1, i18next |
| Decimal arithmetic | Python Decimal, decimal.js 10.6.0 |
| UI | EMESA brand theme (`frontend/src/styles/theme.css`), self-hosted fonts via @fontsource (Inter, Space Grotesk, Tajawal, JetBrains Mono), react-hot-toast behind `notify.js` |
| Local development | Windows, backend port 8000, frontend port 3000 |

## Documentation map

| File | Purpose |
|---|---|
| [PROJECT_CONTEXT](docs/PROJECT_CONTEXT.md) | Product background and design decisions |
| [ARCHITECTURE](docs/ARCHITECTURE.md) | Modules and integration boundaries |
| [BUSINESS_RULES](docs/BUSINESS_RULES.md) | Source-of-truth financial and stock behavior |
| [USE_CASES](docs/USE_CASES.md) | User workflows and end-to-end acceptance process |
| [DATABASE_SCHEMA](docs/DATABASE_SCHEMA.md) | Model map, relationships, precisions, migration notes |
| [API_REFERENCE](docs/API_REFERENCE.md) | Observed API routes, request examples, validation |
| [DECIMAL_PRECISION](docs/DECIMAL_PRECISION.md) | Root cause, 4-place prices, 2-place settlement, rounding |
| [TEST_CASES](docs/TEST_CASES.md) | Full regression plan with expected outcomes |
| [TEST_RESULTS](docs/TEST_RESULTS.md) | Actual reported evidence and tests still outstanding |
| [DEVELOPMENT_SETUP](docs/DEVELOPMENT_SETUP.md) | Run and verify locally |
| [DEPLOYMENT](docs/DEPLOYMENT.md) | Safe client release checklist |
| [BACKUP_AND_RESTORE](docs/BACKUP_AND_RESTORE.md) | Recovery and data preservation |
| [KNOWN_ISSUES](docs/KNOWN_ISSUES.md) | Defects, risks and unverified behavior |
| [DEVELOPMENT_ROADMAP](docs/DEVELOPMENT_ROADMAP.md) | Prioritized remaining work |
| [CURRENT_STATE](docs/CURRENT_STATE.md) | Exact continuation point, pending Git and testing work |
| [CHANGELOG](CHANGELOG.md) | Historical changes |
| [AGENTS](AGENTS.md) | Mandatory working rules for coding agents |

## Quick checks (Windows CMD, from repository root)

```cmd
git status -sb
git log -1 --oneline
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
cd frontend
npm run build
set CI=true&& npx react-scripts test --watchAll=false
```

Read setup and backup instructions before applying migrations. Never use real client data as a test fixture. Keep credentials and database backups out of Git. Merge these documentation files into existing project documentation rather than blindly overwriting it.
