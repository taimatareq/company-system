# API reference — observed routes and contracts

Base development URL: `http://127.0.0.1:8000/api`. Frontend uses apiFetch; inspect router URLs, pagination, serializers, and authentication before using other paths. Routes below are evidenced in excerpts or past work; don't treat unlisted endpoints as nonexistent. Paths with inferred pattern must be verified against urls.py.

| Path (relative to /api) | Method / purpose |
|---|---|
| /token/ | POST local JWT login (verify refresh path) |
| /users/me/ | GET current user, role/profile |
| /users/ | GET users the admin can manage; POST create (system/company admin; `is_staff`/`is_superuser` ignored; password validated) |
| /users/ID/ | PATCH edit/deactivate (system/company admin; not a system administrator; not self-deactivation) |
| /users/me/change-password/ | POST `{current_password, new_password}`; own password (2026-12-21) |
| /users/ID/set-password/ | POST `{new_password}`; admin sets another user's password, not his own (2026-12-21) |
| /customers/ID/, /suppliers/ID/, /branches/ID/, /cashboxes/ID/, /expense-categories/ID/ | DELETE returns 400 while related records exist (2026-12-21) |
| /items/, /customers/, /suppliers/, /branches/, /warehouses/ | GET list; verify POST/PATCH CRUD permissions |
| /warehouses/by-branch/?branch=ID | GET warehouse choices (admin JS) |
| /items/price/?item=ID | GET price (admin JS) |
| /pos/ | GET/POST POS stations; /pos/ID/ PUT in frontend |
| /sales-invoices/ | GET list; creation endpoint verify router |
| /sales-invoices/ID/ | GET detail |
| /purchase-invoices/ | list/create; verify routing |
| /purchase-invoices/ID/ | GET detail |
| /reports/average-sale-price/ | GET, item/date_from/date_to/customer |
| /reports/average-purchase-price/ | GET, item/date_from/date_to/supplier |
| /notifications/ | GET badge summary and debt details |
| Return viewset detail /confirm/ | POST, optional cash_box_id if no refund; verify sales/purchase router prefix |
| Return viewset detail /refund-receipt/?lang=ar | GET confirmed refund receipt HTML; valid ar/en |

Other payment, cash, expense, inventory, transfer, damage, reminder, full report, and invoice/receipt paths: derive from active urls.py/router and frontend API calls. The agent should add a verified endpoint table after inspection; do not invent URLs.

## Items (2026-12-29)
`/items/` fields include `name` (Arabic, required, trimmed), `name_en` (English, optional) and read-only `display_name` ("Arabic - English"). Read-only item names in other responses (`item_name`, `name` in warehouse items, reports, receipts) are the display name.

## Purchase create request
Observed serializer and network payload: integer related IDs, date ISO, items list. Example values synthetic. Use decimal strings (unit values are rounded to 4 places).
```json
{
  "branch": 3,
  "warehouse": 6,
  "supplier": 7,
  "cash_box": 9,
  "exchange_rate": 8,
  "invoice_date": "2026-12-19T12:00:00Z",
  "payment_type": "cash",
  "due_date": null,
  "status": "paid",
  "items": [
    {"item": 63, "quantity": "30", "unit_cost_usd": "22.347", "unit_cost_syp": "3508.479"}
  ]
}
```
For credit, specify due_date and no box; server sets unpaid. Since d4f2bd4 `unit_cost_syp` is optional and ignored: the server computes it from `unit_cost_usd` and the invoice exchange rate. Negative `unit_cost_usd`, an empty `items` list and a missing/unknown `exchange_rate` return 400. Sales fields use customer, optional rep, unit_price_usd/syp; sales serializer computes actual price/rate with permissions. Sales discount (2026-12-22): optional `"discount_type": "none" | "amount" | "percent"` and `"discount_value": "2.41"` (decimal string, 2 places; ignored for none). Read-only in responses: `subtotal_usd`, `subtotal_syp`, `discount_amount_usd`, `discount_amount_syp`; `total_amount_usd` / `total_amount_syp` are after discount. Errors (400, field `discount_value`): "Discount must be greater than zero.", "Discount percent must be less than 100.", "Discount must be less than the invoice total." Do not assume all other keys identical.

## Validation and response expectations
- Error messages are returned in English. The React UI shows them through `notify`, which formats DRF bodies (`formatApiError`) and translates known messages to Arabic (`frontend/src/serverMessages.js`). When adding a backend message, add its Arabic entry there.
- Missing/invalid field -> structured 400; unauthorized/inactive tenant -> 401/403 or scoped 404 as applicable; no writes on error. Never rely only on a generic "Failed to create invoice" toast; expose useful field validation.
- Cash: valid same-branch cash-type box, credit: due date. Quantity integer >0. Normalize valid numeric input to unit 4dp before enforcing precision; totals 2dp. Reject nonnumeric, nonfinite, overflow, out-of-tenant IDs, insufficient stock.
- Payment: invoice, cash_box, amount, payment_date, notes (verify serializer). Must be applied credit invoice, positive amount <= current remaining. Atomic lock/revalidation.
- Return confirm body: `{"cash_box_id": 9}` only when refund requires box; no box required for zero refund. Backend derives price/refund, never trust arbitrary client amounts.
- Return details recalculate draft totals with previous confirmed items; confirmed values read persisted. Confirmed receipt endpoint renders HTML after authorization and only for actual refunds.
- API response decimal representation may be strings; don't coerce into native floats. For lists, frontend often accepts array or `results` pagination.
- Audit reports and custom action URLs for tenant scope and authorization; see KNOWN_ISSUES.

## Verify from code
```cmd
git grep -n "router.register" -- "*.py"
git grep -n "apiFetch(" -- "frontend/src/*.js" "frontend/src/pages/*.jsx"
git grep -n "url_path=" -- "*.py"
```
Avoid real tokens or request dumps with customer information.
