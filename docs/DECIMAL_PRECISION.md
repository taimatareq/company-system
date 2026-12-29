# Decimal precision contract

## Incident (December 16, 2026)
Creating purchase invoice failed with DRF: "Ensure that there are no more than 2 decimal places." Unit fields both USD and SYP originally accepted 2 places. Even legitimate 22.35 USD at rate 157 produced JS binary-float payload `3508.9500000000003` SYP, which was rejected. Some original unit prices also genuinely needed 3 or more decimals. The owner selected up to 4 places in frontend/backend, rounding extra digits, with integer display never showing .0000.

## Intended field scales

| Value | Storage / calculation |
|---|---|
| PurchaseInvoiceItem.unit_cost_usd, unit_cost_syp | DecimalField(max_digits=20, decimal_places=4) |
| SalesInvoiceItem.unit_price_usd, unit_price_syp | DecimalField(max_digits=20, decimal_places=4) |
| PurchaseReturnItem.unit_cost_usd, unit_cost_syp | DecimalField(max_digits=20, decimal_places=4) |
| SalesReturnItem.unit_price_usd, unit_price_syp | DecimalField(max_digits=20, decimal_places=4) |
| Invoice/return totals, payments, cash transactions, refund amount | Two decimal places, generally max_digits=18 (verify individual models) |
| Quantity | Existing DecimalField commonly 10,2; invoice creation validates positive whole units |
| Rate, retail/wholesale, tax, commission, expenses, transfer/damage fields | Not migrated by this change; audit individual fields and confirm correct domain-specific precision |

20 digits at scale 4 retains the original 16 integral digit capacity. No historic cents are lost merely by expanding scale; never rewrite stored historical amounts to reprice them.

## Rounding and arithmetic
Use explicit ROUND_HALF_UP. Round the unit USD input to 4; compute SYP from normalized USD and captured rate, round SYP to 4. Server is authoritative. Sales serializer recomputes SYP. Purchase service previously accepted the SYP sent by the frontend; since commit d4f2bd4 (2026-12-19) it derives `unit_cost_syp = (unit_cost_usd × exchange_rate.usd_to_syp).quantize(Decimal("0.0001"), ROUND_HALF_UP)` and ignores the client value. A missing or unknown exchange rate is a 400 validation error. Rate tenant ownership is not checked (single-company decision, KI-03). Send decimal strings, not unrounded JS numbers.
```python
from decimal import Decimal, ROUND_HALF_UP
UNIT = Decimal("0.0001")
MONEY = Decimal("0.01")
unit_usd = Decimal("22.347").quantize(UNIT, rounding=ROUND_HALF_UP)
unit_syp = (unit_usd * Decimal("157")).quantize(UNIT, rounding=ROUND_HALF_UP)
total_usd = sum(quantity * price for quantity, price in lines).quantize(MONEY, rounding=ROUND_HALF_UP)
```
- Round values beyond 4 places before DRF precision validation, using a rounded decimal field; validate invalid/nonfinite/overflow and negative input. Do not weaken range or permission validation.
- Round total **after summing exact line amounts** to cents; use that stored total for cash payment and cash transaction. Line display is 2dp, may differ by a cent from the invoice total (e.g. 1.2346 + 5.1234 + 22 sums to 28.358 -> 28.36, visible 1.23 + 5.12 + 22.00 = 28.35). Never silently switch to rounding every line before summing; any display adjustment must be transparent and owner-approved.
- Frontend: `decimal.js@10.6.0`, shared `frontend/src/numberUtils.js` with `toDecimal` and `formatDecimal` (verify exact signatures); use decimal math for multiplication/subtraction, explicit half-up, sufficient precision (historical clone precision 50). Avoid `Number`, `parseFloat`, `Math.round`, binary float multiplying FX, and `.toFixed()` on raw JS numbers for financial decisions.
- Unit display: 22 -> "22", 22.3000 -> "22.3", 22.3470 -> "22.347", 1.23455 -> "1.2346". Financial settlement display can be fixed 2dp ($22.00); quantities may be formatted separately.
- Django template filter `format_unit_cost` in `purchases/templatetags/purchase_numbers.py`: format up to 4 places and trim trailing zeros. Used in both purchase and sales HTML templates. Confirm `{% load purchase_numbers %}`; line totals from exact Decimal multiplication.

