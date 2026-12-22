# Full-system regression catalog

**Purpose:** verify all ERP workflows, especially decimal precision (2 and 4 places). This is a test plan, not a report of tests already executed. See TEST_RESULTS for actual historical evidence. Use IDs in automated test names and issue references. Each row is a scenario; expand parameterized boundaries into independent assertions. P0 = release-critical, P1 = important, P2 = follow-up.

## Test environment and protocol
- Use an isolated local PostgreSQL database, synthetic organization A, separate organization B for authorization, branch B1, warehouses W1/W2, cash boxes C1 (B1) and C2 (different branch), product P1/P2/P3, service SV, supplier S, customer U, rep R, ordinary/override-authorized/admin users. Use unique prefix and fixed test dates. Start with known initial stock/cash or explicitly seed through supported business flow. Rate 157. No tax/discount unless testing those policies.
- For every posting compare before/after: invoice/return header and lines, USD/SYP, original/remaining/refunds, stock ledger latest and event delta, payments, cash transaction count/amount, status, report data, printed receipt. Check API status and DB rows as well as UI. Reload; verify values persist.
- For rejected operations verify no partial invoice, movement, payment or refund. Test through direct API as well as UI to bypass client-side validation. Do not assume a UI hidden button is authorization.
- Use exact decimal strings in fixtures; expected half-up computed independently with Python Decimal. All values USD unless specified. For non-invoice fields preserve existing precision contracts until owner-approved change.
- Tests marked "policy audit" require current model inspection and agreed expected scale; do not pass by guessing. Include actual status in TEST_RESULTS after running.

## A. Authentication, administration and master data

| ID | Priority | Steps / input | Expected |
|---|---|---|---|
| AUTH-01 | P0 | Login authorized, active company user; refresh page; logout | Access correct company, JWT handled, logout invalidates local session |
| AUTH-02 | P0 | Incorrect password, inactive user or membership; expired access | Rejected; no privileged API access; correct refresh/relogin behavior |
| AUTH-03 | P0 | Create regular employee with valid email and strong synthetic password; login | Account and membership correct; password not exposed |
| AUTH-04 | P0 | Disable then reactivate employee using separate company admin; try existing token and sign-in | Disabled denied; active login succeeds; scope retained |
| AUTH-05 | P0 | Attempt self-disable, edit other org, set is_staff/is_superuser through JSON, modify role without permission | Denied with no privilege escalation |
| AUTH-06 | P1 | Edit profile/email/phone/image; invalid and duplicate inputs | Only permitted fields updated, validation feedback |
| AUTH-07 | P0 | Attempt Google login at disabled client configuration | Not available/denied; no account/token created |
| AUTH-08 | P1 | Arabic/English login, navigation, role-specific menu | Functional translation and RTL/LTR; permission checks server-side |
| MASTER-01 | P1 | Add/edit branch, both warehouse types, assign branch warehouse | Correct lists and selectors; no incorrect branch link |
| MASTER-02 | P0 | Create cash box linked to branch; attempt use wrong branch/noncash type | Valid box visible; invalid selection/API rejected |
| MASTER-03 | P1 | Add customer/supplier, edit, search/filter, invalid required values | Scoped records and correct selectors, clear validation |
| MASTER-04 | P1 | Add product with unique code, name, retail/wholesale prices; duplicate code | Product available, stock initially zero, duplicate rejected per uniqueness policy |
| MASTER-05 | P1 | Add service (e.g. maintenance), sell/return it | No stock movement while money changes correctly |
| MASTER-06 | P1 | Create representative, commission, active/inactive; use in sales | Correct selection and report; commission scale/policy verified |
| MASTER-07 | P1 | Create POS with code/branch/warehouse; edit; change branch | Correct filters, invalid relationship rejected; edit button actually works |
| MASTER-08 | P1 | Create expense category, search/edit; invalid duplicate as policy | Category selectable; records not orphaned |
| MASTER-09 | P0 | Create/change exchange rate 157, then 160; open old invoice | Old snapshot unchanged, new invoice uses selected valid rate |
| MASTER-10 | P0 | Rate 0/negative/missing/unauthorized ID; item/customer/supplier from org B | Reject invalid input without postings |
| MASTER-11 | P1 | Catalog retail/wholesale 12, 12.34, 12.3456, 12.34567 | Policy audit: inspect model/form/serializer and test accepted scale, rounding/rejection exact; never silently truncate |
| MASTER-12 | P1 | Tax and rep commission 0, 2.25, 2.3456, invalid/out of range | Policy audit: verify field scale, formula, bounds and report consistency |

