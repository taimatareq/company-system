"""
Sales return tests: cumulative rounding, refunds, cash box rules, stock.

Test IDs refer to docs/TEST_CASES.md (RET-*). Uses the shared sales
fixture (rate 157, opening stock 34/25/25) and the real API endpoints.
"""
from decimal import Decimal

from django.test import TestCase

from cashboxes.models import CashBoxTransaction
from inventory.models import Inventory
from sales.services import get_sales_invoice_balance
from sales.tests import OPENING_STOCK, SalesTestDataMixin

from .models import SalesReturn, SalesReturnRefund


RETURNS_URL = "/api/sales-returns/"


class SalesReturnTestMixin(SalesTestDataMixin):

    def setUp(self):
        self.create_sales_fixture()

    # ---- API helpers ---------------------------------------------------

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
        return SalesReturn.objects.get(pk=response.data["id"])

    def confirm(self, sales_return, cash_box=None):
        data = {"cash_box_id": cash_box.id} if cash_box else {}
        return self.client.post(
            f"{RETURNS_URL}{sales_return.id}/confirm/", data, format="json"
        )

    def return_and_confirm(self, invoice, lines, cash_box=None):
        sales_return = self.create_draft(invoice, lines)
        response = self.confirm(sales_return, cash_box)
        self.assertEqual(response.status_code, 200, response.data)
        sales_return.refresh_from_db()
        return sales_return

    def lines(self, invoice):
        return list(invoice.items.order_by("id"))

    def refund_of(self, sales_return):
        refunds = list(sales_return.refunds.all())
        return sum((refund.amount for refund in refunds), Decimal("0.00"))

    def balance(self, invoice):
        return get_sales_invoice_balance(invoice)


class SalesReturnCumulativeRoundingTests(SalesReturnTestMixin, TestCase):

    def test_RET_03_partial_then_full_return_of_si_0081(self):
        invoice = self.create_si_0081()
        first, second, third = self.lines(invoice)
        cash_before_sale = Decimal("0.00")

        expected_steps = [
            # lines, return USD, return SYP, refund, net total, stock
            ([(first, 1)], "22.35", "3508.48", "22.35", "70.06", ("32", "23", "24")),
            ([(first, 1)], "22.34", "3508.48", "22.34", "47.72", ("33", "23", "24")),
            (
                [(first, 1), (second, 2), (third, 1)],
                "47.72", "7491.61", "47.72", "0.00", ("34", "25", "25"),
            ),
        ]

        for step, (lines, usd, syp, refund, net, stock) in enumerate(
            expected_steps, start=1
        ):
            with self.subTest(step=step):
                sales_return = self.return_and_confirm(
                    invoice, lines, self.cash_box
                )
                self.assertEqual(sales_return.status, "confirmed")
                self.assertEqual(sales_return.total_amount_usd, Decimal(usd))
                self.assertEqual(sales_return.total_amount_syp, Decimal(syp))
                self.assertEqual(self.refund_of(sales_return), Decimal(refund))

                balance = self.balance(invoice)
                self.assertEqual(balance["net_total"], Decimal(net))
                self.assertEqual(balance["remaining"], 0)
                self.assertEqual(balance["refundable"], 0)

                self.assertEqual(
                    [self.stock(product) for product in self.products],
                    [Decimal(quantity) for quantity in stock],
                )

        # Full return reconciles exactly to the original invoice.
        returns = SalesReturn.objects.filter(invoice=invoice)
        self.assertEqual(
            sum(r.total_amount_usd for r in returns), invoice.total_amount_usd
        )
        self.assertEqual(
            sum(r.total_amount_syp for r in returns), invoice.total_amount_syp
        )
        self.assertEqual(
            [self.stock(product) for product in self.products],
            list(OPENING_STOCK),
        )
        # Sale deposit 92.41 and refunds 22.35 + 22.34 + 47.72 cancel out.
        self.assertEqual(CashBoxTransaction.objects.count(), 4)
        self.assertEqual(self.cash_balance(), cash_before_sale)

    def test_RET_18_draft_preview_is_recalculated_after_other_confirmations(self):
        invoice = self.create_si_0081()
        first = self.lines(invoice)[0]

        draft_a = self.create_draft(invoice, [(first, 1)])
        draft_b = self.create_draft(invoice, [(first, 1)])

        preview = self.client.get(f"{RETURNS_URL}{draft_b.id}/").data
        self.assertEqual(Decimal(preview["total_amount_usd"]), Decimal("22.35"))

        self.assertEqual(self.confirm(draft_a, self.cash_box).status_code, 200)

        preview = self.client.get(f"{RETURNS_URL}{draft_b.id}/").data
        self.assertEqual(Decimal(preview["total_amount_usd"]), Decimal("22.34"))

        self.assertEqual(self.confirm(draft_b, self.cash_box).status_code, 200)
        draft_b.refresh_from_db()
        self.assertEqual(draft_b.total_amount_usd, Decimal("22.34"))
        self.assertEqual(self.refund_of(draft_b), Decimal("22.34"))

    def test_RET_14_return_uses_original_invoice_prices(self):
        invoice = self.create_si_0081()
        first = self.lines(invoice)[0]

        self.rate.usd_to_syp = Decimal("160")
        self.rate.save()
        self.p1.retail_price = Decimal("99.00")
        self.p1.save()

        sales_return = self.return_and_confirm(invoice, [(first, 1)], self.cash_box)

        item = sales_return.items.get()
        self.assertEqual(item.unit_price_usd, Decimal("22.347"))
        self.assertEqual(item.unit_price_syp, Decimal("3508.479"))
        self.assertEqual(sales_return.total_amount_usd, Decimal("22.35"))
        self.assertEqual(sales_return.total_amount_syp, Decimal("3508.48"))