## Cumulative return rounding
For each currency independently:
```text
booked_new_return = round_2(sum(exact value of previously confirmed + new returned lines))
                    - sum(previously confirmed stored return amounts)
```
For 3 units at 22.347 USD, original total 67.04:
- Return 1: round(22.347) = 22.35.
- Return next 1: round(44.694) - 22.35 = 22.34.
- Return final 1: round(67.041) - 44.69 = 22.35.
- Sum 67.04, exactly original total. First/second refunds differ by one cent intentionally. With other invoice lines, full return reconciles the entire invoice. UI preview must be server-backed and refresh as prior returns change. Legacy invoices may have different rounding histories — test and flag, never silently change historic amounts. Printed exact line subtotals may differ from allocated return total; explain/handle transparently.

### Invoices with a discount (2026-12-22)
The cumulative value above is then multiplied by `total / subtotal` of the invoice (per currency) and rounded once more, before subtracting what earlier returns booked. Invoices without a discount are unchanged. Example (SI-0081 with 10%: subtotal 92.41, total 83.17, SYP 14508.57 / 13057.89): returning 1, then 2 of the first line, then the rest books 20.12, 40.22, 22.83 USD (= 83.17) and 3157.67, 6315.35, 3584.87 SYP (= 13057.89). The refund receipt shows the line values and the share of the discount (e.g. 22.35 - 2.23 = 20.12). Code: `sales/services.py` `apply_invoice_discount`, `returns/services.py` `calculate_sales_return_totals`; tests `sales/test_discount.py`.

## Migration and file scope
Four migrations applied successfully in local environment:
- purchases/0018_alter_purchaseinvoiceitem_unit_cost_syp_and_more.py
- returns/0006_alter_purchasereturnitem_unit_cost_syp_and_more.py
- sales/0017_alter_salesinvoiceitem_unit_price_syp_and_more.py
- returns/0007_alter_salesreturnitem_unit_price_syp_and_more.py

Modified serializer/service, admin calculations, React purchase/sales/returns/detail/average report pages and receipt templates. See CURRENT_STATE for Git status. Dependency installation needed `--legacy-peer-deps`; no force audit fix. Do not claim all modules now support 4 places; comprehensive audit/test required.

## Exact regression inputs
Rate 157:
| USD input | Normalized USD | SYP unit |
|---|---:|---:|
| 22.35 | 22.35 | 3508.95 |
| 22.347 | 22.347 | 3508.479 |
| 10.1234 | 10.1234 | 1589.3738 |
| 5.12345 | 5.1235 | 804.3895 |
| 1.23455 | 1.2346 | 193.8322 |
| 22 | 22 | 3454 |

Run matrix in TEST_CASES across UI, API, DB, print and reporting, not just frontend previews.

## Automated coverage (2026-12-19)
- `sales/tests.py` (25) and `returns/test_sales_returns_decimal.py` (16): rounding inputs above, SI-0081 equivalent totals ($92.41 / SYP 14508.57), cumulative returns 22.35 / 22.34 / 47.72, full reconciliation of cash and stock, refund receipt values.
- `purchases/tests.py` (24) and `returns/test_purchase_returns_decimal.py` (13): PI-0057 equivalent ($1050.31 / SYP 164898.04), server-derived SYP, RET-02 refunds 22.35 / 22.34 / 1005.62, negative/empty/missing-rate rejection.
- Frontend: decimal display helpers are exercised indirectly; `invoiceStatus.test.js` uses `toDecimal` comparisons. Charts must convert API Decimal strings explicitly (`Number(value)` for plotting only, never for money math).
