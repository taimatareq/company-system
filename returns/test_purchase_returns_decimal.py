"""
Purchase return tests: cumulative rounding, supplier refunds, stock.

Test IDs refer to docs/TEST_CASES.md (RET-*). Uses the shared purchase
fixture (rate 157, zero opening stock) and the real API endpoints.
A supplier refund is cash IN to the box.
"""
from decimal import Decimal

from django.test import TestCase

from cashboxes.models import CashBoxTransaction
from inventory.models import Inventory
from purchases.services import get_purchase_invoice_balance
from purchases.tests import PI_0057_LINES, PurchaseTestDataMixin

from .models import PurchaseReturn, PurchaseReturnRefund


RETURNS_URL = "/api/purchase-returns/"


class PurchaseReturnTestMixin(PurchaseTestDataMixin):

    def setUp(self):
        self.create_purchase_fixture()

    def post_return(self, invoice, lines):
        return self.client.post(
            RETURNS_URL,
            {
                "invoice": invoice.id,
                "reason": "Test return",
                "items": [
                    {"invoice_item": invoice_item.id, "quantity": str(quantity)}
                    for invoice_item, quantity in lines
                ],
            },
            format="json",
        )

    def create_draft(self, invoice, lines):
        response = self.post_return(invoice, lines)
        self.assertEqual(response.status_code, 201, response.data)
        return PurchaseReturn.objects.get(pk=response.data["id"])

    def confirm(self, purchase_return, cash_box=None):
        data = {"cash_box_id": cash_box.id} if cash_box else {}
        return self.client.post(
            f"{RETURNS_URL}{purchase_return.id}/confirm/", data, format="json"
        )

    def return_and_confirm(self, invoice, lines, cash_box=None):
        purchase_return = self.create_draft(invoice, lines)
        response = self.confirm(purchase_return, cash_box)
        self.assertEqual(response.status_code, 200, response.data)
        purchase_return.refresh_from_db()
        return purchase_return

    def lines(self, invoice):
        return list(invoice.items.order_by("id"))

    def refund_of(self, purchase_return):
        return sum(
            (refund.amount for refund in purchase_return.refunds.all()),
            Decimal("0.00"),
        )

    def balance(self, invoice):
        return get_purchase_invoice_balance(invoice)


class PurchaseReturnCumulativeRoundingTests(PurchaseReturnTestMixin, TestCase):

    def test_RET_02_partial_then_full_return_of_pi_0057(self):
        invoice = self.create_pi_0057()
        lines = self.lines(invoice)
        first = lines[0]
        remaining_lines = [(first, 28)] + [
            (line, quantity)
            for line, (quantity, _) in zip(lines[1:], PI_0057_LINES[1:])
        ]

        expected_steps = [
            # lines, return USD, return SYP, refund, net total, first stock
            ([(first, 1)], "22.35", "3508.48", "22.35", "1027.96", "29"),
            ([(first, 1)], "22.34", "3508.48", "22.34", "1005.62", "28"),
            (remaining_lines, "1005.62", "157881.08", "1005.62", "0.00", "0"),
        ]

        for step, (return_lines, usd, syp, refund, net, stock) in enumerate(
            expected_steps, start=1
        ):
            with self.subTest(step=step):
                purchase_return = self.return_and_confirm(
                    invoice, return_lines, self.cash_box
                )
                self.assertEqual(purchase_return.total_amount_usd, Decimal(usd))
                self.assertEqual(purchase_return.total_amount_syp, Decimal(syp))
                self.assertEqual(self.refund_of(purchase_return), Decimal(refund))

                balance = self.balance(invoice)
                self.assertEqual(balance["net_total"], Decimal(net))
                self.assertEqual(balance["remaining"], 0)
                self.assertEqual(balance["refundable"], 0)
                self.assertEqual(self.stock(self.p1), Decimal(stock))

        returns = PurchaseReturn.objects.filter(invoice=invoice)
        self.assertEqual(
            sum(r.total_amount_usd for r in returns), Decimal("1050.31")
        )
        self.assertEqual(
            sum(r.total_amount_syp for r in returns), Decimal("164898.04")
        )
        self.assertEqual(
            [self.stock(product) for product in self.products], [0] * 5
        )
        # Purchase withdrawal 1050.31 and three supplier refunds cancel out.
        self.assertEqual(CashBoxTransaction.objects.count(), 4)
        self.assertEqual(self.cash_balance(), 0)

    def test_RET_14_return_uses_original_invoice_costs(self):
        invoice = self.create_pi_0057()

        self.rate.usd_to_syp = Decimal("160")
        self.rate.save()

        purchase_return = self.return_and_confirm(
            invoice, [(self.lines(invoice)[0], 1)], self.cash_box
        )
        item = purchase_return.items.get()
        self.assertEqual(item.unit_cost_usd, Decimal("22.347"))
        self.assertEqual(item.unit_cost_syp, Decimal("3508.479"))