class SalesReturnCreditTests(SalesReturnTestMixin, TestCase):
    """Credit invoice 3 x 10.1234 = 30.37 USD."""

    def setUp(self):
        super().setUp()
        self.invoice = self.create_invoice([(self.p1, 3, "10.1234")], "credit")
        self.line = self.lines(self.invoice)[0]

    def test_RET_05_unpaid_credit_return_reduces_debt_without_box(self):
        sales_return = self.return_and_confirm(self.invoice, [(self.line, 1)])

        self.assertEqual(sales_return.total_amount_usd, Decimal("10.12"))
        self.assertFalse(sales_return.refunds.exists())
        self.assertFalse(CashBoxTransaction.objects.exists())
        self.assertEqual(self.balance(self.invoice)["net_total"], Decimal("20.25"))
        self.assertEqual(self.balance(self.invoice)["remaining"], Decimal("20.25"))
        self.assertEqual(self.stock(self.p1), Decimal("32"))

    def test_RET_06_partly_paid_return_within_debt_needs_no_refund(self):
        self.assertEqual(self.pay(self.invoice, "10.00").status_code, 201)

        sales_return = self.return_and_confirm(self.invoice, [(self.line, 1)])

        self.assertFalse(sales_return.refunds.exists())
        self.assertEqual(self.balance(self.invoice)["remaining"], Decimal("10.25"))
        self.assertEqual(self.cash_balance(), Decimal("10.00"))

    def test_RET_07_return_above_debt_refunds_difference(self):
        self.assertEqual(self.pay(self.invoice, "25.00").status_code, 201)
        sales_return = self.create_draft(self.invoice, [(self.line, 1)])

        # Refund 4.75 is due, so a cash box is required.
        response = self.confirm(sales_return)
        self.assertEqual(response.status_code, 400)
        sales_return.refresh_from_db()
        self.assertEqual(sales_return.status, "draft")
        self.assertEqual(self.stock(self.p1), Decimal("31"))
        self.assertEqual(self.cash_balance(), Decimal("25.00"))

        response = self.confirm(sales_return, self.cash_box)
        self.assertEqual(response.status_code, 200, response.data)
        sales_return.refresh_from_db()

        self.assertEqual(self.refund_of(sales_return), Decimal("4.75"))
        balance = self.balance(self.invoice)
        self.assertEqual(balance["net_total"], Decimal("20.25"))
        self.assertEqual(balance["net_paid"], Decimal("20.25"))
        self.assertEqual(balance["remaining"], 0)
        self.assertEqual(self.cash_balance(), Decimal("20.25"))
        self.assertEqual(self.stock(self.p1), Decimal("32"))

    def test_RET_08_full_return_of_unpaid_credit_invoice(self):
        sales_return = self.return_and_confirm(self.invoice, [(self.line, 3)])

        self.assertEqual(sales_return.total_amount_usd, Decimal("30.37"))
        self.assertEqual(sales_return.total_amount_syp, Decimal("4768.12"))
        self.assertFalse(sales_return.refunds.exists())
        self.assertFalse(CashBoxTransaction.objects.exists())
        balance = self.balance(self.invoice)
        self.assertEqual(balance["net_total"], 0)
        self.assertEqual(balance["remaining"], 0)
        self.assertEqual(self.stock(self.p1), Decimal("34"))

    def test_RET_09_full_return_of_fully_paid_credit_invoice(self):
        self.assertEqual(self.pay(self.invoice, "30.37").status_code, 201)

        sales_return = self.return_and_confirm(
            self.invoice, [(self.line, 3)], self.cash_box
        )

        self.assertEqual(self.refund_of(sales_return), Decimal("30.37"))
        self.assertEqual(SalesReturnRefund.objects.count(), 1)
        self.assertEqual(self.cash_balance(), 0)
        balance = self.balance(self.invoice)
        self.assertEqual(balance["net_total"], 0)
        self.assertEqual(balance["net_paid"], 0)


