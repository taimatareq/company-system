# Backup, recovery and cleanup policy

Client data is business-critical. Use verified backup procedures; never delete by date alone, disable foreign keys, truncate or wipe a client database just to clean tests. Local development database was reported disposable, but confirm each target.

## Reported historical backup context
Client backup folder `C:\company_system\backups`; PostgreSQL custom-format backups were reportedly created (before cleanup and final clean). A prior archive listing was checked; final clean backup creation confirmed, but fresh restore verification not evidenced. Code snapshot also created on November 30. Keep such copies encrypted/access-controlled because code config and DB dumps may contain secrets and personal or financial data. Do not copy them into repository. Always create a new backup for each upgrade.

## Example procedure, values intentionally placeholders
Windows CMD, correct PostgreSQL bin directory (e.g. version 18), authorized operator only. Check DB name, host, port and environment first. Do not embed password in script or Git. Use prompt/secure authorized credentials. Choose existing secured backup directory and unique filename:
```cmd
"C:\Program Files\PostgreSQL\18\bin\pg_dump.exe" -h localhost -p PORT -U USER -Fc -f "SECURE_PATH\pre_release_YYYYMMDD.backup" DB_NAME
"C:\Program Files\PostgreSQL\18\bin\pg_restore.exe" -l "SECURE_PATH\pre_release_YYYYMMDD.backup"
```
Check exit codes, size, listing, checksum (e.g. certutil -hashfile ... SHA256). Securely retain off-device copy. pg_dump does not include cluster roles by default; document relevant roles/extensions/config separately, without secrets in plaintext docs. Keep current code revision, .env securely, PostgreSQL version and migration state. Separate media/uploads where relevant.

## Restore drill (never overwrite live)
1. Create a distinct empty recovery-test database on isolated instance with approved owner, role and necessary extensions. Confirm target differs from live.
2. Restore with pg_restore and reviewed options (e.g. -d RECOVERY_TEST_DB, --exit-on-error). Resolve ownership/role differences deliberately, not with blanket suppression. Check logs.
3. Point isolated backend to recovered database, verify table counts, relationships, migrations, latest stock, financial reconciliation, login and receipts. Do not send notifications or invoke real integrations from restored data.
4. Record verification date, checksum, restore success, operator and version. Protect or dispose of test restore responsibly.

## Prior client cleanup (historical only)
Earlier inspection showed Sept customer data separated from late-Nov/early-Dec test activity. Explicit reviewed ID sets were dry-run in a transaction (rollback success) then removed in dependency order, protecting historical records. Post-check confirmed six older purchases, six inventory snapshots, latest stock 43 for a reviewed product, zero sales/returns/cash records from cleaned scenario, 40 items, 6 warehouses and 4 users. This was a one-time approved cleanup; earlier HARDTEST records/accounts were intentionally retained. **Do not replay those IDs or infer a new cutoff.**
For future test cleanup use isolated fixtures/test DB; for approved real DB corrections, back up, identify exact test rows and side effects, verify cascades/protected dependencies, rehearse in copy, reconcile before/after and get approval. Prefer reversible business transactions rather than historical deletion.
