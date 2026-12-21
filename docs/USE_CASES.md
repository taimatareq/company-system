# Use cases and user acceptance workflows

All examples use synthetic users and data in a disposable database. Use the UI first, then compare API/DB state and receipts. The following flows are intended behavior; historical execution is recorded separately.

## UC-01: Start system, sign in, manage accounts
- Open backend/frontend; login with assigned local account. Check dashboard and language switch. Administrator creates a test user with valid email, password, authorized company role and active status; user logs in.
- Deactivate from a separate admin account; login/access denied; reactivate and retry. Update authorized user profile; verify no self-disable or privilege escalation. Google sign-in disabled for current client.
- Alternative: invalid credentials, inactive membership, browser auto-filled fields, token expiration. No access to other company's data.

## UC-02: Set up operational data
- Administration: create branch B, two warehouses W1/W2, cash box C linked to B, a supplier S, customer U, sales representative, optional POS station, and expense category. Set positive exchange rate (e.g. 157 SYP/USD). Record initial balances.
- Items: create unique-code product P and service SV; set retail/wholesale and other required attributes. Product begins at zero. Verify list/search/selectors and branch filters. Service must not require stock.
- Alternatives: duplicate code, invalid required data, unauthorized organization, wrong branch, invalid rate.

## UC-03: Purchase and supplier settlement
- Select supplier, branch, warehouse, item, positive whole quantity, USD unit cost and rate, then cash or credit.
- Cash: select valid cash box; confirm once; invoice paid; stock increases; matching automatic payment and withdrawal. Credit: choose due date; no immediate cash movement; payable increases.
- Open invoice detail, print cash invoice or invoice report. For credit select debt invoice in payment page; enter valid payment + date + cash box; partial/full status updates; print disbursement receipt; remaining reduced.
- Alternatives: missing box/due date, incorrect warehouse, zero/fractional/negative quantity, overpayment, more than four unit digits (round instead of rejecting applicable valid prices).

## UC-04: Sale and customer settlement
- Select customer, warehouse/branch, optional rep, product(s)/service(s), valid prices and quantity; user price override permission determines whether editable.
- Cash: select box, confirm; receives total once; paid. Credit: due date, unpaid. Product stock decreases; service does not affect stock. Print invoice.
- Customer payment: enter a partial or final amount on credit invoice; cash deposit once; payment receipt and net remaining match.
- Alternative: insufficient stock, incorrect branch, disabled user, unauthorized override, invalid payment.

## UC-05: Return sales or purchases
- Choose original invoice; see original quantities, confirmed returned quantities, available quantities and original unit costs/prices. Set quantity/reason, save draft. Draft may be edited or deleted without side effects.
- Preview new return total, original/net invoice total, net paid, new remaining and refundable. If positive actual refund, select appropriate branch cash box. If zero no cash box necessary. Confirm once.
- Sales: stock restored, cash out only when refund required. Purchase: stock reduced, cash in if supplier refunds. Confirmed return cannot be edited/deleted/confirmed again. Print actual refund receipt if present. Original invoice stays as historical record.
- Alternatives: more than remaining return quantity, wrong invoice item, purchase return insufficient stock, stale draft, repeat click, insufficient authorization.

## UC-06: Inventory, transfers and damaged stock
- Inspect balance and movement history by warehouse and item. Transfer positive quantity from W1 to W2; confirm per UI. Source decreases, destination increases, company sum unchanged.
- Damage positive quantity with reason, check reduced stock. No duplicate stock event. Filter item, date, warehouse.
- Alternatives: same warehouse, service, insufficient quantity, invalid amount. Verify current domain quantity policy before expanding fractional stock support.

## UC-07: Cash boxes, expenses, reports and reminders
- Review cash history including linked source document, date, type, amount; reconcile opening plus deposits less withdrawals. Create expense category then expense with USD amount, branch, box, date and notes; cash out once.
- Check dashboard charts, sales/purchase reports, outstanding debts, stock, average prices, customer and supplier statements. Apply filters, verify no extra tenant data.
- Check notifications before and after payments/confirmed returns; overdue, today, next seven days and out-of-stock. Empty report is legitimate with no matching records.

## UC-08: Client acceptance scenario (original practical integer-price flow)
Derived from December 7 acceptance checklist. Begin zero P stock in both warehouses. Ignore tax/discount; use same box. Record opening cash balance C0; adequate purchase cash balance is not a requirement for this scenario. Test in isolated DB.

| Step | Action | Expected P in W1/W2 | Expected debts (supplier/customer, USD) | Cash delta from C0 |
|---|---|---|---|---:|
| 1 | Configure test branch/warehouses/box/rate; create supplier, P, customer | 0 / 0 | 0 / 0 | 0 |
| 2 | Credit purchase 10 × 10 = 100; due date | 10 / 0 | 100 / 0 | 0 |
| 3 | Pay supplier 40 | 10 / 0 | 60 / 0 | -40 |
| 4 | Credit sale 4 × 15 = 60; due date; print | 6 / 0 | 60 / 60 | -40 |
| 5 | Receive 20 from customer | 6 / 0 | 60 / 40 | -20 |
| 6 | Create and sell service SV for 20 cash | 6 / 0 | 60 / 40 | 0 |
| 7 | Confirm sales return 1 × 15, no refund | 7 / 0 | 60 / 25 | 0 |
| 8 | Confirm purchase return 1 × 10, no refund | 6 / 0 | 50 / 25 | 0 |
| 9 | Receive remaining 25; pay supplier remaining 50; print | 6 / 0 | 0 / 0 | -25 |
| 10 | Transfer 2 from W1 to W2 | 4 / 2 | 0 / 0 | -25 |
| 11 | Damage 1 in W1 | 3 / 2 | 0 / 0 | -25 |
| 12 | Record expense 5 | 3 / 2 | 0 / 0 | -30 |

Final reconciliation: product stock 5 (3+2); net purchases $90; net sales $65 including service; cash delta -$30 (=65-90-5), not an accounting profit/loss. Both debts zero. Separate cash-purchase/sale refund tests from this baseline.

## UC-09: Decimal regression scenario (priority)
- Reproduce purchase bug using 22.35 at 157. Save and validate without 3508.9500000000003 rejection.
- Use up to 4 decimal places or more input that rounds, whole prices and multiple lines; confirm saved unit prices, exact converted prices, aggregate cents, payment, cash movement, on-screen and printed representations.
- Repeat in credit invoices, partial payments, cash and credit returns, weighted reports and statements. See TEST_CASES and DECIMAL_PRECISION for fixtures/expected results.
- Audit other monetary/quantity fields individually (items, rates, taxes, commissions, expense, cash, transfers, damages). The price change does not automatically change those contracts.

## UC-10: Handover and ongoing support
Take safe backups, record acceptance evidence, unresolved cases and release version. Obtain approval before updating client or altering data. Never perform test cleanup based solely on date or guessed ID. Keep documentation and actual code aligned.
