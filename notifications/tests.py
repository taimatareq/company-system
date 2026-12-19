from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from branches.models import Branch
from cashboxes.models import CashBox, CashBoxTransaction
from customers.models import Customer
from inventory.models import Inventory
from items.models import Item
from organizations.models import Organization, OrganizationMembership
from purchases.models import PurchaseInvoice, PurchasePayment
from returns.models import (
    PurchaseReturn,
    PurchaseReturnRefund,
    SalesReturn,
    SalesReturnRefund,
)
from sales.models import SalesInvoice, SalesPayment
from suppliers.models import Supplier
from warehouses.models import Warehouse


URL = "/api/notifications/"


class NotificationsSummaryTests(TestCase):

    def setUp(self):
        self.today = timezone.localdate()

        self.organization = Organization.objects.create(
            name="Notifications Test Organization"
        )
        self.branch = Branch.objects.create(
            name="NT Branch",
            organization=self.organization,
        )
        self.cash_box = CashBox.objects.create(
            branch=self.branch,
            name="NT Cash Box",
            box_type="cash",
        )
        self.warehouse = Warehouse.objects.create(
            name="NT Warehouse",
            organization=self.organization,
            type="branch",
            branch=self.branch,
        )
        self.customer = Customer.objects.create(
            name="NT Customer",
            organization=self.organization,
        )
        self.supplier = Supplier.objects.create(
            name="NT Supplier",
            organization=self.organization,
        )

        user = get_user_model().objects.create_user(
            username="notifications_test_user",
            email="notifications_test@example.com",
            password="TestPassword123!",
        )
        OrganizationMembership.objects.create(
            organization=self.organization,
            user=user,
            role="company_admin",
        )
        self.client = APIClient()
        self.client.force_authenticate(user=user)

    # ---- helpers -------------------------------------------------------

    def get_summary(self):
        response = self.client.get(URL)
        self.assertEqual(response.status_code, 200)
        return response.data

    def create_sale(
        self,
        total,
        due_in_days=None,
        payment_type="credit",
        status="unpaid",
        is_applied=True,
    ):
        due_date = (
            None if due_in_days is None
            else self.today + timedelta(days=due_in_days)
        )
        return SalesInvoice.objects.create(
            branch=self.branch,
            warehouse=self.warehouse,
            customer=self.customer,
            invoice_date=timezone.now(),
            payment_type=payment_type,
            due_date=due_date,
            total_amount_usd=Decimal(total),
            status=status,
            is_applied=is_applied,
        )

    def create_purchase(
        self,
        total,
        payment_type="credit",
        status="unpaid",
        is_applied=True,
    ):
        return PurchaseInvoice.objects.create(
            branch=self.branch,
            warehouse=self.warehouse,
            supplier=self.supplier,
            invoice_date=timezone.now(),
            payment_type=payment_type,
            due_date=self.today + timedelta(days=30),
            total_amount_usd=Decimal(total),
            status=status,
            is_applied=is_applied,
        )

    def pay_sale(self, invoice, amount):
        SalesPayment.objects.create(
            invoice=invoice,
            cash_box=self.cash_box,
            payment_date=timezone.now(),
            amount=Decimal(amount),
        )

    def pay_purchase(self, invoice, amount):
        PurchasePayment.objects.create(
            invoice=invoice,
            cash_box=self.cash_box,
            payment_date=timezone.now(),
            amount=Decimal(amount),
        )

    def sales_return(self, invoice, total, status="confirmed", refund=None):
        sales_return = SalesReturn.objects.create(
            invoice=invoice,
            status=status,
            total_amount_usd=Decimal(total),
        )
        if refund is not None:
            SalesReturnRefund.objects.create(
                sales_return=sales_return,
                cash_box=self.cash_box,
                amount=Decimal(refund),
                cash_transaction=CashBoxTransaction.objects.create(
                    cash_box=self.cash_box,
                    transaction_type="out",
                    amount=Decimal(refund),
                    description="NT sales refund",
                ),
            )
        return sales_return

    def purchase_return(self, invoice, total, status="confirmed", refund=None):
        purchase_return = PurchaseReturn.objects.create(
            invoice=invoice,
            status=status,
            total_amount_usd=Decimal(total),
        )
        if refund is not None:
            PurchaseReturnRefund.objects.create(
                purchase_return=purchase_return,
                cash_box=self.cash_box,
                amount=Decimal(refund),
                cash_transaction=CashBoxTransaction.objects.create(
                    cash_box=self.cash_box,
                    transaction_type="in",
                    amount=Decimal(refund),
                    description="NT purchase refund",
                ),
            )
        return purchase_return

    # ---- customer debts ------------------------------------------------

    def test_requires_authentication(self):
        response = APIClient().get(URL)
        self.assertEqual(response.status_code, 401)

    def test_empty_database(self):
        data = self.get_summary()
        self.assertEqual(data["total"], 0)
        self.assertEqual(data["customer_debts"], 0)
        self.assertEqual(data["supplier_debts"], 0)
        self.assertEqual(data["out_of_stock"], 0)
        self.assertEqual(data["customer_debt_items"], [])
        self.assertEqual(data["customer_alerts"], 0)

    def test_counts_are_not_multiplied_by_invoice_count(self):
        # Regression: a duplicated nested loop counted each debt once per
        # applied invoice (3 invoices -> 9 debts).
        for _ in range(3):
            self.create_sale("10.00", due_in_days=-1)

        data = self.get_summary()
        self.assertEqual(data["customer_debts"], 3)
        self.assertEqual(data["customer_alerts"], 3)
        self.assertEqual(len(data["customer_debt_items"]), 3)

    def test_NOT_01_due_buckets(self):
        expected = {
            -1: ("overdue", 1),
            0: ("due_today", 0),
            1: ("due_soon", 1),
            7: ("due_soon", 7),
        }
        invoices = {
            days: self.create_sale("10.00", due_in_days=days)
            for days in (-1, 0, 1, 7, 8)
        }
        self.create_sale("10.00", due_in_days=None)
        paid = self.create_sale("10.00", due_in_days=-1, status="paid")
        self.pay_sale(paid, "10.00")

        data = self.get_summary()

        # +8 days and no due date are debts but not alerts; paid ignored.
        self.assertEqual(data["customer_debts"], 6)
        self.assertEqual(data["customer_alerts"], 4)

        items = {
            item["invoice_id"]: item
            for item in data["customer_debt_items"]
        }
        self.assertEqual(
            set(items),
            {invoices[days].id for days in expected},
        )
        for days, (due_status, difference) in expected.items():
            item = items[invoices[days].id]
            self.assertEqual(item["due_status"], due_status)
            self.assertEqual(item["days_difference"], difference)

    def test_RPT_02_net_remaining_after_confirmed_return(self):
        # Gross 42, confirmed return 28, paid 10 -> remaining 4 (not 32).
        invoice = self.create_sale("42.00", due_in_days=-2, status="partial")
        self.pay_sale(invoice, "10.00")
        self.sales_return(invoice, "28.00")

        data = self.get_summary()
        self.assertEqual(data["customer_debts"], 1)
        item = data["customer_debt_items"][0]
        self.assertEqual(item["total"], Decimal("42.00"))
        self.assertEqual(item["paid"], Decimal("10.00"))
        self.assertEqual(item["remaining"], Decimal("4.00"))

    def test_draft_sales_return_is_ignored(self):
        invoice = self.create_sale("42.00", due_in_days=-2)
        self.sales_return(invoice, "28.00", status="draft")

        item = self.get_summary()["customer_debt_items"][0]
        self.assertEqual(item["remaining"], Decimal("42.00"))

    def test_RPT_03_return_with_refund_settles_debt(self):
        # Gross 30.37, paid 25, return 10.12 with refund 4.75:
        # net total 20.25, net paid 20.25, remaining 0.
        invoice = self.create_sale("30.37", due_in_days=-1, status="partial")
        self.pay_sale(invoice, "25.00")
        self.sales_return(invoice, "10.12", refund="4.75")

        data = self.get_summary()
        self.assertEqual(data["customer_debts"], 0)
        self.assertEqual(data["customer_debt_items"], [])

    def test_full_return_of_unpaid_credit_sale_clears_debt(self):
        invoice = self.create_sale("30.37", due_in_days=-1)
        self.sales_return(invoice, "30.37")

        self.assertEqual(self.get_summary()["customer_debts"], 0)

    def test_unapplied_and_legacy_cash_sales_are_excluded(self):
        self.create_sale("50.00", due_in_days=-1, is_applied=False)
        # Legacy cash invoice without payment rows.
        self.create_sale("50.00", payment_type="cash", status="paid")

        self.assertEqual(self.get_summary()["customer_debts"], 0)

    # ---- supplier debts ------------------------------------------------

    def test_NOT_02_supplier_debt_uses_net_balance(self):
        partial = self.create_purchase("30.37", status="partial")
        self.pay_purchase(partial, "10.00")

        # Unpaid, fully returned -> no debt.
        returned = self.create_purchase("30.37")
        self.purchase_return(returned, "30.37")

        # Paid 25, return 10.12 with supplier refund 4.75 -> settled.
        refunded = self.create_purchase("30.37", status="partial")
        self.pay_purchase(refunded, "25.00")
        self.purchase_return(refunded, "10.12", refund="4.75")

        # Draft return does not reduce debt.
        drafted = self.create_purchase("20.00")
        self.purchase_return(drafted, "20.00", status="draft")

        self.assertEqual(self.get_summary()["supplier_debts"], 2)

        self.pay_purchase(partial, "20.37")
        self.assertEqual(self.get_summary()["supplier_debts"], 1)

    def test_unapplied_and_legacy_cash_purchases_are_excluded(self):
        self.create_purchase("50.00", is_applied=False)
        self.create_purchase("50.00", payment_type="cash", status="paid")

        self.assertEqual(self.get_summary()["supplier_debts"], 0)

    # ---- stock and total -----------------------------------------------

    def test_NOT_03_out_of_stock_uses_latest_snapshot(self):
        sold_out = Item.objects.create(
            name="NT Sold Out",
            organization=self.organization,
            code="NT-001",
            item_type="product",
            retail_price=Decimal("10.00"),
            wholesale_price=Decimal("5.00"),
        )
        restocked = Item.objects.create(
            name="NT Restocked",
            organization=self.organization,
            code="NT-002",
            item_type="product",
            retail_price=Decimal("10.00"),
            wholesale_price=Decimal("5.00"),
        )
        for item, quantities in ((sold_out, ("5", "0")), (restocked, ("0", "3"))):
            for quantity in quantities:
                Inventory.objects.create(
                    warehouse=self.warehouse,
                    item=item,
                    quantity=Decimal(quantity),
                    operation_type="purchase",
                )

        self.assertEqual(self.get_summary()["out_of_stock"], 1)

    def test_total_is_sum_of_counts(self):
        self.create_sale("10.00", due_in_days=-1)
        self.create_sale("10.00", due_in_days=30)
        self.create_purchase("10.00")

        data = self.get_summary()
        self.assertEqual(data["customer_debts"], 2)
        self.assertEqual(data["supplier_debts"], 1)
        self.assertEqual(
            data["total"],
            data["customer_debts"]
            + data["supplier_debts"]
            + data["out_of_stock"],
        )
