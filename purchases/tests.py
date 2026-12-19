"""
Purchase invoice, decimal precision and supplier payment tests.

Test IDs refer to docs/TEST_CASES.md (DEC-*, PUR-*, PAY-*). Requests go
through the real API.
"""
from datetime import timedelta
from decimal import ROUND_HALF_UP, Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from branches.models import Branch
from cashboxes.models import CashBox, CashBoxTransaction
from finance.models import ExchangeRate
from inventory.models import Inventory
from inventory.services import get_latest_quantity
from items.models import Item
from organizations.models import Organization, OrganizationMembership
from suppliers.models import Supplier
from warehouses.models import Warehouse

from .models import PurchaseInvoice, PurchaseInvoiceItem, PurchasePayment
from .services import get_purchase_invoice_balance


INVOICES_URL = "/api/purchase-invoices/"
PAYMENTS_URL = "/api/purchase-payments/"
RATE = Decimal("157")
UNIT = Decimal("0.0001")

# PI-0057 lines: quantity, USD unit cost.
PI_0057_LINES = (
    (30, "22.347"),
    (24, "5.94"),
    (24, "7.21"),
    (24, "1.875"),
    (24, "0.804"),
)


def syp_for(usd):
    """SYP unit the frontend sends: USD x 157 rounded to 4 places."""
    return str((Decimal(usd) * RATE).quantize(UNIT, rounding=ROUND_HALF_UP))