## B. Decimal precision matrix — both purchases and sales

Run each numeric case in API create, React entry including blur/paste, invoice detail, stored model, print, report, and return price copy wherever applicable. For sale test permitted override user or seed retail price at approved scale. Quantity 1 unless stated. Rate 157.

| ID | Priority | Input / action | Expected |
|---|---|---|---|
| DEC-01 | P0 | 22 | Unit displays 22, not 22.0000; SYP 3454; settlement 22.00 |
| DEC-02 | P0 | 22.35 | Unit USD 22.35, SYP 3508.95; no extra precision error |
| DEC-03 | P0 | 22.347 | USD 22.347, SYP 3508.479, USD total 22.35, SYP total 3508.48 |
| DEC-04 | P0 | 10.1234 | USD 10.1234, SYP 1589.3738, totals 10.12 / 1589.37 |
| DEC-05 | P0 | 1.23455 | Normalized 1.2346; SYP 193.8322; half-up boundary |
| DEC-06 | P0 | 1.23454 | Normalized 1.2345; SYP 193.8165; round down |
| DEC-07 | P0 | 22.3000 | Unit display 22.3; no trailing unit zeros in UI and print |
| DEC-08 | P0 | Legacy numeric SYP input 3508.9500000000003 | Valid rounded normalization to 3508.95 where input accepted; server-authoritative conversion |
| DEC-09 | P0 | 0.0001, 0.00005, 0.00004 | First stored 0.0001; second rounds 0.0001; third rounds 0.0000; enforce existing >0 price policy after rounding; verify no invalid zero line accepted |
| DEC-10 | P0 | Exact line 1.0050 | Money 1.01 via half-up; no JS binary drift |
| DEC-11 | P0 | Multiline: 1.2346 + 5.1234 + 22.0 | Stored totals 28.36 USD / 4452.21 SYP; lines visually sum 28.35 USD under aggregate policy; flag display discrepancy, no ledger mismatch |
| DEC-12 | P0 | 3 × 10.1234 | 30.37 USD, 4768.12 SYP; same invoice and cash/payment amount |
| DEC-13 | P0 | Empty, abc, null, NaN, Infinity, -1 for price | Reject invalid/nonfinite/negative (verify zero policy), no posting |
| DEC-14 | P0 | Largest 16-integral-digit unit at 4dp; one digit overflow; converted SYP may overflow | Validate all field/aggregate capacity before posting; safe rejection; avoid Number precision loss |
| DEC-15 | P1 | Decimal separator dot, Arabic locale/keyboard, pasted localized decimal/comma | Accept supported input or clear error; no silent reinterpretation (e.g. 1,234 as 1234 vs 1.234) |
| DEC-16 | P0 | Change USD unit, rate, quantity rapidly; inspect payload | Canonical values, no stale SYP, no unrounded float artifact |
| DEC-17 | P0 | Tamper API SYP/total/status or rate ID | Backend rejects or derives correct authoritative values; no incorrect cash/stock |
| DEC-18 | P0 | Save/reload/print in AR and EN, both legacy and new four-place unit fields | Stored precision preserved; cents display clear; no trailing unit zeros |
| DEC-19 | P1 | JS helper unit tests: empty/null/invalid, 0, 22, 1.23455, 0.1+0.2 via decimal.js | Handling per helper contract; valid cases exact, no float arithmetic |
| DEC-20 | P1 | Admin form unit conversion and calculation, if enabled | Same normalized unit scale and total as API; no bypass of cash/stock security |
| DEC-21 | P1 | FX rate fractional 157.25, four-place unit 1.2346 | SYP 194.1409 (rounded to 4), USD 1.23 and SYP 194.14; rate scale unchanged |
| DEC-22 | P0 | Check all 4 altered model columns, migrated historical prices like 12.34 | Four-place storage; old numeric value and invoice/cash balances preserved |

## C. Purchases, sales and payments