class PurchaseReturnCreditTests(PurchaseReturnTestMixin, TestCase):
    """Credit purchase 3 x 10.1234 = 30.37 USD."""

    def setUp(self):
        super().setUp()
        self.invoice = self.create_purchase([(self.p1, 3, "10.1234")], "credit")
        self.line = self.lines(self.invoice)[0]

    def test_RET_05_unpaid_return_reduces_payable_without_box(self):
        purchase_return = self.return_and_confirm(self.invoice, [(self.line, 1)])

        self.assertEqual(purchase_return.total_amount_usd, Decimal("10.12"))
        self.assertFalse(purchase_return.refunds.exists())
        self.assertFalse(CashBoxTransaction.objects.exists())
        self.assertEqual(self.balance(self.invoice)["remaining"], Decimal("20.25"))
        self.assertEqual(self.stock(self.p1), Decimal("2"))

    def test_RET_06_partly_paid_return_within_payable_needs_no_refund(self):
        self.assertEqual(self.pay(self.invoice, "10.00").status_code, 201)

        purchase_return = self.return_and_confirm(self.invoice, [(self.line, 1)])

        self.assertFalse(purchase_return.refunds.exists())
        self.assertEqual(self.balance(self.invoice)["remaining"], Decimal("10.25"))

    def test_RET_07_supplier_refunds_overpaid_difference(self):
        self.assertEqual(self.pay(self.invoice, "25.00").status_code, 201)
        purchase_return = self.create_draft(self.invoice, [(self.line, 1)])

        self.assertEqual(self.confirm(purchase_return).status_code, 400)
        purchase_return.refresh_from_db()
        self.assertEqual(purchase_return.status, "draft")
        self.assertEqual(self.stock(self.p1), Decimal("3"))

        self.assertEqual(self.confirm(purchase_return, self.cash_box).status_code, 200)
        purchase_return.refresh_from_db()

        self.assertEqual(self.refund_of(purchase_return), Decimal("4.75"))
        refund = purchase_return.refunds.get()
        self.assertEqual(refund.cash_transaction.transaction_type, "in")
        balance = self.balance(self.invoice)
        self.assertEqual(balance["net_total"], Decimal("20.25"))
        self.assertEqual(balance["net_paid"], Decimal("20.25"))
        self.assertEqual(balance["remaining"], 0)
        self.assertEqual(self.cash_balance(), Decimal("-20.25"))

    def test_RET_08_full_return_of_unpaid_invoice(self):
        purchase_return = self.return_and_confirm(self.invoice, [(self.line, 3)])

        self.assertEqual(purchase_return.total_amount_usd, Decimal("30.37"))
        self.assertEqual(purchase_return.total_amount_syp, Decimal("4768.12"))
        self.assertFalse(CashBoxTransaction.objects.exists())
        self.assertEqual(self.balance(self.invoice)["remaining"], 0)
        self.assertEqual(self.stock(self.p1), 0)

    def test_RET_09_full_return_of_fully_paid_invoice(self):
        self.assertEqual(self.pay(self.invoice, "30.37").status_code, 201)

        purchase_return = self.return_and_confirm(
            self.invoice, [(self.line, 3)], self.cash_box
        )

        self.assertEqual(self.refund_of(purchase_return), Decimal("30.37"))
        self.assertEqual(PurchaseReturnRefund.objects.count(), 1)
        self.assertEqual(self.cash_balance(), 0)


