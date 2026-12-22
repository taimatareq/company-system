# Architecture

## Flow
```text
React pages / i18next / receipt print actions
       -> apiFetch + JWT -> Django REST views/routers -> serializers
       -> domain services + authorization + atomic DB transactions
       -> PostgreSQL models (invoices, items, stock snapshots, cash, returns)
       -> API reporting/balances/notifications -> frontend
Django templates -> authenticated HTML receipt / invoice -> browser print/PDF
```

Application code is organized in Django apps at repository root and CRA frontend at `frontend/`. Verify actual settings package, URL registrations and installed apps.

| Area | Likely source/observed entry points |
|---|---|
| Authentication | users/, organizations/, auth.User; LoginPage.jsx, apiFetch in frontend/src/api; JWT token endpoints |
| Layout / languages | frontend/src/App.js, Layout.jsx, i18n.js, pages/AdministrationPage.jsx |
| Masters | branches/, warehouses/, items/, customers/, suppliers/, pos/; page counterparts |
| Purchases | purchases/models.py, serializers.py, services.py (PurchaseService.create_invoice, get_purchase_invoice_balance), views.py, admin.py; PurchasesPage.jsx, PurchaseInvoiceDetailPage.jsx, PurchasePaymentsPage.jsx |
| Sales | sales/models.py, serializers.py (invoice creation), views.py, admin.py; SalesPage.jsx, SalesInvoicesPage.jsx, SalesInvoiceDetailPage.jsx, SalesPaymentsPage.jsx |
| Returns | returns/models.py, serializers.py, services.py (confirm_sales_return, confirm_purchase_return, calculate_*_return_totals), views.py; SalesReturnsPage.jsx, PurchaseReturnsPage.jsx |
| Stock | inventory/models.py, inventory/services.py:get_latest_quantity, stock_transfers/, damages/ |
| Cash | cashboxes/models.py; CashBox, CashBoxTransaction, payment/refund relations |
| Other finance | finance/ (ExchangeRate), expenses/, reminders/ |
| Reports / alerts | notifications/views.py, sales/views.py and purchases/views.py, report endpoints; AveragePriceReportPage.jsx; Layout.jsx badge |
| Numbers | frontend/src/numberUtils.js; decimal.js; rounded DRF field(s); purchases/templatetags/purchase_numbers.py |
| Print | purchases/templates/receipts/, sales/templates/receipts/, templates/invoices/sales_invoice_print.html |

## Boundaries
- Serializer validates fields and business permissions before irreversible work. Service writes invoice, stock, payment and cash entry in a single transaction; avoid duplicating posting in views/UI.
- Backend is authoritative for totals, status, available quantities, rate and authorization. UI estimates are not authority.
- Inventory snapshot stores resulting quantity after each movement. Get latest by warehouse/item, latest operation_date then id; historical entries are not individual deltas.
- Receipt endpoints render stored financial values, not new computations that reprice historic invoices. For a line subtotal use exact multiplication, not Django widthratio (integer rounding).
- Reports and notifications obtain net values using consistent balance helpers. Avoid independently recreating gross-only sums.
- Auth: organization membership controls organization-scoped access; roles/price override permissions distinct from Django staff/superuser.
- Current client launched through Windows BAT/manual local services. Docker and AI-agent integration were explored on feature branches; verify whether present/active before using.

## Frontend UI layer (added 2026-12-20)
```text
App.js
  ├─ styles/app.css          legacy styles (keep class names)
  ├─ @fontsource/*           self-hosted fonts (offline)
  ├─ styles/theme.css        EMESA brand layer, imported AFTER app.css, overrides it
  ├─ <AppToaster/>           the only place messages render (react-hot-toast)
  ├─ <DialogHost/>           renders confirmDialog() requests
  └─ <Layout/>               sidebar (glass brand, menu, footer: language + logout) + page
pages/*  ──notify.*()──────────> AppToaster   (translated by serverMessages when Arabic)
pages/*  ──await confirmDialog()──> DialogHost → ConfirmModal
receipt windows ──withSystemFonts(html)──> document.write (fonts injected)
```

| File | Role |
|---|---|
| `frontend/src/styles/theme.css` | Brand tokens (`--emesa-*`) and overrides for cards, buttons, inputs, tables, modals, toasts, sidebar. Edit here, not scattered in pages. |
| `frontend/src/notify.js` | `notify.success / error / warning / info / apiError / dismiss`; `formatApiError(data, fallback)` turns DRF bodies into readable lines; translates server text when the UI is Arabic. |
| `frontend/src/serverMessages.js` | `translateServerMessage` / `translateServerText`: exact English→Arabic table, regex patterns for messages with values, Arabic labels for DRF field names. |
| `frontend/src/confirmDialog.js` | `await confirmDialog({ message, title, confirmLabel, danger })` → `true/false`. Replaces `window.confirm`. |
| `frontend/src/components/common/AppToaster.jsx`, `DialogHost.jsx` | Mounted once in App.js. |
| `frontend/src/components/common/DateInput.jsx` | Use instead of `<input type="date">` / `type="datetime-local"` (2026-12-22): same value format and `onChange(e.target.value)`; themed calendar rendered in a portal; Arabic month names, Saturday week start. |
| `frontend/src/components/common/AlertModal.jsx` | Legacy API kept: shows a toast and closes immediately; with `requireAction` it renders a dialog (used when OK must trigger something, e.g. opening a print window). |
| `frontend/src/components/common/ConfirmModal.jsx` | The single confirmation dialog look (`danger`, `confirmLabel`). |
| `frontend/src/receiptFonts.js` | `withSystemFonts(html)` injects Inter/Tajawal `@font-face` into receipt HTML before writing it to a blank window. |
| `frontend/src/invoiceStatus.js` | `isFullyReturned(invoice)`, `invoiceStatusKey(invoice)` for the display-only "fully returned" label. |

### Definitions
- **Brand tokens**: CSS variables in theme.css. Palette: paper `#f3f4f0` (page background), ink `#10151f` (text), teal `#0e7885` / teal-deep `#026974` (primary actions, links), gold `#c98a2c` (warnings, eyebrows), danger `#b42318`. Radii: 2/4/6px; buttons `--emesa-radius-btn` 6px.
- **Fonts**: Inter (Latin text, numbers), Tajawal (Arabic), Space Grotesk (headings), JetBrains Mono (small uppercase labels). All from `@fontsource`, no internet needed.
- **Button roles**: primary = teal (add/save/confirm), secondary = white outlined (cancel/back/export/print/pagination), edit = light teal, danger = red. Disabled = grey, not clickable.
- **Notification (toast)**: non-blocking message, top-center, colored edge by type: teal success, red error, gold warning, dark info. Same text twice replaces instead of stacking.
- **Confirmation dialog**: blocking question with Cancel + Confirm; red when the action is destructive.
- **Server message translation**: English API text → Arabic in the UI only; unknown messages pass through unchanged.
- **Fully returned**: display label for invoices with `total_returned > 0` and `net_total <= 0`; stored status is not changed.

### Conventions for new UI code
- Use `notify.*` for every message and `confirmDialog` for every question. Do not use `alert()`, `window.confirm()` or import `react-hot-toast` in pages.
- Pass API error bodies to `notify.apiError(data, fallback)`, never `JSON.stringify(data)`.
- Arabic text addresses the user in the masculine form (اختر، حدد، تأكد، هل تريد).
- Charts: convert API Decimal strings with `Number()` for plotting only; force LTR on numeric labels inside RTL pages.
- Receipt windows: wrap HTML with `withSystemFonts` before `document.write`.