| ID | Priority | Steps / input | Expected |
|---|---|---|---|
| PUR-01 | P0 | Cash purchase 30×22.347, 24×5.94, 24×7.21, 24×1.875, 24×0.804 | $1050.31, SYP 164898.04; stock +quantities, withdrawal + payment once, paid |
| PUR-02 | P0 | Cash purchase three one-unit DEC-11 prices | 28.36 USD debit; invoice/receipt/cash consistent |
| PUR-03 | P0 | Credit purchase 3×10.1234 due date | $30.37, SYP 4768.12; +3 units; unpaid; no cash movement |
| PUR-04 | P0 | Cash no box; credit no due date; invalid date, supplier, warehouse | Reject invalid inputs; no records/change |
| PUR-05 | P0 | Zero/negative/fractional invoice qty; missing/empty items; duplicate rows | Reject invalid quantities/empty invoice; handle duplicates consistently, no incorrect stock |
| PUR-06 | P1 | Cash purchase with low opening cash | Current flow does not mandate liquidity check; verify no accidental new restriction; document balance |
| PUR-07 | P0 | Reload/retry/double click, simulate failure partway | No duplicate posting for same intended request (test idempotency gap); atomic rollback |
| SALE-01 | P0 | Cash sale 3×22.347 + 2×10.1234 + 1×5.12345, sufficient stock | 92.41 USD, SYP 14508.57; unit third becomes 5.1235; stock -3,-2,-1; one deposit/payment, paid |
| SALE-02 | P0 | Credit sale 3×10.1234 due date | 30.37 USD, 4768.12 SYP; stock -3; unpaid/no deposit |
| SALE-03 | P0 | Sale above stock, duplicate lines collectively above stock, invalid qty | Reject without stock/financial changes |
| SALE-04 | P0 | Ordinary employee tampers price; allowed override user changes price | Ordinary price uses approved catalog/deny unauthorized override; allowed user gets normalized price |
| SALE-05 | P0 | Service sale 1×20.1234 cash | 20.12 USD; no inventory movement; one deposit; confirm service behavior |
| SALE-06 | P0 | Negative, missing box/due date, wrong branch, cross-tenant refs | Rejected with no side effects |
| SALE-07 | P0 | Two concurrent sales for last unit(s), network retry | No negative/duplicate stock, no duplicated cash (known concurrency/idempotency audit) |
| PAY-01 | P0 | PUR-03: supplier payment 10.00 | Partial; remaining 20.37; withdrawal $10; receipt |
| PAY-02 | P0 | PAY-01: pay 20.37 | Paid; remaining 0; withdrawal total 30.37 |
| PAY-03 | P0 | SALE-02: customer payment 10.01 then 20.36 | Partial then paid; remaining 20.36 then 0; deposits sum 30.37 |
| PAY-04 | P0 | Before settlement try overpayment, $0, -1, invalid box, paid cash invoice | Invalid requests rejected; no cash entry |
| PAY-05 | P1 | Amount 10.25, 10.1234, 10.125 for both payment types | Existing settlement scale 2; 10.25 accepted if <= debt, >2 decimals intentionally rejected unless owner approves rounding policy; no silent float drift |
| PAY-06 | P0 | Two concurrent payments each 20 on debt 30 | At most valid amount <= remaining; atomic lock/revalidation |
| PAY-07 | P1 | Print payment after future return/payment; older invoice with no verified cash payment | Correct historical/current labels; no invented payment, no side effects on print |

## D. Returns: cumulative rounding and cash box selection

Fixtures: use independent cash or credit invoice per test unless noted. Return quantities refer to original lines, not inventory aggregate.