class PurchaseTestDataMixin:
    """Synthetic organization, rate 157, five products with zero stock."""

    def create_purchase_fixture(self):
        self.organization = Organization.objects.create(name="PT Organization")
        self.branch = Branch.objects.create(
            name="PT Branch", organization=self.organization
        )
        self.other_branch = Branch.objects.create(
            name="PT Other Branch", organization=self.organization
        )
        self.warehouse = Warehouse.objects.create(
            name="PT Warehouse",
            organization=self.organization,
            type="branch",
            branch=self.branch,
        )
        self.cash_box = CashBox.objects.create(
            branch=self.branch, name="PT Cash Box", box_type="cash"
        )
        self.other_branch_box = CashBox.objects.create(
            branch=self.other_branch, name="PT Other Box", box_type="cash"
        )
        self.supplier = Supplier.objects.create(
            name="PT Supplier", organization=self.organization
        )
        self.rate = ExchangeRate.objects.create(
            organization=self.organization,
            rate_date=timezone.localdate(),
            usd_to_syp=RATE,
        )

        self.products = [
            Item.objects.create(
                name=f"PT Product {index}",
                organization=self.organization,
                code=f"PT-P{index}",
                item_type="product",
                retail_price=Decimal("30.00"),
                wholesale_price=Decimal("25.00"),
            )
            for index in range(1, 6)
        ]
        self.p1 = self.products[0]

        self.service = Item.objects.create(
            name="PT Service",
            organization=self.organization,
            code="PT-SV",
            item_type="service",
            retail_price=Decimal("20.00"),
            wholesale_price=Decimal("20.00"),
        )

        user = get_user_model().objects.create_user(
            username="pt_admin",
            email="pt_admin@example.com",
            password="TestPassword123!",
        )
        OrganizationMembership.objects.create(
            organization=self.organization, user=user, role="company_admin"
        )
        self.client = APIClient()
        self.client.force_authenticate(user=user)

    # ---- API helpers ---------------------------------------------------

    def purchase_payload(self, lines, payment_type="cash", **overrides):
        payload = {
            "branch": self.branch.id,
            "warehouse": self.warehouse.id,
            "supplier": self.supplier.id,
            "exchange_rate": self.rate.id,
            "invoice_date": timezone.now().isoformat(),
            "payment_type": payment_type,
            "items": [
                {
                    "item": item.id,
                    "quantity": str(quantity),
                    "unit_cost_usd": str(usd),
                    "unit_cost_syp": syp_for(usd),
                }
                for item, quantity, usd in lines
            ],
        }
        if payment_type == "cash":
            payload["cash_box"] = self.cash_box.id
        else:
            payload["due_date"] = str(timezone.localdate() + timedelta(days=30))
        payload.update(overrides)
        return payload

    def post_purchase(self, lines, payment_type="cash", **overrides):
        return self.client.post(
            INVOICES_URL,
            self.purchase_payload(lines, payment_type, **overrides),
            format="json",
        )

    def create_purchase(self, lines, payment_type="cash", **overrides):
        response = self.post_purchase(lines, payment_type, **overrides)
        self.assertEqual(response.status_code, 201, response.data)
        return PurchaseInvoice.objects.get(pk=response.data["id"])

    def create_pi_0057(self):
        """Cash purchase equivalent to PI-0057: total 1050.31 USD."""
        return self.create_purchase([
            (product, quantity, usd)
            for product, (quantity, usd) in zip(self.products, PI_0057_LINES)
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
        self.assertEqual(PurchaseInvoice.objects.count(), 0)
        self.assertEqual(PurchaseInvoiceItem.objects.count(), 0)
        self.assertEqual(PurchasePayment.objects.count(), 0)
        self.assertEqual(CashBoxTransaction.objects.count(), 0)
        self.assertEqual(Inventory.objects.count(), 0)


class PurchaseDecimalPrecisionTests(PurchaseTestDataMixin, TestCase):
    """DEC-* matrix for purchases at rate 157, quantity 1."""

    def setUp(self):
        self.create_purchase_fixture()

    def assert_single_line(self, usd, unit_usd, unit_syp, total_usd, total_syp):
        invoice = self.create_purchase([(self.p1, 1, usd)])
        line = invoice.items.get()
        self.assertEqual(line.unit_cost_usd, Decimal(unit_usd))
        self.assertEqual(line.unit_cost_syp, Decimal(unit_syp))
        self.assertEqual(invoice.total_amount_usd, Decimal(total_usd))
        self.assertEqual(invoice.total_amount_syp, Decimal(total_syp))

    def test_DEC_01_integer_cost(self):
        self.assert_single_line("22", "22", "3454", "22.00", "3454.00")

    def test_DEC_02_two_places(self):
        self.assert_single_line("22.35", "22.35", "3508.95", "22.35", "3508.95")

    def test_DEC_03_three_places(self):
        self.assert_single_line("22.347", "22.347", "3508.479", "22.35", "3508.48")

    def test_DEC_04_four_places(self):
        self.assert_single_line(
            "10.1234", "10.1234", "1589.3738", "10.12", "1589.37"
        )

    def test_DEC_05_06_five_places_round_half_up(self):
        for usd, expected in (("1.23455", "1.2346"), ("1.23454", "1.2345")):
            with self.subTest(usd=usd):
                payload = self.purchase_payload([(self.p1, 1, usd)])
                response = self.client.post(INVOICES_URL, payload, format="json")
                self.assertEqual(response.status_code, 201, response.data)
                line = PurchaseInvoiceItem.objects.get(invoice_id=response.data["id"])
                self.assertEqual(line.unit_cost_usd, Decimal(expected))

    def test_DEC_08_float_artifact_syp_is_accepted_and_rounded(self):
        # The original client error: 22.35 * 157 = 3508.9500000000003.
        payload = self.purchase_payload([(self.p1, 1, "22.35")])
        payload["items"][0]["unit_cost_syp"] = "3508.9500000000003"

        response = self.client.post(INVOICES_URL, payload, format="json")

        self.assertEqual(response.status_code, 201, response.data)
        line = PurchaseInvoiceItem.objects.get(invoice_id=response.data["id"])
        self.assertEqual(line.unit_cost_syp, Decimal("3508.95"))

    def test_DEC_11_total_rounded_once_after_summing_lines(self):
        invoice = self.create_purchase([
            (self.products[0], 1, "1.2346"),
            (self.products[1], 1, "5.1234"),
            (self.products[2], 1, "22"),
        ])
        self.assertEqual(invoice.total_amount_usd, Decimal("28.36"))
        self.assertEqual(invoice.total_amount_syp, Decimal("4452.21"))
        self.assertEqual(invoice.payments.get().amount, Decimal("28.36"))

    def test_DEC_13_non_numeric_costs_are_rejected(self):
        for usd in ("abc", "NaN", "Infinity"):
            with self.subTest(usd=usd):
                payload = self.purchase_payload([(self.p1, 1, "1")])
                payload["items"][0]["unit_cost_usd"] = usd
                response = self.client.post(INVOICES_URL, payload, format="json")
                self.assertEqual(response.status_code, 400)
        self.assert_nothing_posted()

    def test_DEC_13_negative_cost_is_rejected(self):
        response = self.post_purchase([(self.p1, 1, "-1")])
        self.assertEqual(response.status_code, 400)
        self.assert_nothing_posted()

    def test_DEC_17_KI_07_server_recomputes_syp(self):
        # KI-07: the SYP unit is derived from USD and the invoice rate;
        # a tampered or missing client SYP value is ignored.
        payload = self.purchase_payload([(self.p1, 3, "22.347")])
        payload["items"][0]["unit_cost_syp"] = "1"
        response = self.client.post(INVOICES_URL, payload, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        invoice = PurchaseInvoice.objects.get(pk=response.data["id"])
        self.assertEqual(invoice.items.get().unit_cost_syp, Decimal("3508.479"))
        self.assertEqual(invoice.total_amount_syp, Decimal("10525.44"))

        payload = self.purchase_payload([(self.p1, 1, "22.35")])
        del payload["items"][0]["unit_cost_syp"]
        response = self.client.post(INVOICES_URL, payload, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        line = PurchaseInvoiceItem.objects.get(invoice_id=response.data["id"])
        self.assertEqual(line.unit_cost_syp, Decimal("3508.95"))

    def test_DEC_17_tampered_status_is_ignored(self):
        invoice = self.create_purchase(
            [(self.p1, 3, "10.1234")], "credit", status="paid"
        )
        self.assertEqual(invoice.status, "unpaid")
        self.assertEqual(invoice.total_amount_usd, Decimal("30.37"))
        self.assertEqual(invoice.total_amount_syp, Decimal("4768.12"))


class PurchaseInvoiceFlowTests(PurchaseTestDataMixin, TestCase):

    def setUp(self):
        self.create_purchase_fixture()

    def test_PUR_01_cash_purchase_pi_0057(self):
        invoice = self.create_pi_0057()

        self.assertEqual(invoice.status, "paid")
        self.assertEqual(invoice.total_amount_usd, Decimal("1050.31"))
        self.assertEqual(invoice.total_amount_syp, Decimal("164898.04"))
        self.assertEqual(
            [self.stock(product) for product in self.products],
            [Decimal(quantity) for quantity, _ in PI_0057_LINES],
        )

        payment = invoice.payments.get()
        self.assertEqual(payment.amount, Decimal("1050.31"))
        self.assertEqual(payment.cash_box, self.cash_box)
        withdrawal = CashBoxTransaction.objects.get()
        self.assertEqual(withdrawal.transaction_type, "out")
        self.assertEqual(withdrawal.amount, Decimal("1050.31"))
        self.assertEqual(get_purchase_invoice_balance(invoice)["remaining"], 0)

    def test_PUR_03_credit_purchase(self):
        invoice = self.create_purchase([(self.p1, 3, "10.1234")], "credit")

        self.assertEqual(invoice.status, "unpaid")
        self.assertEqual(invoice.total_amount_usd, Decimal("30.37"))
        self.assertEqual(invoice.total_amount_syp, Decimal("4768.12"))
        self.assertEqual(self.stock(self.p1), Decimal("3"))
        self.assertFalse(invoice.payments.exists())
        self.assertFalse(CashBoxTransaction.objects.exists())
        self.assertEqual(
            get_purchase_invoice_balance(invoice)["remaining"], Decimal("30.37")
        )

    def test_PUR_04_missing_box_due_date_and_wrong_branch(self):
        cases = {
            "cash without box": dict(payment_type="cash", cash_box=None),
            "credit without due date": dict(payment_type="credit", due_date=None),
            "box of another branch": dict(cash_box=self.other_branch_box.id),
        }
        for name, overrides in cases.items():
            with self.subTest(name):
                payment_type = overrides.pop("payment_type", "cash")
                response = self.post_purchase(
                    [(self.p1, 1, "10")], payment_type, **overrides
                )
                self.assertEqual(response.status_code, 400)
        self.assert_nothing_posted()

    def test_PUR_05_invalid_quantities_are_rejected(self):
        for quantity in (0, -1, "1.5"):
            with self.subTest(quantity=quantity):
                response = self.post_purchase([(self.p1, quantity, "10")])
                self.assertEqual(response.status_code, 400)
        self.assert_nothing_posted()

    def test_PUR_05_empty_invoice_is_rejected(self):
        response = self.post_purchase([])
        self.assertEqual(response.status_code, 400)
        self.assert_nothing_posted()

    def test_PUR_05_duplicate_lines_add_up(self):
        self.create_purchase([(self.p1, 2, "10"), (self.p1, 3, "10")], "credit")
        self.assertEqual(self.stock(self.p1), Decimal("5"))

    def test_PUR_06_no_cash_sufficiency_check(self):
        # Owner policy: cash purchases are not limited by box balance.
        invoice = self.create_purchase([(self.p1, 1, "100")])
        self.assertEqual(invoice.status, "paid")
        self.assertEqual(self.cash_balance(), Decimal("-100.00"))

    def test_service_purchase_has_no_stock_movement(self):
        self.create_purchase([(self.service, 1, "20.1234")])
        self.assertFalse(Inventory.objects.exists())

    def test_unknown_exchange_rate_is_rejected_cleanly(self):
        response = self.post_purchase([(self.p1, 1, "10")], exchange_rate=999999)
        self.assertEqual(response.status_code, 400)
        self.assert_nothing_posted()


class PurchasePaymentTests(PurchaseTestDataMixin, TestCase):

    def setUp(self):
        self.create_purchase_fixture()
        self.invoice = self.create_purchase([(self.p1, 3, "10.1234")], "credit")

    def test_PAY_01_02_partial_then_full_payment(self):
        response = self.pay(self.invoice, "10.00")
        self.assertEqual(response.status_code, 201, response.data)
        self.invoice.refresh_from_db()
        self.assertEqual(self.invoice.status, "partial")
        self.assertEqual(
            get_purchase_invoice_balance(self.invoice)["remaining"],
            Decimal("20.37"),
        )
        self.assertEqual(self.cash_balance(), Decimal("-10.00"))

        response = self.pay(self.invoice, "20.37")
        self.assertEqual(response.status_code, 201, response.data)
        self.invoice.refresh_from_db()
        self.assertEqual(self.invoice.status, "paid")
        self.assertEqual(get_purchase_invoice_balance(self.invoice)["remaining"], 0)
        self.assertEqual(self.cash_balance(), Decimal("-30.37"))

    def test_PAY_04_invalid_payments_are_rejected(self):
        cases = {
            "overpayment": ("30.38", self.cash_box),
            "zero": ("0", self.cash_box),
            "negative": ("-1", self.cash_box),
            "box of another branch": ("10", self.other_branch_box),
        }
        for name, (amount, cash_box) in cases.items():
            with self.subTest(name):
                self.assertEqual(self.pay(self.invoice, amount, cash_box).status_code, 400)

        self.assertFalse(self.invoice.payments.exists())
        self.assertFalse(CashBoxTransaction.objects.exists())

    def test_PAY_04_cash_invoice_rejects_manual_payment(self):
        cash_invoice = self.create_purchase([(self.p1, 1, "10")])

        self.assertEqual(self.pay(cash_invoice, "1.00").status_code, 400)
        self.assertEqual(cash_invoice.payments.count(), 1)

    def test_PAY_05_more_than_two_decimal_places_is_rejected(self):
        for amount in ("10.1234", "10.125"):
            with self.subTest(amount=amount):
                self.assertEqual(self.pay(self.invoice, amount).status_code, 400)
        self.assertFalse(CashBoxTransaction.objects.exists())
