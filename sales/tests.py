"""
Sales invoice, decimal precision and customer payment tests.

Test IDs refer to docs/TEST_CASES.md (DEC-*, SALE-*, PAY-*, MASTER-09).
All requests go through the real API so serializer validation, rounding
and posting (stock, payment, cash) are exercised end to end.
"""
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from branches.models import Branch
from cashboxes.models import CashBox, CashBoxTransaction
from customers.models import Customer
from finance.models import ExchangeRate
from inventory.models import Inventory
from inventory.services import get_latest_quantity
from items.models import Item
from organizations.models import Organization, OrganizationMembership
from warehouses.models import Warehouse

from .models import SalesInvoice, SalesInvoiceItem, SalesPayment
from .services import get_sales_invoice_balance


INVOICES_URL = "/api/sales-invoices/"
PAYMENTS_URL = "/api/sales-payments/"

# SI-0081 opening stock (before the sale): P1, P2, P3.
OPENING_STOCK = (Decimal("34"), Decimal("25"), Decimal("25"))


class SalesTestDataMixin:
    """Synthetic organization with stock, rate 157 and two cash boxes."""

    def create_sales_fixture(self):
        self.organization = Organization.objects.create(name="ST Organization")
        self.branch = Branch.objects.create(
            name="ST Branch", organization=self.organization
        )
        self.other_branch = Branch.objects.create(
            name="ST Other Branch", organization=self.organization
        )
        self.warehouse = Warehouse.objects.create(
            name="ST Warehouse",
            organization=self.organization,
            type="branch",
            branch=self.branch,
        )
        self.cash_box = CashBox.objects.create(
            branch=self.branch, name="ST Cash Box", box_type="cash"
        )
        self.other_branch_box = CashBox.objects.create(
            branch=self.other_branch, name="ST Other Box", box_type="cash"
        )
        self.customer = Customer.objects.create(
            name="ST Customer", organization=self.organization
        )
        self.rate = ExchangeRate.objects.create(
            organization=self.organization,
            rate_date=timezone.localdate(),
            usd_to_syp=Decimal("157"),
        )

        self.products = []
        for index, opening in enumerate(OPENING_STOCK, start=1):
            product = Item.objects.create(
                name=f"ST Product {index}",
                organization=self.organization,
                code=f"ST-P{index}",
                item_type="product",
                retail_price=Decimal("25.00"),
                wholesale_price=Decimal("20.00"),
            )
            Inventory.objects.create(
                warehouse=self.warehouse,
                item=product,
                quantity=opening,
                operation_type="purchase",
            )
            self.products.append(product)
        self.p1, self.p2, self.p3 = self.products

        self.service = Item.objects.create(
            name="ST Service",
            organization=self.organization,
            code="ST-SV",
            item_type="service",
            retail_price=Decimal("20.00"),
            wholesale_price=Decimal("20.00"),
        )

        self.admin_user = self.create_user("st_admin", role="company_admin")
        self.client = self.client_for(self.admin_user)

    # ---- users ---------------------------------------------------------

    def create_user(self, username, role="user", can_override=False):
        user = get_user_model().objects.create_user(
            username=username,
            email=f"{username}@example.com",
            password="TestPassword123!",
        )
        OrganizationMembership.objects.create(
            organization=self.organization,
            user=user,
            role=role,
            can_override_sale_price=can_override,
        )
        return user

    def client_for(self, user):
        client = APIClient()
        client.force_authenticate(user=user)
        return client

    # ---- API helpers ---------------------------------------------------

    def invoice_payload(self, lines, payment_type="cash", **overrides):
        payload = {
            "branch": self.branch.id,
            "warehouse": self.warehouse.id,
            "customer": self.customer.id,
            "exchange_rate": self.rate.id,
            "invoice_date": timezone.now().isoformat(),
            "payment_type": payment_type,
            "items": [
                {"item": item.id, "quantity": str(quantity), "unit_price_usd": str(price)}
                for item, quantity, price in lines
            ],
        }
        if payment_type == "cash":
            payload["cash_box"] = self.cash_box.id
        else:
            payload["due_date"] = str(timezone.localdate() + timedelta(days=30))
        payload.update(overrides)
        return payload

    def post_invoice(self, lines, payment_type="cash", client=None, **overrides):
        return (client or self.client).post(
            INVOICES_URL,
            self.invoice_payload(lines, payment_type, **overrides),
            format="json",
        )

    def create_invoice(self, lines, payment_type="cash", **overrides):
        response = self.post_invoice(lines, payment_type, **overrides)
        self.assertEqual(response.status_code, 201, response.data)
        return SalesInvoice.objects.get(pk=response.data["id"])

    def create_si_0081(self):
        """Cash sale equivalent to SI-0081: total 92.41 USD."""
        return self.create_invoice([
            (self.p1, 3, "22.347"),
            (self.p2, 2, "10.1234"),
            (self.p3, 1, "5.12345"),
        ])

    def pay(self, invoice, amount, cash_box=None):
        return self.client.post(
            PAYMENTS_URL,
            {
                "invoice": invoice.id,
                "cash_box": (cash_box or self.cash_box).id,
                "amount": str(amount),
                "payment_date": timezone.now().isoformat(),
            },
            format="json",
        )

    # ---- state helpers -------------------------------------------------

    def stock(self, item):
        return get_latest_quantity(self.warehouse.id, item.id)

    def cash_balance(self, cash_box=None):
        balance = Decimal("0.00")
        for transaction in CashBoxTransaction.objects.filter(
            cash_box=cash_box or self.cash_box
        ):
            if transaction.transaction_type == "in":
                balance += transaction.amount
            else:
                balance -= transaction.amount
        return balance

    def assert_nothing_posted(self):
        self.assertEqual(SalesInvoice.objects.count(), 0)
        self.assertEqual(SalesInvoiceItem.objects.count(), 0)
        self.assertEqual(SalesPayment.objects.count(), 0)
        self.assertEqual(CashBoxTransaction.objects.count(), 0)
        self.assertEqual(
            [self.stock(product) for product in self.products],
            list(OPENING_STOCK),
        )


