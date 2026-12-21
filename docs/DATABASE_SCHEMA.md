# Database schema overview

PostgreSQL via Django ORM. This is a logical model map from conversation excerpts, not generated SQL or complete ERD. Use app model declarations, migrations and database introspection for authoritative fields, nullability, indexes and on_delete behavior.

| App / model | Key fields / links |
|---|---|
| organizations.Organization | identity, is_active, created_at/updated_at |
| organizations.OrganizationMembership | organization, auth.User, role, is_active, can_override_sale_price |
| auth.User / users.UserProfile | username, email, password hash, active/staff/superuser flags; profile phone/image/auth provider; verification codes |
| branches.Branch | organization, name |
| warehouses.Warehouse | organization, name, type (branch/main), optional branch |
| items.Item | organization, name, code, item_type (product/service), retail/wholesale price, tax-related fields (inspect) |
| customers.Customer / suppliers.Supplier | organization, identifying/contact fields, created_at |
| sales.SalesRepresentative | organization, name, commission_rate Decimal(5,2), is_active |
| finance.ExchangeRate | usd_to_syp, rate_date, created_at; inspect scoping |
| cashboxes.CashBox | branch, name, box_type, created_at |
| cashboxes.CashBoxTransaction | cash_box, transaction_type (in/out), amount, description, created_at |
| sales.SalesInvoice | created_by, branch, warehouse, customer, sales_rep, cash_box nullable, invoice_date, payment_type, due_date nullable, status, exchange_rate FK, exchange_rate_value, total_amount (legacy), total_amount_usd/syp, is_applied, created_at |
| purchases.PurchaseInvoice | same broad structure, supplier instead of customer, no rep |
| sales.SalesInvoiceItem | invoice FK CASCADE, item FK PROTECT, quantity Decimal(10,2), unit_price_usd/syp Decimal(20,4) |
| purchases.PurchaseInvoiceItem | invoice FK CASCADE, item FK PROTECT, quantity Decimal(10,2), unit_cost_usd/syp Decimal(20,4) |
| sales.SalesPayment / purchases.PurchasePayment | invoice FK, cash_box FK PROTECT nullable for legacy, payment_date, amount Decimal(18,2), notes; purchases created_at |
| returns.SalesReturn / PurchaseReturn | invoice FK PROTECT, return_date, confirmed_at, reason, status draft/confirmed, total_amount_usd/syp Decimal(18,2), created_by |
| returns.SalesReturnItem / PurchaseReturnItem | return FK CASCADE, original invoice_item FK PROTECT, quantity Decimal(10,2), original unit prices/costs Decimal(20,4) |
| returns.SalesReturnRefund / PurchaseReturnRefund | return FK PROTECT, cash_box FK PROTECT, amount Decimal(18,2), cash_transaction OneToOne PROTECT, created_at |
| inventory.Inventory | warehouse, item, quantity (cumulative stock), operation_type, operation_date |
| stock_transfers.StockTransfer | source/destination + transfer_date/created_at; inspect line model/confirm state |
| damages.Damage | warehouse/item, quantity, damage_date, reason (inspect) |
| expenses.Expense / ExpenseCategory | branch, box, expense_date, amount, category, notes (inspect exact fields) |
| pos.POSStation | name, code, branch, warehouse, created_at |
| reminders.SalesPaymentReminder / PurchasePaymentReminder | linked due obligation, due_date, last_reminder_date, next_reminder_date |

## Relationship notes
Organization -> branches and tenant masters; branch -> warehouses/cash boxes; invoice -> lines and payments; return -> original invoice and line(s), refunds -> linked cash transaction; stock snapshots by item/warehouse. Foreign key protections intentionally preserve history. Never disable constraints to clear protected records. Stock rows are historical cumulative balances.

## Numeric migration contract
Four AlterField migrations expand unit scale, retaining integral capacity. They were applied locally on PostgreSQL in December. All other field scales remain as they were, verify exact models before any field change.
- purchases 0018 follows 0017_purchaseinvoice_cash_box_purchasepayment_cash_box_and_more
- returns 0006 follows 0005_purchasereturn_confirmed_at_purchasereturnrefund
- sales 0017 follows 0016_alter_salesinvoiceitem_item
- returns 0007 follows 0006_alter_purchasereturnitem_unit_cost_syp_and_more
Use Django migrations rather than editing database columns manually. Run showmigrations, migration plan and backup before client upgrade.

## Read-only discovery (local)
```cmd
python manage.py shell -c "from django.apps import apps; print([(m._meta.label, [(f.name, f.get_internal_type()) for f in m._meta.fields]) for m in apps.get_models()])"
python manage.py showmigrations sales purchases returns
python manage.py makemigrations --check --dry-run
```
Do not print database passwords or personal records to logs. Verify settings database target, permissions, and schema with actual source.