class SalesReturnValidationTests(SalesReturnTestMixin, TestCase):

    def setUp(self):
        super().setUp()
        self.invoice = self.create_si_0081()
        self.first = self.lines(self.invoice)[0]

    def assert_unchanged_after_sale(self):
        self.assertEqual(
            [self.stock(product) for product in self.products],
            [Decimal("31"), Decimal("23"), Decimal("24")],
        )
        self.assertEqual(CashBoxTransaction.objects.count(), 1)
        self.assertFalse(SalesReturnRefund.objects.exists())

    def test_RET_01_draft_has_no_effect_and_can_be_edited_and_deleted(self):
        sales_return = self.create_draft(self.invoice, [(self.first, 1)])
        self.assert_unchanged_after_sale()

        url = f"{RETURNS_URL}{sales_return.id}/"
        response = self.client.patch(
            url,
            {"items": [{"invoice_item": self.first.id, "quantity": "2"}]},
            format="json",
        )
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(sales_return.items.get().quantity, Decimal("2"))
        self.assert_unchanged_after_sale()

        self.assertEqual(self.client.delete(url).status_code, 204)
        self.assertFalse(SalesReturn.objects.exists())
        self.assert_unchanged_after_sale()

    def test_RET_04_refund_box_must_belong_to_invoice_branch(self):
        sales_return = self.create_draft(self.invoice, [(self.first, 1)])

        for cash_box in (None, self.other_branch_box):
            with self.subTest(cash_box=cash_box):
                response = self.confirm(sales_return, cash_box)
                self.assertEqual(response.status_code, 400)

        sales_return.refresh_from_db()
        self.assertEqual(sales_return.status, "draft")
        self.assert_unchanged_after_sale()

    def test_RET_10_cannot_return_more_than_sold(self):
        cases = {
            "above sold": [(self.first, 4)],
            "duplicate lines above sold": [(self.first, 2), (self.first, 2)],
            "fractional": [(self.first, "0.5")],
            "zero": [(self.first, 0)],
        }
        for name, lines in cases.items():
            with self.subTest(name):
                self.assertEqual(self.post_return(self.invoice, lines).status_code, 400)

        self.return_and_confirm(self.invoice, [(self.first, 3)], self.cash_box)
        response = self.post_return(self.invoice, [(self.first, 1)])
        self.assertEqual(response.status_code, 400)

    def test_RET_10_item_from_another_invoice_is_rejected(self):
        other_invoice = self.create_invoice([(self.p1, 1, "10")])
        other_line = self.lines(other_invoice)[0]

        response = self.post_return(self.invoice, [(other_line, 1)])

        self.assertEqual(response.status_code, 400)
        self.assertFalse(SalesReturn.objects.exists())

    def test_RET_12_confirmed_return_is_immutable(self):
        sales_return = self.return_and_confirm(
            self.invoice, [(self.first, 1)], self.cash_box
        )
        url = f"{RETURNS_URL}{sales_return.id}/"

        self.assertEqual(self.confirm(sales_return, self.cash_box).status_code, 400)
        self.assertEqual(
            self.client.patch(url, {"reason": "changed"}, format="json").status_code,
            400,
        )
        self.assertEqual(self.client.delete(url).status_code, 400)

        self.assertEqual(SalesReturnRefund.objects.count(), 1)
        self.assertEqual(CashBoxTransaction.objects.count(), 2)
        self.assertEqual(self.stock(self.p1), Decimal("32"))

    def test_RET_19_service_return_moves_money_not_stock(self):
        invoice = self.create_invoice([(self.service, 1, "20.1234")])
        inventory_rows = Inventory.objects.count()

        sales_return = self.return_and_confirm(
            invoice, [(self.lines(invoice)[0], 1)], self.cash_box
        )

        self.assertEqual(sales_return.total_amount_usd, Decimal("20.12"))
        self.assertEqual(self.refund_of(sales_return), Decimal("20.12"))
        self.assertEqual(Inventory.objects.count(), inventory_rows)


class SalesReturnRefundReceiptTests(SalesReturnTestMixin, TestCase):

    def setUp(self):
        super().setUp()
        self.invoice = self.create_si_0081()
        self.first = self.lines(self.invoice)[0]

    def receipt(self, sales_return, language):
        return self.client.get(
            f"{RETURNS_URL}{sales_return.id}/refund-receipt/?lang={language}"
        )

    def test_RET_15_refund_receipt_renders_in_both_languages(self):
        sales_return = self.return_and_confirm(
            self.invoice, [(self.first, 1)], self.cash_box
        )
        transactions = CashBoxTransaction.objects.count()

        for language in ("ar", "en"):
            with self.subTest(language=language):
                response = self.receipt(sales_return, language)
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, "22.35")

        # Printing must not post anything.
        self.assertEqual(CashBoxTransaction.objects.count(), transactions)

    def test_RET_15_no_receipt_for_draft_or_return_without_refund(self):
        draft = self.create_draft(self.invoice, [(self.first, 1)])
        self.assertEqual(self.receipt(draft, "ar").status_code, 404)

        credit = self.create_invoice([(self.p1, 1, "10")], "credit")
        no_refund = self.return_and_confirm(credit, [(self.lines(credit)[0], 1)])
        self.assertEqual(self.receipt(no_refund, "ar").status_code, 404)