class SalesDecimalPrecisionTests(SalesTestDataMixin, TestCase):
    """DEC-* matrix at rate 157, quantity 1."""

    def setUp(self):
        self.create_sales_fixture()

    def assert_single_line(self, price, unit_usd, unit_syp, total_usd, total_syp):
        invoice = self.create_invoice([(self.p1, 1, price)])
        line = invoice.items.get()
        self.assertEqual(line.unit_price_usd, Decimal(unit_usd))
        self.assertEqual(line.unit_price_syp, Decimal(unit_syp))
        self.assertEqual(invoice.total_amount_usd, Decimal(total_usd))
        self.assertEqual(invoice.total_amount_syp, Decimal(total_syp))
        return invoice

    def test_DEC_01_integer_price(self):
        self.assert_single_line("22", "22", "3454", "22.00", "3454.00")

    def test_DEC_02_two_places_no_float_artifact(self):
        self.assert_single_line("22.35", "22.35", "3508.95", "22.35", "3508.95")

    def test_DEC_03_three_places(self):
        self.assert_single_line("22.347", "22.347", "3508.479", "22.35", "3508.48")

    def test_DEC_04_four_places(self):
        self.assert_single_line(
            "10.1234", "10.1234", "1589.3738", "10.12", "1589.37"
        )

    def test_DEC_05_five_places_rounds_half_up(self):
        self.assert_single_line("1.23455", "1.2346", "193.8322", "1.23", "193.83")

    def test_DEC_06_five_places_rounds_down(self):
        self.assert_single_line("1.23454", "1.2345", "193.8165", "1.23", "193.82")

    def test_DEC_08_client_float_syp_is_ignored(self):
        # Old JS payload 22.35 * 157 = 3508.9500000000003 must not be
        # rejected; the server recomputes SYP from USD and the rate.
        payload_lines = [(self.p1, 1, "22.35")]
        response = self.post_invoice(payload_lines)
        self.assertEqual(response.status_code, 201, response.data)

        payload = self.invoice_payload(payload_lines)
        payload["items"][0]["unit_price_syp"] = "3508.9500000000003"
        response = self.client.post(INVOICES_URL, payload, format="json")
        self.assertEqual(response.status_code, 201, response.data)

        line = SalesInvoiceItem.objects.get(invoice_id=response.data["id"])
        self.assertEqual(line.unit_price_syp, Decimal("3508.95"))

    def test_DEC_10_half_cent_total_rounds_up(self):
        self.assert_single_line("1.005", "1.005", "157.785", "1.01", "157.79")

    def test_DEC_11_total_rounded_once_after_summing_lines(self):
        invoice = self.create_invoice([
            (self.p1, 1, "1.2346"),
            (self.p2, 1, "5.1234"),
            (self.p3, 1, "22"),
        ])
        # Exact 28.358 -> 28.36 (rounding each line first would give 28.35).
        self.assertEqual(invoice.total_amount_usd, Decimal("28.36"))
        self.assertEqual(invoice.total_amount_syp, Decimal("4452.21"))
        self.assertEqual(invoice.payments.get().amount, Decimal("28.36"))

    def test_DEC_12_quantity_times_four_place_price(self):
        invoice = self.create_invoice([(self.p1, 3, "10.1234")])
        self.assertEqual(invoice.total_amount_usd, Decimal("30.37"))
        self.assertEqual(invoice.total_amount_syp, Decimal("4768.12"))

    def test_DEC_13_invalid_prices_are_rejected(self):
        for price in ("abc", "NaN", "Infinity", "-1"):
            with self.subTest(price=price):
                response = self.post_invoice([(self.p1, 1, price)])
                self.assertEqual(response.status_code, 400)
        self.assert_nothing_posted()

    def test_DEC_17_tampered_totals_and_status_are_ignored(self):
        response = self.post_invoice(
            [(self.p1, 3, "10.1234")],
            payment_type="credit",
            status="paid",
            total_amount_usd="1.00",
            total_amount_syp="1.00",
            is_applied=False,
        )
        self.assertEqual(response.status_code, 201, response.data)
        invoice = SalesInvoice.objects.get(pk=response.data["id"])
        self.assertEqual(invoice.status, "unpaid")
        self.assertTrue(invoice.is_applied)
        self.assertEqual(invoice.total_amount_usd, Decimal("30.37"))
        self.assertEqual(invoice.total_amount_syp, Decimal("4768.12"))

    def test_DEC_21_fractional_exchange_rate(self):
        self.rate.usd_to_syp = Decimal("157.25")
        self.rate.save()
        self.assert_single_line("1.2346", "1.2346", "194.1409", "1.23", "194.14")

    def test_MASTER_09_rate_change_keeps_invoice_snapshot(self):
        invoice = self.create_invoice([(self.p1, 1, "22.347")])

        self.rate.usd_to_syp = Decimal("160")
        self.rate.save()

        invoice.refresh_from_db()
        line = invoice.items.get()
        self.assertEqual(invoice.exchange_rate_value, Decimal("157"))
        self.assertEqual(line.unit_price_syp, Decimal("3508.479"))
        self.assertEqual(invoice.total_amount_syp, Decimal("3508.48"))