class PurchaseReturnValidationTests(PurchaseReturnTestMixin, TestCase):

    def setUp(self):
        super().setUp()
        self.invoice = self.create_pi_0057()
        self.first = self.lines(self.invoice)[0]

    def test_RET_01_draft_has_no_effect_and_can_be_deleted(self):
        purchase_return = self.create_draft(self.invoice, [(self.first, 1)])
        self.assertEqual(self.stock(self.p1), Decimal("30"))
        self.assertEqual(CashBoxTransaction.objects.count(), 1)

        response = self.client.delete(f"{RETURNS_URL}{purchase_return.id}/")
        self.assertEqual(response.status_code, 204)
        self.assertFalse(PurchaseReturn.objects.exists())
        self.assertEqual(self.stock(self.p1), Decimal("30"))

    def test_RET_04_refund_box_must_belong_to_invoice_branch(self):
        purchase_return = self.create_draft(self.invoice, [(self.first, 1)])

        for cash_box in (None, self.other_branch_box):
            with self.subTest(cash_box=cash_box):
                self.assertEqual(self.confirm(purchase_return, cash_box).status_code, 400)

        purchase_return.refresh_from_db()
        self.assertEqual(purchase_return.status, "draft")
        self.assertEqual(self.stock(self.p1), Decimal("30"))
        self.assertEqual(CashBoxTransaction.objects.count(), 1)

    def test_RET_10_cannot_return_more_than_purchased(self):
        for lines in ([(self.first, 31)], [(self.first, 20), (self.first, 11)]):
            with self.subTest(lines=lines):
                self.assertEqual(self.post_return(self.invoice, lines).status_code, 400)
        self.assertFalse(PurchaseReturn.objects.exists())

    def test_RET_11_cannot_return_more_than_current_stock(self):
        # 25 of the 30 units were sold elsewhere: latest snapshot is 5.
        Inventory.objects.create(
            warehouse=self.warehouse,
            item=self.p1,
            quantity=Decimal("5"),
            operation_type="sale",
        )
        purchase_return = self.create_draft(self.invoice, [(self.first, 6)])

        self.assertEqual(self.confirm(purchase_return, self.cash_box).status_code, 400)

        purchase_return.refresh_from_db()
        self.assertEqual(purchase_return.status, "draft")
        self.assertEqual(self.stock(self.p1), Decimal("5"))
        self.assertEqual(CashBoxTransaction.objects.count(), 1)
        self.assertFalse(PurchaseReturnRefund.objects.exists())

    def test_RET_12_confirmed_return_is_immutable(self):
        purchase_return = self.return_and_confirm(
            self.invoice, [(self.first, 1)], self.cash_box
        )
        url = f"{RETURNS_URL}{purchase_return.id}/"

        self.assertEqual(self.confirm(purchase_return, self.cash_box).status_code, 400)
        self.assertEqual(self.client.delete(url).status_code, 400)
        self.assertEqual(PurchaseReturnRefund.objects.count(), 1)
        self.assertEqual(self.stock(self.p1), Decimal("29"))


class PurchaseReturnRefundReceiptTests(PurchaseReturnTestMixin, TestCase):

    def test_RET_15_refund_receipt_renders_in_both_languages(self):
        invoice = self.create_pi_0057()
        purchase_return = self.return_and_confirm(
            invoice, [(self.lines(invoice)[0], 1)], self.cash_box
        )
        transactions = CashBoxTransaction.objects.count()

        for language in ("ar", "en"):
            with self.subTest(language=language):
                response = self.client.get(
                    f"{RETURNS_URL}{purchase_return.id}/refund-receipt/?lang={language}"
                )
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, "22.35")

        self.assertEqual(CashBoxTransaction.objects.count(), transactions)
