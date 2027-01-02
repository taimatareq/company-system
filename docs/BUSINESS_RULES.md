# Business rules

The following are intended/previously observed behavior. Where code does not implement them, record a gap and ask before changing policy.

## Master data and authorization
- Organization owns branches, warehouses, items, customers/suppliers and other tenant records. Every linked ID must be authorized server-side. Branch warehouse must belong to selected branch; purchase service accepts main warehouse within organization. Sales branch/main-warehouse eligibility needs verification.
- Cash boxes belong to branches; cash settlements require a valid cash-type box in the invoice branch. Prevent mismatched or cross-tenant relationships.
- Items may be products (stock tracked) or services (no stock movement). Preserve unique item codes and catalog pricing/override policies.
- Company administrator can manage permitted accounts within company, not system administrators. Only explicitly approved accounts receive broad company access. Disabled users cannot sign in or continue authorized actions. Do not trust role/privilege fields from client.
- Sale price is catalog retail price for users without override permission; authorized override must be validated. Verify catalog precision/defaults and tax/commission logic before altering.

## Invoices and settlements
| Operation | Inventory | Cash | Debt/status |
|---|---|---|---|
| Cash purchase | +product quantity | Out once, invoice USD total | Paid |
| Credit purchase | +product quantity | None on creation | Unpaid; due date required |
| Supplier payment | None | Out once | Partial or paid as remaining decreases |
| Cash sale | -product quantity | In once, invoice USD total | Paid |
| Credit sale | -product quantity | None on creation | Unpaid; due date required |
| Customer payment | None | In once | Partial or paid as remaining decreases |
| Confirm purchase return | -returned product quantity | In only actual supplier refund | Reduces payable |
| Confirm sales return | +returned product quantity | Out only actual customer refund | Reduces receivable |
| Transfer | Source -, destination + | None | Total quantity conserved |
| Damage | -damaged stock | No automatic cash assumption | Record reason |
| Expense | None | Out once | Recorded expense |
 
Services have no stock change. Purchase service does not currently impose sufficient cash balance at purchase; the owner said cash sufficiency is not required for current testing. Do not add a restriction without approval. Verify other cash operations independently. New invoice quantities are positive whole numbers (legacy stock may have fractional snapshots); do not round fractional quantities into integers. Prevent overselling and invalid stock deductions; combine duplicate item rows for stock checks. A successful operation should post once, not on every reload/print.

Sales invoice discount (owner decision 2026-12-22): one discount per sales invoice, an amount in USD or a percent of the subtotal (`discount_type` none / amount / percent, `discount_value` up to 2 places). Subtotal = lines rounded once; discount USD = amount, or subtotal x percent, rounded once; discount SYP = discount USD x invoice rate, rounded once. The discount must be above zero and below the subtotal (percent below 100). `total_amount_usd` / `total_amount_syp` are the amounts after discount, so debt, cash sale settlement, payments limit, notifications and statements use the discounted total. A sales return gives back each line's share of the discount (see DECIMAL_PRECISION); returning everything gives exactly the discounted total. Item price reports (min / max / average price per item) still show line prices before the invoice discount. Purchases have no discount yet.

Item names (owner decision 2026-12-29): `name` is the Arabic name (required), `name_en` the English name (optional). Wherever an item is shown (screens, reports, receipts, printed invoices, messages) it appears as "Arabic - English", or the Arabic name alone when there is no English name.

## Financial definitions (USD; equivalent SYP invoice value separately)
```text
gross_total = stored original invoice total
total_returned = sum(confirmed return totals)
total_paid = original automatic payment + valid manual payments
total_refunded = sum(confirmed linked refunds)
net_total = gross_total - total_returned
net_paid = total_paid - total_refunded
remaining = max(0, net_total - net_paid)
refundable = max(0, net_paid - net_total)
```
Legacy cash invoices may not have payment rows; existing balance helper treats them as gross paid. Do not fabricate a cash movement where no original verified payment exists. Payment receipts must distinguish original vs current balances. Never allow manual overpayment, negative/zero payment, unrelated box, or manual payment for already settled cash invoices; verify both modules.

Credit status: unpaid if no net payment and positive remaining, partial if some payment and positive remaining, paid if fully settled. Zero-net edge case (decided 2026-12-19): an unpaid credit invoice fully covered by confirmed returns has no remaining debt and keeps stored status `paid`; the UI displays "Fully returned / مرتجعة بالكامل" whenever `total_returned > 0` and `net_total <= 0` (`frontend/src/invoiceStatus.js`, display only, applies to sales and purchases). Applied invoices are not freely editable/deletable. Correct via documented returns/reversals, not direct database edits.

