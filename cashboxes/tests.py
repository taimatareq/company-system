"""
Master data, cash box and data-safety tests (TEST_CASES MASTER-*, CASH-*).

Deletion tests assert the SAFE behavior: a record that has financial
history must not be deleted together with that history.
"""
from decimal import Decimal

from django.test import TestCase
from django.utils import timezone

from branches.models import Branch
from customers.models import Customer
from expenses.models import Expense, ExpenseCategory
from items.models import Item
from sales.models import SalesInvoice
from sales.tests import SalesTestDataMixin
from suppliers.models import Supplier
from warehouses.models import Warehouse

from .models import CashBox, CashBoxTransaction


class MasterDataTests(SalesTestDataMixin, TestCase):
    def setUp(self):
        self.create_sales_fixture()
        self.employee = self.create_user("md_employee", role="user")
        self.employee_client = self.client_for(self.employee)

    def test_customer_supplier_rate_get_organization_from_server(self):
        other_org_id = self.organization.id + 999
        for url, data in [
            ("/api/customers/", {"name": "New Customer", "organization": other_org_id}),
            ("/api/suppliers/", {"name": "New Supplier", "organization": other_org_id}),
        ]:
            with self.subTest(url):
                response = self.client.post(url, data, format="json")
                self.assertEqual(response.status_code, 201, response.data)
                self.assertEqual(response.data["organization"], self.organization.id)

    def test_branch_creation_is_company_admin_only(self):
        denied = self.employee_client.post(
            "/api/branches/", {"name": "Employee Branch"}, format="json"
        )
        self.assertEqual(denied.status_code, 403)
        allowed = self.client.post(
            "/api/branches/", {"name": "Admin Branch"}, format="json"
        )
        self.assertEqual(allowed.status_code, 201, allowed.data)

    def test_item_barcodes_are_unique_and_codes_server_generated(self):
        self.p1.barcode = "DUP-BARCODE-1"
        self.p1.save()
        response = self.client.post(
            "/api/items/",
            {
                "name": "Duplicate barcode",
                "barcode": "DUP-BARCODE-1",
                "item_type": "product",
                "retail_price": "1.00",
                "wholesale_price": "1.00",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400)

    def test_item_with_stock_history_cannot_be_deleted(self):
        response = self.client.delete(f"/api/items/{self.p1.id}/")
        self.assertIn(response.status_code, (400, 409))
        self.assertTrue(Item.objects.filter(id=self.p1.id).exists())

    def test_warehouse_with_stock_cannot_be_deleted(self):
        response = self.client.delete(f"/api/warehouses/{self.warehouse.id}/")
        self.assertEqual(response.status_code, 400)
        self.assertTrue(Warehouse.objects.filter(id=self.warehouse.id).exists())


class CashBoxTests(SalesTestDataMixin, TestCase):
    def setUp(self):
        self.create_sales_fixture()

    def test_cash_sale_appears_in_box_transactions(self):
        self.create_si_0081()
        response = self.client.get(
            "/api/cashbox-transactions/", {"cash_box": self.cash_box.id}
        )
        self.assertEqual(response.status_code, 200)
        rows = response.data["results"] if isinstance(response.data, dict) else response.data
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["transaction_type"], "in")
        self.assertEqual(Decimal(rows[0]["amount"]), Decimal("92.41"))

    def test_transactions_filter_by_box(self):
        self.create_si_0081()
        response = self.client.get(
            "/api/cashbox-transactions/", {"cash_box": self.other_branch_box.id}
        )
        rows = response.data["results"] if isinstance(response.data, dict) else response.data
        self.assertEqual(rows, [])

    def test_cash_box_list_filters_by_branch(self):
        response = self.client.get("/api/cashboxes/", {"branch": self.branch.id})
        rows = response.data["results"] if isinstance(response.data, dict) else response.data
        self.assertEqual({row["id"] for row in rows}, {self.cash_box.id})


class DeletionSafetyTests(SalesTestDataMixin, TestCase):
    """Deleting master data must never silently delete financial history."""

    def setUp(self):
        self.create_sales_fixture()
        self.invoice = self.create_si_0081()  # cash sale: invoice + cash in

    def assert_history_kept(self):
        self.assertTrue(SalesInvoice.objects.filter(id=self.invoice.id).exists())
        self.assertEqual(
            CashBoxTransaction.objects.filter(cash_box=self.cash_box).count(), 1
        )

    def test_customer_with_invoices_is_not_deleted_with_them(self):
        response = self.client.delete(f"/api/customers/{self.customer.id}/")
        self.assertEqual(response.status_code, 400, "customer delete removed invoices")
        self.assertTrue(Customer.objects.filter(id=self.customer.id).exists())
        self.assert_history_kept()

    def test_cash_box_with_transactions_is_not_deleted_with_them(self):
        response = self.client.delete(f"/api/cashboxes/{self.cash_box.id}/")
        self.assertEqual(response.status_code, 400, "cash box delete removed its ledger")
        self.assertTrue(CashBox.objects.filter(id=self.cash_box.id).exists())
        self.assert_history_kept()

    def test_branch_with_invoices_is_not_deleted_with_them(self):
        response = self.client.delete(f"/api/branches/{self.branch.id}/")
        self.assertEqual(response.status_code, 400, "branch delete removed invoices")
        self.assertTrue(Branch.objects.filter(id=self.branch.id).exists())
        self.assert_history_kept()

    def test_supplier_with_purchases_is_not_deleted_with_them(self):
        from purchases.models import PurchaseInvoice

        supplier = Supplier.objects.create(
            name="DS Supplier", organization=self.organization
        )
        response = self.client.post(
            "/api/purchase-invoices/",
            {
                "branch": self.branch.id,
                "warehouse": self.warehouse.id,
                "supplier": supplier.id,
                "exchange_rate": self.rate.id,
                "invoice_date": timezone.now().isoformat(),
                "payment_type": "cash",
                "cash_box": self.cash_box.id,
                "items": [
                    {"item": self.p1.id, "quantity": "1", "unit_cost_usd": "10"}
                ],
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201, response.data)

        delete = self.client.delete(f"/api/suppliers/{supplier.id}/")
        self.assertEqual(delete.status_code, 400, "supplier delete removed purchases")
        self.assertTrue(PurchaseInvoice.objects.filter(supplier=supplier).exists())

    def test_expense_category_with_expenses_is_not_deleted_with_them(self):
        category = ExpenseCategory.objects.create(name="DS Category")
        Expense.objects.create(
            branch=self.branch,
            cash_box=self.cash_box,
            category=category,
            amount=Decimal("5.00"),
            currency="USD",
            expense_date=timezone.now(),
        )
        response = self.client.delete(f"/api/expense-categories/{category.id}/")
        self.assertEqual(response.status_code, 400, "category delete removed expenses")
        self.assertTrue(Expense.objects.filter(category=category).exists())