| ID | Priority | Steps / input | Expected |
|---|---|---|---|
| RET-01 | P0 | Draft sales/purchase return; change qty, delete | No stock/cash/debt effect; only draft editable |
| RET-02 | P0 | PUR-01, return one first item then second one then all remaining | 22.35, 22.34, 1005.62 USD inflows; refunds sum 1050.31, cash net zero, stock restored; SYP return sum 164898.04 |
| RET-03 | P0 | SALE-01, return first item 1, then another 1, then remaining all (first 1, second 2, third 1) | USD refunds out 22.35, 22.34, 47.72; net invoice 70.06,47.72,0; SYP returns 3508.48,3508.48,7491.61; net cash zero; pre-sale stock restored |
| RET-04 | P0 | Cash return needs box; omit box or use another branch/tenant | Reject, no changes; same-branch valid box accepted |
| RET-05 | P0 | Credit unpaid invoice 3×10.1234 return one | Return USD 10.12; net 20.25; no box/refund, inventory adjusted |
| RET-06 | P0 | Credit invoice 3×10.1234, pay 10, return one | Remaining 10.25; no cash refund/box |
| RET-07 | P0 | Credit invoice 3×10.1234, pay 25, return one | New net total 20.25; positive refund 4.75; net paid 20.25, remaining 0; box required. Sales out, purchase in |
| RET-08 | P0 | Full return unpaid credit invoice | Net total 0, remaining 0, no cash/refund; verify zero-net status |
| RET-09 | P0 | Full return fully paid credit invoice | Net total/paid 0, full original payment refunded once |
| RET-10 | P0 | Return more than originally bought/sold or available remaining; duplicate lines; wrong invoice item | Reject, no writes |
| RET-11 | P0 | Purchase return more than current product stock (sold elsewhere) | Reject, no inventory/cash change |
| RET-12 | P0 | Confirm return twice; edit/delete confirmed via API | Second confirm/changes rejected, only one posting |
| RET-13 | P0 | Two concurrent draft confirms against same last remaining item | Revalidate confirmed quantities, only legal total returned |
| RET-14 | P0 | Change FX/catalog price after original invoice; return | Uses original invoice line/rate, no repricing |
| RET-15 | P1 | Print sales/purchase refund; return with no refund; draft/other org | Only actual authorized confirmed refund receipt, accurate unit/line/total, no widthratio integer rounding |
| RET-16 | P0 | Old 2dp invoice and previously rounded/partially returned legacy invoice | Full reconciliation or explicit controlled rejection for incompatible history; no silent historical rewrite |
| RET-17 | P1 | Multiple distinct lines with rounding differences | Aggregate cumulative amounts and original total agree; disclose display allocation discrepancy |
| RET-18 | P0 | Stale return preview; another return/payment before confirm | Backend rechecks financial values and box requirement, no bad refund |
| RET-19 | P0 | Service return cash/credit | Financial adjustment and appropriate refund; no stock event |
| RET-20 | P1 | Previous overpayment/refundable legacy state | Verify sales vs purchase entitlement policy; avoid repeated excessive refund; consult owner if discrepancy |
| RET-21 | P0 | Return value below half-cent (e.g. 1×0.0001) | Stock and exact quantity correct; zero calculated monetary refund needs no box; reconcile after enough cumulative returns |

## E. Inventory, transfers, damages

| ID | Priority | Steps / input | Expected |
|---|---|---|---|
| INV-01 | P0 | Starting stock 0; purchase 10, sale 4, return 1 | Snapshots 10,6,7; current balance 7, not sum 23 |
| INV-02 | P0 | Same item across W1/W2; same timestamp events | Correct per-warehouse latest, deterministic ID tie-break |
| INV-03 | P1 | Stock history filters and movement quantity | Events and resulting stock displayed correctly, no service movement |
| INV-04 | P1 | Legacy fractional stock e.g. 28.02; valid whole sale 1 | Result 27.02 preserved; no truncation of legacy balance |
| TRF-01 | P0 | W1=7, W2=0; transfer 2 | 5/2; overall 7; paired stock events exactly once |
| TRF-02 | P0 | Same warehouse, zero/negative, over-available, foreign org | Rejected, unchanged |
| TRF-03 | P1 | Transfer 1.25 or 1.1234; service item | Policy audit: validate actual quantity contract, reject unsupported precision, service not stock tracked |
| TRF-04 | P0 | Concurrent sale/transfer or failure on destination insert | No oversell; atomic paired rollback |
| TRF-05 | P1 | Draft with line A available (4 of 24) and line B unavailable (333 of 0); save draft, then execute | Inline warning; saving asks for confirmation (Cancel saves nothing, "Save as Draft" saves); execute fails with the insufficient-stock message for B; **no** stock moves for A or B; draft stays draft (owner decision, KI-26) |
| DMG-01 | P0 | W1=5, damage 1 with reason | W1=4; damage record, stock deduction once |
| DMG-02 | P0 | Excess, negative, missing reason/invalid item/warehouse | Validate existing rule, no writes for invalid requests |
| DMG-03 | P1 | Damage qty 1.25 or 1.1234, legacy fractional balance | Policy audit quantity scale; no silent loss; verify movement and report |

## F. Cash boxes, expenses and other financial fields