## Return lifecycle
1. Choose original applied invoice; use original line IDs, historical price/rate, returned quantity and reason. Draft can be edited/deleted; draft changes no stock, cash or debt.
2. Remaining return quantity = original quantity minus prior **confirmed** return quantities. Validate duplicates, service treatment, organization and invoice ownership. Purchase return needs stock available.
3. Preview recalculated value from cumulative exact return amounts, less prior booked return totals; verify legacy rounding.
4. At confirm, lock/revalidate, recompute; make stock and financial changes exactly once atomically. Confirmed records immutable; reject second confirmation.
5. Compute actual cash refund based on net paid versus new net invoice total and prior refunds. Fully paid cash returns require cash refund for returned value; unpaid credit return simply reduces debt. Part-paid credit can require no refund or partial refund when returned value exceeds unpaid debt. Cash box required only when refund > 0. A purchase refund is money received from supplier; sales refund money paid back to customer.
6. Sales existing refund formula can settle previously refundable amounts; purchase logic may limit refund to newly created entitlement. Audit and preserve distinction until owner confirms rules for legacy overpayment.
7. Refund receipt is available only when confirmed return has actual refund transaction(s). No extra financial entry on opening/printing.

## Stock
- Stock row per event holds cumulative quantity for warehouse/item, e.g. 43 -> sale 40 -> sales return 42. Latest quantity determines available stock; don't SUM historical quantities.
- Transfer must use distinct valid warehouses, source availability, paired postings; preserve overall total. Current behavior: a **draft** may be saved even when a quantity exceeds source stock (UI warns, does not block); **execute** re-checks each line against the latest source quantity inside one atomic transaction and rejects the whole transfer if any line is short, so nothing moves. Owner decision (2026-12-21): keep allowing such drafts; the UI asks for confirmation before saving a draft with a shortage (KI-26). Damage records a positive **whole** quantity (owner decision 2026-12-21, KI-29) and reason; don't assume valuation rules.
- Validate current quantity under concurrency; a row-level lock on the invoice alone does not prevent two independent sales of same available stock.

## Rates, decimals, presentation
Unit prices and costs must be greater than zero (owner decision 2026-12-21, KI-24): sales check the final price, whether typed or taken from the item's retail price; purchases check the USD cost; a value that rounds to 0.0000 is rejected. Historic invoices are not changed.

Master data with history cannot be deleted (KI-28): customers, suppliers, branches, cash boxes, expense categories (and, as before, warehouses and items) return 400 while any related record exists. Deactivate or rename instead.

Users and passwords (2026-12-21, KI-04/KI-30): `is_staff` and `is_superuser` are never accepted from the API. System and company admins may create, edit and deactivate the users they can list, but a company admin cannot modify a system administrator, and nobody can deactivate himself. Everyone changes his own password from the profile page by entering the current one. An administrator may set a new password for another user (for a forgotten password), never for himself; he cannot see passwords; the action is recorded in the Django admin log. Google accounts have no password. Passwords must pass Django's validators (8+ characters, not only digits, not common, not similar to the account). No forced change at next login (owner decision). Google sign-in is refused by the server (403) as well as hidden on the login page (2026-12-22).

See DECIMAL_PRECISION.md. Invoice rate snapshot must remain historical when rates change. Purchases (since d4f2bd4) and sales derive the SYP unit value on the server from the USD unit and the invoice exchange rate; any SYP value sent by the client is ignored. All USD/SYP unit/total computations exact and consistent with persisted values. Money settlement is USD 2dp; only displayed unit prices trim trailing zeros. Keep number direction readable in Arabic and English.

## Reports and notifications
- Use net quantities after confirmed returns and net monetary totals. Exclude draft/unapplied documents.
- Debt counts/amounts use balance definitions, not just status. Customer due buckets: no due date, overdue, today, within next 7 days, later; detail alerts focus overdue/today/soon; verify UI exact grouping.
- Supplier debt uses purchase balance helper. Out-of-stock uses latest stock snapshot per warehouse/item <= 0. Badge total is counts of qualifying invoices and stock entries (not dollar amounts).
- Weighted average price: verify implementation (net quantity basis); rows with zero net quantity must not divide by zero. Min/max/filter semantics must match intended report.
