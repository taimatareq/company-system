# Change log (historical handover)

Dates from reported development sessions. Entries do not assert that Git commits or deployment occurred unless confirmed.

## 2026-12-29 — Item names in Arabic and English (branch `feature/item-bilingual-names`, not released)
Owner decisions: the Arabic name is required and the English name optional; existing names are the Arabic names; both names are always shown together.
- `Item.name_en` (migration `items 0007`, adds the column only). `item_display_name()` / `Item.display_name`: "Arabic - English", or the Arabic name alone (same text twice shown once). API: `name`, `name_en`, read-only `display_name`; `name` is trimmed and required ("Arabic item name is required."), `name_en` trimmed.
- Shown with both names: item lines of sales, purchases, returns, damages, transfers, inventory (`item_name`), warehouse items, best sellers, average sale price, purchase price report, stock reports, cash sale / cash purchase / refund receipts, printed sales invoice, stock error messages and Django admin choices. Sorting stays by the Arabic name.
- Items page: "Arabic name" and "English name" fields and columns; search finds either name. Other pages use `frontend/src/itemName.js` `itemLabel()`.
- Not changed: the Django admin stock balance template still shows the Arabic name.
- Tests: `items/tests.py` (10), `frontend/src/itemName.test.js` (1).

## 2026-12-22 — Sales invoice discount (branch `feature/sales-discount`, not released)
Owner decisions: one discount on the whole sales invoice, an amount ($) or a percent; returns give back each line's share of the discount; sales only for now.
- `SalesInvoice`: new `subtotal_usd`, `subtotal_syp`, `discount_type`, `discount_value`, `discount_amount_usd`, `discount_amount_syp`. Migration `sales 0018` adds them and fills the subtotal of existing invoices with their total (no recorded amount changes).
- Totals stored and used everywhere are after discount (cash sale settlement, debts, payments, notifications, statements). Rounding in BUSINESS_RULES / DECIMAL_PRECISION.
- Returns: share of the discount applied to the cumulative return value; full return reconciles exactly in USD and SYP.
- Sales page: discount type + value under the lines, subtotal / discount / total after discount (calculation in `frontend/src/salesDiscount.js`, same rounding as the server); invoice details, printed invoice, cash receipt and refund receipt show the discount. Invoice creation errors now use `notify.apiError` (translated) instead of raw "field: message" text.
- Tests: `sales/test_discount.py` (14, incl. services), `frontend/src/salesDiscount.test.js` (12).
- Cash box transactions table: Type and Amount headers were swapped (KI-20), now match the cells.
- Return pages: the sales return confirmation message was shown as an error (red) and purchase return success messages as warnings; both now show as success.
- Due dates on the sales invoice details and notifications pages shown as DD/MM/YYYY like other dates (were YYYY-MM-DD).
- Invoice details print: the four total cards (subtotal, discount, totals) shrink to fit the paper instead of being cut off; Back and Print buttons are hidden on paper.

## 2026-12-22 — Client updated to v1.0.1
Done by the owner over AnyDesk following the update steps: backup first, old folder kept, 4 migrations applied (unit price fields widened), frontend packages installed. Post-update checks passed; client trial pending. See CURRENT_STATE item 4.

## 2026-12-22 — Client's manual edits carried into the code (v1.0.1)
Before updating the client, its installed files were compared with the repository. Two manual edits made on the client (2026-11-30) were not in the code and would have been lost:
- **Google sign-in refused by the server**: `users/views.py` `GOOGLE_LOGIN_ENABLED = False`; `POST /api/users/google-login/` returns 403 "Google login is temporarily disabled." (Arabic in `serverMessages.js`). The login page already hid the button. Test `GoogleLoginDisabledTests`.
- **Sidebar**: the "System administration" item (shown to superusers) removed from `Layout.jsx`, as on the client. The page itself is unchanged.
- Other client edits were already covered (user editing limited to admins; net debt in notifications; Google button hidden) or were formatting only.

## 2026-12-22 — Latin digits everywhere (client report)
- Client reported the SYP unit price on new invoices shown in Arabic-Indic digits (١٢٣). Cause: the field is a read-only `<input type="number">` filled by the page; Chrome/Edge display such values with the machine's digit settings (the page `lang` is already `en`). Sales and purchase SYP unit fields are now read-only text fields.
- All locale-dependent display pinned so the browser/Windows language no longer changes digits: 41 number `toLocaleString()` → `"en-US"` (1,234.56), 8 `toLocaleDateString()` + 2 date-time `toLocaleString()` → `"en-GB"` (22/12/2026), returns pages no longer use `ar-SY` dates. Statements, reports, dashboard, inventory, cash boxes, invoices lists/details, damages, expenses.
- Not changed: editable number fields still display what the user types; a value the page fills in (e.g. the item price after choosing an item) could still follow the client's Windows digit settings (KI-33).