| ID | Priority | Steps / input | Expected |
|---|---|---|---|
| CASH-01 | P0 | Opening 100; deposit 22.35, withdraw 10.12 | Balance 112.23, correct type/date/source, two entries |
| CASH-02 | P0 | Purchase + refunds and sale + refunds as RET-02/03 | Each net cash zero; no duplicate movement |
| CASH-03 | P0 | Multiple boxes and filters | Only selected box/tenant entries; totals by appropriate box |
| CASH-04 | P1 | Manual cash amount 10, 10.25, 10.1234, 10.125 | Two-place money contract; reject excess scale unless explicit policy, positive amounts only |
| CASH-05 | P0 | Change/delete linked cash transaction or cash box with financial history | Protected/authorized policy; do not break invoice/refund linkage |
| EXP-01 | P0 | Expense category; record expense 5.25 with box/branch/date | Expense list/report $5.25 and one withdrawal; stock unchanged |
| EXP-02 | P1 | Expense 5, 5.25, 5.1234, 5.125, zero/negative | Policy audit existing amount scale; money 2dp unless approved, invalid rejected |
| EXP-03 | P0 | Wrong-branch/no/unauthorized cash box; invalid category | Rejected, unchanged |
| EXP-04 | P1 | Expense edit/delete if supported | Confirm matching adjustment and authorization; never orphan cash movement |
| FIN-01 | P1 | Exchange rate 157.25 vs 157.1234, 157.12345 | Policy audit rate model/serializer/UI; no silent loss; verify invoice snapshot and computed value |
| FIN-02 | P1 | Catalog/tax/commission rates at 2 and 4 places | Domain rules documented and verified; no blanket 4dp migration |
 
## G. Reports, reminders, notifications and printing

| ID | Priority | Steps / input | Expected |
|---|---|---|---|
| RPT-01 | P0 | Execute UC-08 sequential baseline; check sales/purchases/stock/debts/expenses/cash | Net sales 65, purchases 90, both debts 0, stock 5, cash -30 |
| RPT-02 | P0 | Historical scenario sale gross 42, confirmed return 28, paid 10, no refund | Net 14, remaining 4; not 32 |
| RPT-03 | P0 | Gross 30.37, pay 25, return 10.12 and refund 4.75 | Net total and paid 20.25; remaining 0, statements correct |
| RPT-04 | P1 | Average purchase/sale price: 1×10.1234, 3×22.3470 | If quantity-weighted contract, exact average 19.2911; verify min 10.1234, max 22.347, unit display |
| RPT-05 | P1 | Return one price line, fully return all quantities, draft excluded | Net qty and weighted average use confirmed returns; no divide by zero, appropriate blank |
| RPT-06 | P1 | Filter date from/to, branch, item, customer/supplier, rep, status; no records | Correct result set, timezone/date boundaries, empty state |
| RPT-07 | P1 | Customer/supplier statements with opening balance and dated invoices/payments/returns/refunds | Running/closing balances reconcile; no duplicate entries |
| RPT-08 | P0 | Unpaid/partial/paid/refunded invoice badges and report counts | Net remaining drives debt; confirmed returns only; no false unpaid count |
| RPT-09 | P1 | Dashboard zero vs populated data; charts in AR/EN | Empty state when appropriate; totals align with report |
| NOT-01 | P0 | Due dates yesterday/today/+1/+7/+8/missing and paid invoice | Correct bucket; paid ignored; details and total count consistent |
| NOT-02 | P0 | Supplier partial payment, refund and fully settled invoice | Count decreases when remaining reaches 0 |
| NOT-03 | P0 | Stock latest 0 vs prior positive; warehouse A 0, B positive | Correct latest-per-warehouse out-of-stock count; no stale event duplicate |
| NOT-04 | P1 | Reminder generation/due fields and date filtering | Verify schedule and no duplicate reminder; avoid external notifications from test |
| PRINT-01 | P0 | Cash purchase/sale, credit invoice print, payment and refund receipts in AR/EN | Correct document number, date, party, box, units trimmed, totals 2dp, layout, readable print/PDF |
| PRINT-02 | P0 | Open print/receipt twice, unauthorized/other-tenant invoice | Read-only, no new movements, denied unauthorized |
| PRINT-03 | P1 | Decimal multi-line and partial-return allocation | Stored invoice/return totals authoritative; visible line discrepancies flagged, no integer widthratio rounding |

## H. Isolation, robustness, deployment

