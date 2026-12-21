# Development setup (Windows)

Last reported local repository: `%USERPROFILE%\company_system`, active branch `feature/ui-redesign`, upstream origin/feature/ui-redesign. Python 3.13.3 environment venv313, Django 6.0.4, DRF 3.17.1, PostgreSQL localhost port 5432 database company_system. Confirm versions and target; do not point to client's database.

## 1. Inspect before changing
```cmd
cd /d %USERPROFILE%\company_system
git status -sb
git branch --show-current
git log -1 --oneline
git diff --cached --stat
git diff --stat
git remote -v
```
Do not run reset/checkout over existing modifications. If new clone, use authorized repository access and correct branch; coordinate with current worktree. Last state had staged decimal edits and an unstaged notification change.

## 2. Backend
```cmd
venv313\Scripts\activate
python --version
python -m pip show Django djangorestframework
python manage.py check
python manage.py shell -c "from django.conf import settings; db=settings.DATABASES['default']; print({k: db.get(k) for k in ('ENGINE','NAME','HOST','PORT','USER')})"
python manage.py showmigrations
python manage.py migrate --plan
```
If venv does not exist: install Python 3.13 (3.14 caused prior dependency trouble), create with `py -3.13 -m venv venv313`; activate; install locked dependencies from actual requirements/pyproject file. Inspect config and required .env keys, create private local .env (do not commit). PostgreSQL must contain a disposable local DB and role with permissions; Django test runner needs permission to create isolated test DB. After checking target, backup if needed, then `python manage.py migrate` locally. Do not run against production by default.
```cmd
python manage.py runserver 127.0.0.1:8000
```

## 3. Frontend (second CMD)
```cmd
cd /d %USERPROFILE%\company_system\frontend
node --version
npm --version
npm list decimal.js --depth=0
npm start
```
React normally opens http://localhost:3000. If dependencies absent, use reviewed lockfile: `npm ci --legacy-peer-deps` (verify clean installation locally; this specific command not verified in conversation). CRA/react-scripts 5.0.1, React 19.2.5, i18next 26.3.1. Adding decimal.js initially hit ERESOLVE: react-scripts optional TS 3/4 vs i18next TS 5/6. `npm install decimal.js --legacy-peer-deps` succeeded with 10.6.0. Never run `npm audit fix --force` automatically; review vulnerabilities and compatibility in separate task.

## 4. Verification
```cmd
cd /d %USERPROFILE%\company_system
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test sales purchases returns
python manage.py test
cd frontend
npm run build
```
Run frontend Jest tests non-interactively per actual scripts, e.g. `npm test -- --watchAll=false` if supported. Last 40 tests passed in targeted suites; full suite not evidenced. Test API via browser network tab; inspect exact request and response, redact tokens. Use TEST_CASES.

## 5. Common operational checks
- Local frontend and backend separate consoles; keep both open. Verify port ownership before stopping any process. Check backend URL/CORS configuration rather than hardcoding client settings.
- If auth fails, confirm local user + active membership. Create synthetic users via supported interfaces/authorized Django admin. No default passwords documented.
- If numeric validation fails, inspect payload (as strings ideally), serializer/model scales and rounding. Do not merely expand all DecimalFields blindly.
- If stock appears wrong, inspect latest movement by warehouse/item and confirm returned/damaged/transfer amounts, not sum of snapshots.
- If migrations already applied, do not regenerate duplicates. If Django asks to fake, stop and inspect.