## 2026-12-22 — Themed date picker
- The browser's own calendar (Chrome/Edge) cannot be styled, so `frontend/src/components/common/DateInput.jsx` draws its own: brand colors, Levantine Arabic month names (كانون الثاني…), week starting Saturday in Arabic / Sunday in English, month/year view (click the title), Today / Now, Clear (date filters), hour and minute selects for date-time fields, keyboard arrows / PageUp / PageDown / Escape, opens in a portal so modals don't clip it and flips above the field near the bottom of the screen. Shows dates as DD/MM/YYYY.
- Purchase form: separate warnings for a missing item, a quantity that is not a positive whole number (same text as sales) and a cost that is not above zero (new key `unit_cost_must_be_positive`); two English-only warnings (due date, invalid item) now translated.
- Drop-in for all 19 `<input type="date">` / `type="datetime-local"` in 12 pages: same value formats ("YYYY-MM-DD", "YYYY-MM-DDTHH:mm") and `onChange(e.target.value)`, so no page logic changed. Styles in `theme.css` ("Date picker"), keys `datepicker_*` in `i18n.js`. Tests: `DateInput.test.js` (7). Frontend total 26 passing.

## 2026-12-21/22 — Full pre-delivery check and fixes
Full check of every module before delivery (details and counts in TEST_RESULTS). New tests: `stock_transfers/tests.py`, `users/tests.py`, `cashboxes/tests.py` (master data, cash boxes, deletion safety), `sales/test_reports_receipts.py`, `purchases/test_reports_receipts.py`, `damages/test_api.py` (incl. POS station CRUD), `sales/test_zero_price.py`. The default CRA `App.test.js` (looked for "learn react") replaced by a login-form smoke test. Fixes from the findings, approved by the owner:
- **Security (KI-04)**: `is_staff` / `is_superuser` read-only in `UserSerializer`; a company admin could create a superuser.
- **User editing**: `UserUpdateView` allowed only `is_staff` (company admins got 403 when editing or deactivating). Now system/company admins, on the users they can list (shared `manageable_users`); a company admin cannot modify a system administrator.
- **Passwords (KI-30)**: `POST /api/users/me/change-password/` (current password required) and `POST /api/users/<id>/set-password/` (admin sets another user's password, not his own; logged with `LogEntry`). Password validators also applied at user creation. Profile page translated (was English-only) with a change-password card; users page has "Set new password".
- **Deletion safety (KI-28)**: `core/deletion.py` `ProtectedDeleteMixin` on customers, suppliers, branches, cash boxes, expense categories.
- **Zero price (KI-24)**: rejected on sales (final price) and purchases (USD cost).
- **Damages (KI-29)**: whole quantities only (serializer + damage form input step 1).
- Purchase creation errors now show the server reason (`notify.apiError`); toggling a user's status shows an error instead of failing silently. New server messages translated in `serverMessages.js`.

## 2026-12-21 — Stock transfer draft confirmation
- Owner decided drafts may exceed source stock (KI-26). `StockTransferFormPage.jsx` now asks for confirmation (`confirmDialog`) before saving a new or edited draft whose quantity exceeds the source stock shown; Cancel saves nothing. Execution behavior unchanged (server re-checks, atomic).

## 2026-12-20 — UI redesign, unified alerts, translations
Committed and pushed to `feature/ui-redesign`:
- `e182a0f` EMESA brand theme: new `frontend/src/styles/theme.css` (imported after `app.css`) with paper/ink/teal/gold tokens for cards, buttons, inputs, tables, modals. Fonts self-hosted through `@fontsource` (Inter, Space Grotesk, Tajawal, JetBrains Mono), installed with `--legacy-peer-deps`; the online Google Fonts import was removed so the client works offline. Login page redesigned (aurora background, decorative preview cards; Google sign-in hidden by `GOOGLE_LOGIN_ENABLED = false`). Sidebar brand "EMESA BUSINESS" shown as light glass; the floating language button moved to the sidebar footer next to logout.
- `d4a88bb` Dashboard "Top selling items" chart showed no bars: API Decimal quantities are strings; now converted with `Number()`. Quantity labels shown at bar ends (forced LTR on Arabic pages), Arabic item names drawn RTL, long names truncated with full name on hover.
- `6a31c0b` Printed receipts use the system fonts: `frontend/src/receiptFonts.js` injects the self-hosted Inter/Tajawal `@font-face` into receipt windows (`withSystemFonts(html)`), used by CashBoxes, SalesPayments, PurchasePayments and StockTransfers pages. The 7 receipt templates and `sales_invoice_print.html` list "Inter", "Tajawal" first, old fonts as fallback. Barcode labels unchanged.

Committed in `9635757`:
- Arabic wording switched from feminine to masculine address (31 lines, 8 files including two Django admin confirm templates).
- Unified alerts: `notify.js` (success / error / warning / info / apiError), `AppToaster.jsx` (single Toaster, top-center), `confirmDialog.js` + `DialogHost.jsx` (promise-based confirm). Converted 68 `alert()`, 2 `window.confirm()`, 51 `react-hot-toast` calls, `AlertModal` usages and 5 page success modals. Sales/Purchases now navigate to the invoice list right after the success toast. The purchase payment success message stays a dialog because its OK button opens the receipt print window (browsers block pop-ups without a click). Raw JSON errors are formatted as readable text (`formatApiError`).
- Server messages translated to Arabic in the UI: `serverMessages.js` (~150 exact messages from all Django apps + DRF defaults, regex patterns for messages with values, Arabic labels for common field names). Returns pages use `formatApiError` instead of `JSON.stringify`.
- Buttons: primary changed from ink (black) to brand teal with hover/active/disabled states, 6px radius (`--emesa-radius-btn`), focus ring; print and pagination buttons use the secondary (outlined) style; active filter chip is light teal.
- Tests: `notify.test.js`, `serverMessages.test.js` (frontend total 17 passing with `invoiceStatus.test.js`).
- Documentation added to the repository (this file, AGENTS.md, README.md, `.github/`, `docs/`), updated for all changes above; local user path replaced with `%USERPROFILE%`.

## 2026-12-19 (later) — Tests and fixes after the handover
All pushed to `feature/ui-redesign`:
- `70ea912` Committed the staged 4-decimal precision set described below.
- `85b73d2` `notifications/views.py`: removed a duplicated nested loop that multiplied counts; debts now use `get_sales_invoice_balance` / `get_purchase_invoice_balance`, only applied invoices, skips sales already `paid`; `get_due_status` helper; same response shape. 13 tests in `notifications/tests.py`. Owner decision: no new organization filters (single company).
- `6bba2fa` 25 sales tests (`sales/tests.py`) and 16 sales-return decimal tests (`returns/test_sales_returns_decimal.py`), covering SI-0081 equivalent (22.35 / 22.34 / 47.72, full reconciliation), payments, cash/stock posting. Fixed `SalesReturnViewSet.refund_receipt`: `returned_items = []` was defined only inside a language check, raising `UnboundLocalError` (introduced in 70ea912).
- `d4f2bd4` 24 purchase tests (`purchases/tests.py`) and 13 purchase-return decimal tests (`returns/test_purchase_returns_decimal.py`), covering PI-0057 equivalent (1050.31 / SYP 164898.04) and RET-02. Fixed: `unit_cost_syp` is now derived on the server from USD × invoice exchange rate, 4dp ROUND_HALF_UP; client value ignored (KI-07). Negative USD cost rejected; empty items rejected; missing/unknown exchange rate returns 400 instead of 500.
- `9dcb842` `frontend/src/invoiceStatus.js`: `isFullyReturned` / `invoiceStatusKey`; sales and purchase list/detail pages show "Fully returned / مرتجعة بالكامل" when `total_returned > 0` and `net_total <= 0`. Stored status unchanged.
- Full backend suite: 140 tests OK.

## 2026-12-19 — Sales decimal confirmation and handover
- Manual cash sale SI-0081 saved, receipt and cash deposit $92.41 verified; corresponding stock deductions observed.
- Decimal changes across sales, purchases, returns, templates and UI staged locally (33 files). Final sales print template diff removed older commented duplicate and formatted active line/total values. Notifications modification remained outside staged set. Commit/push not confirmed.
- Full program regression plan requested, especially two/four-decimal behavior.

## 2026-12-18 — Decimal support
- Purchase and purchase return unit scales widened to 4 places; sales and sales return unit scales likewise. Four migrations created, reviewed, and locally applied.
- Decimal arithmetic + shared formatting on frontend via decimal.js 10.6.0. Rounded backend input/converted values, consistent two-cent totals and cash amounts, cumulative return rounding. Receipt template filter trims trailing unit zeros. Sales refund receipt replaced widthratio integer subtotal.
- Reported 40 targeted tests passing each of two runs; cash purchase/three partial returns reconciled, rounded unit values verified, credit purchase + partial payment verified.
- Admin preview/calculation paths edited; complete admin posting not verified.

## 2026-12-16/17 — Purchase defect investigation
- Client purchase save error reproduced locally. Two-decimal DRF validation rejected genuine extra precision and JavaScript floating conversion 3508.9500000000003. A simpler-price control worked. Owner chose four-place unit prices, backend/front-end rounding and no trailing unit zeros.
- npm dependency conflict with CRA and i18next TypeScript peers worked around via legacy-peer-deps.

## 2026-11-30 to 2026-12-07 — Client update and testing
- UI redesign and local login; selected company account management, local permissions and Google sign-in disabled for client.
- Debt notification logic amended to use net returns/refunds/payments. Client manual cash/credit/return/cash reconciliation, account activation and reporting evidence; client guide and UAT checklist created.
- Reviewed one-time cleanup of identified test transactions and related records, verified remaining data; backups created. No generic cleanup policy.

## Earlier — Project evolution
- Django ERP/WMS modules and React UI; organization/SaaS foundations, JWT, Docker experiments; transfers, returns, damages, expenses, reminders/reports. AI assistant integration experiment on feature branch. Verify commit history for exact provenance.