| ID | Priority | Steps / input | Expected |
|---|---|---|---|
| SEC-01 | P0 | Org A lists/details every module, attempts org B IDs via GET/POST/PATCH/confirm/print | Scoped authorization, no cross-tenant data or writes |
| SEC-02 | P0 | Ordinary user directly calls admin/user endpoints and price override | Access policy enforced, no elevation |
| SEC-03 | P0 | Invalid JWT and inactive org on all custom endpoints | Denied, no leaks |
| SEC-04 | P1 | User-entered invoice/notes/item text with HTML; logs | Safely escaped, no script injection or leaked secrets |
| SYS-01 | P0 | Invalid input/failure during invoice/return/payment | Atomic rollback of invoice, stock, cash, refund |
| SYS-02 | P0 | Apply four migrations on staging copy with old records | Existing totals/quantity/2dp values preserved; 4dp new fields work |
| SYS-03 | P0 | Clean dependency install, manage.py check, migration drift, Django full test, frontend build/tests | No unexpected failures; capture outputs and warnings |
| SYS-04 | P0 | Create backup, restore to separate DB, verify sample totals/counts/migrations/media | Recoverable data; no impact on live |
| SYS-05 | P1 | Repeated reload, pagination/search after filter, RTL/LTR switch, narrow view | Stable UI and no stale page or duplicate submission |
| SYS-06 | P1 | Existing client-data-shaped synthetic/authorized safe copy, legacy prices and missing payments | No regressions; verified handling per balance/receipt policy |
| SYS-07 | P0 | Client release dry run incl. launcher, environment preservation, version check | Correct code and exact target DB; rollback plan, owner signoff |

## I. User interface (added 2026-12-20)

| ID | Priority | Steps / input | Expected |
|---|---|---|---|
| UI-01 | P1 | Open every page in Arabic and English | Brand theme applied (paper background, teal primary buttons, Inter/Tajawal fonts); no black primary buttons; RTL/LTR correct |
| UI-02 | P1 | Trigger success, validation warning and server error (e.g. confirm a return on an unapplied invoice) in Arabic | One toast each, top-center, correct color; server text in Arabic (e.g. "يجب اعتماد فاتورة المبيعات الأصلية أولًا."); never raw JSON or `["..."]` |
| UI-03 | P1 | Delete a draft transfer; execute a transfer | Shared confirmation dialog with Cancel and Delete/Execute; Cancel changes nothing |
| UI-04 | P1 | Save a purchase payment | Success dialog; OK opens the receipt print window (not blocked) |
| UI-05 | P1 | Print every receipt type in AR/EN, offline | Arabic in Tajawal, numbers in Inter; 4dp unit prices preserved; layout fits the client printer |
| UI-06 | P2 | Dashboard "Top selling items" in AR/EN | Bars visible, quantity at bar end, Arabic names readable |
| UI-07 | P2 | Window narrower than 992px | Known gap KI-23: sidebar hidden; after phase 2 a ☰ menu must give navigation, language and logout |
| UI-08 | P2 | Search all Arabic UI text for feminine address | None (اختر/حدد/تأكد/هل تريد/هل أنت متأكد) |

## Automation plan
- Django test cases for rounded input, services, atomicity, serializer negative cases, isolation, return cumulative rounding and migrations; use TransactionTestCase/concurrent sessions when examining locks. Assert Decimal values, cash ledger count and stock snapshots.
- Frontend Jest tests for shared decimal helper, rounding/formatting, payload construction and modal refund rules. Browser E2E tests for invoice workflow in both locales (choose tooling after inspecting repo).
- Use synthetic fixtures with reference math and explicit expected state after each step. Test actual UI errors and direct API validation. No production DB fixtures.
- Implemented so far (2026-12-19/20): `notifications/tests.py` (13), `sales/tests.py` (25), `returns/test_sales_returns_decimal.py` (16), `purchases/tests.py` (24), `returns/test_purchase_returns_decimal.py` (13) plus pre-existing returns/inventory/damages/expenses tests — 140 total. Frontend Jest: `invoiceStatus.test.js` (5), `notify.test.js` (7), `serverMessages.test.js` (5). Not automated yet: transfers, damages edge cases, reports, concurrency, browser E2E.
- Review all matrix rows; add evidence in TEST_RESULTS, then update CURRENT_STATE. Coverage is not complete until all prioritized cases actually pass or are explicitly deferred.