class SalesInvoiceFlowTests(SalesTestDataMixin, TestCase):

    def setUp(self):
        self.create_sales_fixture()

    def test_SALE_01_cash_sale_si_0081(self):
        invoice = self.create_si_0081()

        self.assertEqual(invoice.status, "paid")
        self.assertEqual(invoice.total_amount_usd, Decimal("92.41"))
        self.assertEqual(invoice.total_amount_syp, Decimal("14508.57"))
        self.assertEqual(
            list(invoice.items.order_by("id").values_list(
                "unit_price_usd", "unit_price_syp"
            )),
            [
                (Decimal("22.347"), Decimal("3508.479")),
                (Decimal("10.1234"), Decimal("1589.3738")),
                (Decimal("5.1235"), Decimal("804.3895")),
            ],
        )

        # Stock 34/25/25 -> 31/23/24.
        self.assertEqual(
            [self.stock(product) for product in self.products],
            [Decimal("31"), Decimal("23"), Decimal("24")],
        )

        # Exactly one automatic payment and one cash deposit.
        payment = invoice.payments.get()
        self.assertEqual(payment.amount, Decimal("92.41"))
        deposit = CashBoxTransaction.objects.get()
        self.assertEqual(deposit.transaction_type, "in")
        self.assertEqual(deposit.amount, Decimal("92.41"))
        self.assertEqual(deposit.cash_box, self.cash_box)

        self.assertEqual(get_sales_invoice_balance(invoice)["remaining"], 0)

    def test_SALE_02_credit_sale(self):
        invoice = self.create_invoice([(self.p1, 3, "10.1234")], "credit")

        self.assertEqual(invoice.status, "unpaid")
        self.assertEqual(invoice.total_amount_usd, Decimal("30.37"))
        self.assertEqual(invoice.total_amount_syp, Decimal("4768.12"))
        self.assertEqual(self.stock(self.p1), Decimal("31"))
        self.assertFalse(invoice.payments.exists())
        self.assertFalse(CashBoxTransaction.objects.exists())
        self.assertEqual(
            get_sales_invoice_balance(invoice)["remaining"], Decimal("30.37")
        )

    def test_SALE_03_stock_and_quantity_validation(self):
        cases = {
            "above stock": [(self.p1, 35, "10")],
            "duplicate lines above stock": [(self.p1, 20, "10"), (self.p1, 20, "10")],
            "zero quantity": [(self.p1, 0, "10")],
            "negative quantity": [(self.p1, -1, "10")],
            "fractional quantity": [(self.p1, "1.5", "10")],
        }
        for name, lines in cases.items():
            with self.subTest(name):
                response = self.post_invoice(lines)
                self.assertEqual(response.status_code, 400)
        self.assert_nothing_posted()

    def test_SALE_04_price_override_permission(self):
        ordinary = self.client_for(self.create_user("st_ordinary"))
        response = self.post_invoice([(self.p1, 1, "1.00")], client=ordinary)
        self.assertEqual(response.status_code, 201, response.data)
        line = SalesInvoiceItem.objects.get(invoice_id=response.data["id"])
        # Ordinary user gets the catalog retail price.
        self.assertEqual(line.unit_price_usd, Decimal("25.00"))

        allowed = self.client_for(
            self.create_user("st_override", can_override=True)
        )
        response = self.post_invoice([(self.p1, 1, "22.34567")], client=allowed)
        self.assertEqual(response.status_code, 201, response.data)
        line = SalesInvoiceItem.objects.get(invoice_id=response.data["id"])
        self.assertEqual(line.unit_price_usd, Decimal("22.3457"))

    def test_SALE_05_service_sale_has_no_stock_movement(self):
        inventory_rows = Inventory.objects.count()

        invoice = self.create_invoice([(self.service, 1, "20.1234")])

        self.assertEqual(invoice.total_amount_usd, Decimal("20.12"))
        self.assertEqual(Inventory.objects.count(), inventory_rows)
        self.assertEqual(invoice.payments.get().amount, Decimal("20.12"))
        self.assertEqual(CashBoxTransaction.objects.get().amount, Decimal("20.12"))

    def test_SALE_06_missing_box_due_date_and_wrong_branch(self):
        cases = {
            "cash without box": dict(payment_type="cash", cash_box=None),
            "credit without due date": dict(payment_type="credit", due_date=None),
            "box of another branch": dict(cash_box=self.other_branch_box.id),
        }
        for name, overrides in cases.items():
            with self.subTest(name):
                payment_type = overrides.pop("payment_type", "cash")
                response = self.post_invoice(
                    [(self.p1, 1, "10")], payment_type, **overrides
                )
                self.assertEqual(response.status_code, 400)
        self.assert_nothing_posted()

    def test_applied_invoice_cannot_be_edited_or_deleted(self):
        invoice = self.create_si_0081()
        url = f"{INVOICES_URL}{invoice.id}/"

        self.assertEqual(self.client.patch(url, {}, format="json").status_code, 405)
        self.assertEqual(self.client.delete(url).status_code, 405)
        self.assertTrue(SalesInvoice.objects.filter(pk=invoice.pk).exists())


class SalesPaymentTests(SalesTestDataMixin, TestCase):

    def setUp(self):
        self.create_sales_fixture()
        self.invoice = self.create_invoice([(self.p1, 3, "10.1234")], "credit")

    def test_PAY_03_partial_then_full_payment(self):
        response = self.pay(self.invoice, "10.01")
        self.assertEqual(response.status_code, 201, response.data)
        self.invoice.refresh_from_db()
        self.assertEqual(self.invoice.status, "partial")
        self.assertEqual(
            get_sales_invoice_balance(self.invoice)["remaining"], Decimal("20.36")
        )

        response = self.pay(self.invoice, "20.36")
        self.assertEqual(response.status_code, 201, response.data)
        self.invoice.refresh_from_db()
        self.assertEqual(self.invoice.status, "paid")
        self.assertEqual(get_sales_invoice_balance(self.invoice)["remaining"], 0)

        self.assertEqual(CashBoxTransaction.objects.count(), 2)
        self.assertEqual(self.cash_balance(), Decimal("30.37"))

    def test_PAY_04_invalid_payments_are_rejected(self):
        cases = {
            "overpayment": ("30.38", self.cash_box),
            "zero": ("0", self.cash_box),
            "negative": ("-1", self.cash_box),
            "box of another branch": ("10", self.other_branch_box),
        }
        for name, (amount, cash_box) in cases.items():
            with self.subTest(name):
                response = self.pay(self.invoice, amount, cash_box)
                self.assertEqual(response.status_code, 400)

        self.assertFalse(self.invoice.payments.exists())
        self.assertFalse(CashBoxTransaction.objects.exists())

    def test_PAY_04_paid_cash_invoice_rejects_manual_payment(self):
        cash_invoice = self.create_si_0081()

        response = self.pay(cash_invoice, "1.00")

        self.assertEqual(response.status_code, 400)
        self.assertEqual(cash_invoice.payments.count(), 1)
        self.assertEqual(CashBoxTransaction.objects.count(), 1)

    def test_PAY_05_more_than_two_decimal_places_is_rejected(self):
        for amount in ("10.1234", "10.125"):
            with self.subTest(amount=amount):
                response = self.pay(self.invoice, amount)
                self.assertEqual(response.status_code, 400)
        self.assertFalse(CashBoxTransaction.objects.exists())

        response = self.pay(self.invoice, "10.25")
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(self.cash_balance(), Decimal("10.25"))
