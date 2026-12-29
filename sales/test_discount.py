"""
Invoice-level sales discount (owner decision 2026-12-22).

- An amount in USD or a percent of the subtotal; one discount per invoice.
- total_amount_usd / total_amount_syp stay the amount owed (after discount).
- Returns give back each line's share of the discount; returning everything
  gives exactly the invoice total, in USD and SYP.

Synthetic data only: the shared sales fixture (rate 157, stock 34/25/25).
"""
from decimal import Decimal

from django.test import TestCase

from cashboxes.models import CashBoxTransaction
from inventory.models import Inventory
from inventory.services import get_latest_quantity
from returns.test_sales_returns_decimal import SalesReturnTestMixin

from .models import SalesInvoice, SalesPayment
from .services import get_sales_invoice_balance
from .tests import OPENING_STOCK


class SalesDiscountTests(SalesReturnTestMixin, TestCase):

    def si_0081_lines(self):
        return [
            (self.p1, 3, "22.347"),
            (self.p2, 2, "10.1234"),
            (self.p3, 1, "5.12345"),
        ]

    def stock(self):
        return tuple(
            get_latest_quantity(self.warehouse.id, item.id)
            for item in (self.p1, self.p2, self.p3)
        )

    # ---- invoice ---------------------------------------------------------

    def test_invoice_without_discount_is_unchanged(self):
        invoice = self.create_invoice(self.si_0081_lines())

        self.assertEqual(invoice.discount_type, "none")
        self.assertEqual(invoice.subtotal_usd, Decimal("92.41"))
        self.assertEqual(invoice.subtotal_syp, Decimal("14508.57"))
        self.assertEqual(invoice.discount_amount_usd, Decimal("0.00"))
        self.assertEqual(invoice.total_amount_usd, Decimal("92.41"))
        self.assertEqual(invoice.total_amount_syp, Decimal("14508.57"))

    def test_amount_discount_on_cash_sale(self):
        invoice = self.create_invoice(
            self.si_0081_lines(),
            discount_type="amount",
            discount_value="2.41",
        )

        self.assertEqual(invoice.subtotal_usd, Decimal("92.41"))
        self.assertEqual(invoice.discount_amount_usd, Decimal("2.41"))
        # 2.41 x 157 = 378.37
        self.assertEqual(invoice.discount_amount_syp, Decimal("378.37"))
        self.assertEqual(invoice.total_amount_usd, Decimal("90.00"))
        self.assertEqual(invoice.total_amount_syp, Decimal("14130.20"))
        self.assertEqual(invoice.status, "paid")

        # The cash sale is settled once, for the amount after discount.
        payments = SalesPayment.objects.filter(invoice=invoice)
        self.assertEqual(payments.count(), 1)
        self.assertEqual(payments.get().amount, Decimal("90.00"))
        cash_in = CashBoxTransaction.objects.filter(
            cash_box=self.cash_box, transaction_type="in"
        )
        self.assertEqual(cash_in.count(), 1)
        self.assertEqual(cash_in.get().amount, Decimal("90.00"))

    def test_percent_discount_on_credit_sale(self):
        invoice = self.create_invoice(
            self.si_0081_lines(),
            payment_type="credit",
            discount_type="percent",
            discount_value="10",
        )

        # 10% of 92.41 = 9.241 -> 9.24; SYP 9.24 x 157 = 1450.68
        self.assertEqual(invoice.discount_amount_usd, Decimal("9.24"))
        self.assertEqual(invoice.discount_amount_syp, Decimal("1450.68"))
        self.assertEqual(invoice.total_amount_usd, Decimal("83.17"))
        self.assertEqual(invoice.total_amount_syp, Decimal("13057.89"))
        self.assertEqual(invoice.status, "unpaid")
        self.assertEqual(
            get_sales_invoice_balance(invoice)["remaining"], Decimal("83.17")
        )
        self.assertFalse(SalesPayment.objects.filter(invoice=invoice).exists())

    def test_payment_cannot_exceed_total_after_discount(self):
        invoice = self.create_invoice(
            self.si_0081_lines(),
            payment_type="credit",
            discount_type="amount",
            discount_value="2.41",
        )
        too_much = self.client.post("/api/sales-payments/", {
            "invoice": invoice.id,
            "cash_box": self.cash_box.id,
            "payment_date": "2026-12-22T10:00:00Z",
            "amount": "90.01",
        }, format="json")
        self.assertEqual(too_much.status_code, 400, too_much.data)

        exact = self.client.post("/api/sales-payments/", {
            "invoice": invoice.id,
            "cash_box": self.cash_box.id,
            "payment_date": "2026-12-22T10:00:00Z",
            "amount": "90.00",
        }, format="json")
        self.assertEqual(exact.status_code, 201, exact.data)
        invoice.refresh_from_db()
        self.assertEqual(invoice.status, "paid")

    def test_invalid_discounts_are_rejected_and_change_nothing(self):
        cases = [
            ("amount", "92.41"),    # equal to the subtotal
            ("amount", "100"),      # above the subtotal
            ("amount", "0"),
            ("amount", "-1"),
            ("amount", "1.005"),    # more than 2 decimal places
            ("percent", "100"),
            ("percent", "0"),
            ("percent", "150"),
            ("amount", None),
            ("free", "5"),          # unknown type
        ]
        for discount_type, value in cases:
            with self.subTest(discount_type=discount_type, value=value):
                overrides = {"discount_type": discount_type}
                if value is not None:
                    overrides["discount_value"] = value
                response = self.post_invoice(self.si_0081_lines(), **overrides)
                self.assertEqual(response.status_code, 400, response.data)

        self.assertEqual(SalesInvoice.objects.count(), 0)
        self.assertEqual(self.stock(), OPENING_STOCK)
        self.assertFalse(CashBoxTransaction.objects.exists())

    def test_discount_value_ignored_when_type_is_none(self):
        invoice = self.create_invoice(
            self.si_0081_lines(), discount_type="none", discount_value="5"
        )
        self.assertEqual(invoice.discount_value, Decimal("0.00"))
        self.assertEqual(invoice.total_amount_usd, Decimal("92.41"))

    def test_api_returns_discount_fields(self):
        invoice = self.create_invoice(
            self.si_0081_lines(), discount_type="percent", discount_value="10"
        )
        data = self.client.get(f"/api/sales-invoices/{invoice.id}/").data
        self.assertEqual(data["discount_type"], "percent")
        self.assertEqual(Decimal(data["discount_value"]), Decimal("10"))
        self.assertEqual(Decimal(data["subtotal_usd"]), Decimal("92.41"))
        self.assertEqual(Decimal(data["discount_amount_usd"]), Decimal("9.24"))
        self.assertEqual(Decimal(data["total_amount_usd"]), Decimal("83.17"))

    def test_discount_amounts_cannot_be_written_directly(self):
        invoice = self.create_invoice(
            self.si_0081_lines(),
            discount_type="amount",
            discount_value="2.41",
            discount_amount_usd="50",
            subtotal_usd="1000",
        )
        self.assertEqual(invoice.discount_amount_usd, Decimal("2.41"))
        self.assertEqual(invoice.subtotal_usd, Decimal("92.41"))

    # ---- returns ---------------------------------------------------------

    def test_return_gives_back_share_of_discount(self):
        # 4 x 25 = 100, discount 10 -> owes 90. Returning 2 (worth 50) -> 45.
        invoice = self.create_invoice(
            [(self.p1, 4, "25")],
            payment_type="credit",
            discount_type="amount",
            discount_value="10",
        )
        self.assertEqual(invoice.total_amount_usd, Decimal("90.00"))
        self.assertEqual(invoice.total_amount_syp, Decimal("14130.00"))

        (line,) = self.lines(invoice)
        sales_return = self.return_and_confirm(invoice, [(line, 2)])

        self.assertEqual(sales_return.total_amount_usd, Decimal("45.00"))
        self.assertEqual(sales_return.total_amount_syp, Decimal("7065.00"))
        self.assertEqual(self.balance(invoice)["remaining"], Decimal("45.00"))
        self.assertEqual(self.refund_of(sales_return), Decimal("0.00"))

    def test_full_return_in_steps_reconciles_to_discounted_total(self):
        invoice = self.create_invoice(
            self.si_0081_lines(), discount_type="percent", discount_value="10"
        )
        l1, l2, l3 = self.lines(invoice)

        first = self.return_and_confirm(invoice, [(l1, 1)], self.cash_box)
        second = self.return_and_confirm(invoice, [(l1, 2)], self.cash_box)
        third = self.return_and_confirm(
            invoice, [(l2, 2), (l3, 1)], self.cash_box
        )

        self.assertEqual(
            [r.total_amount_usd for r in (first, second, third)],
            [Decimal("20.12"), Decimal("40.22"), Decimal("22.83")],
        )
        self.assertEqual(
            [r.total_amount_syp for r in (first, second, third)],
            [Decimal("3157.67"), Decimal("6315.35"), Decimal("3584.87")],
        )

        returned_usd = sum(r.total_amount_usd for r in (first, second, third))
        returned_syp = sum(r.total_amount_syp for r in (first, second, third))
        self.assertEqual(returned_usd, invoice.total_amount_usd)
        self.assertEqual(returned_syp, invoice.total_amount_syp)

        # Cash sale: everything paid comes back, nothing more.
        refunded = sum(self.refund_of(r) for r in (first, second, third))
        self.assertEqual(refunded, Decimal("83.17"))
        balance = self.balance(invoice)
        self.assertEqual(balance["net_total"], Decimal("0.00"))
        self.assertEqual(balance["refundable"], Decimal("0.00"))
        self.assertEqual(self.stock(), OPENING_STOCK)

        # Cash box: +83.17 at sale, -83.17 in refunds.
        cash = CashBoxTransaction.objects.filter(cash_box=self.cash_box)
        cash_in = sum(t.amount for t in cash if t.transaction_type == "in")
        cash_out = sum(t.amount for t in cash if t.transaction_type == "out")
        self.assertEqual(cash_in, Decimal("83.17"))
        self.assertEqual(cash_out, Decimal("83.17"))

    def test_draft_return_preview_includes_discount(self):
        invoice = self.create_invoice(
            [(self.p1, 4, "25")],
            payment_type="credit",
            discount_type="percent",
            discount_value="10",
        )
        (line,) = self.lines(invoice)
        draft = self.create_draft(invoice, [(line, 1)])
        # 25 less 10% = 22.50
        self.assertEqual(draft.total_amount_usd, Decimal("22.50"))

    # ---- printed documents -------------------------------------------------

    def test_print_and_receipts_show_the_discount(self):
        invoice = self.create_invoice(
            self.si_0081_lines(), discount_type="percent", discount_value="10"
        )
        for url in (
            f"/api/sales-invoices/{invoice.id}/print/",
            f"/api/sales-invoices/{invoice.id}/cash-receipt/",
        ):
            for lang in ("ar", "en"):
                with self.subTest(url=url, lang=lang):
                    response = self.client.get(url, {"lang": lang})
                    self.assertEqual(response.status_code, 200)
                    html = response.content.decode("utf-8")
                    for text in ("92.41", "9.24", "83.17"):
                        self.assertIn(text, html)

        l1 = self.lines(invoice)[0]
        sales_return = self.return_and_confirm(invoice, [(l1, 1)], self.cash_box)
        response = self.client.get(
            f"/api/sales-returns/{sales_return.id}/refund-receipt/", {"lang": "en"}
        )
        html = response.content.decode("utf-8")
        # Line 22.35, share of discount 2.23, return value 20.12.
        self.assertIn("22.35", html)
        self.assertIn("-$2.23", html)
        self.assertIn("20.12", html)

    # ---- services (no stock) -------------------------------------------------

    def test_service_only_invoice_with_discount(self):
        # 1 x 20 service, 10% -> owes 18.00; SYP 3140 - 314 = 2826
        invoice = self.create_invoice(
            [(self.service, 1, "20")],
            payment_type="credit",
            discount_type="percent",
            discount_value="10",
        )
        self.assertEqual(invoice.discount_amount_usd, Decimal("2.00"))
        self.assertEqual(invoice.total_amount_usd, Decimal("18.00"))
        self.assertEqual(invoice.total_amount_syp, Decimal("2826.00"))
        self.assertEqual(self.balance(invoice)["remaining"], Decimal("18.00"))
        self.assertFalse(
            Inventory.objects.filter(item=self.service).exists()
        )
        self.assertEqual(self.stock(), OPENING_STOCK)

    def test_mixed_service_and_product_with_discount_and_service_return(self):
        # service 1 x 20 + product 2 x 15 = 50; discount 5 -> owes 45 (cash)
        invoice = self.create_invoice(
            [(self.service, 1, "20"), (self.p1, 2, "15")],
            discount_type="amount",
            discount_value="5",
        )
        self.assertEqual(invoice.subtotal_usd, Decimal("50.00"))
        self.assertEqual(invoice.total_amount_usd, Decimal("45.00"))
        self.assertEqual(invoice.total_amount_syp, Decimal("7065.00"))
        # Only the product leaves stock.
        self.assertEqual(
            get_latest_quantity(self.warehouse.id, self.p1.id),
            OPENING_STOCK[0] - 2,
        )
        self.assertFalse(
            Inventory.objects.filter(item=self.service).exists()
        )

        service_line = invoice.items.get(item=self.service)
        sales_return = self.return_and_confirm(
            invoice, [(service_line, 1)], self.cash_box
        )
        # 20 less its share of the discount: 20 x 45 / 50 = 18.00
        self.assertEqual(sales_return.total_amount_usd, Decimal("18.00"))
        self.assertEqual(sales_return.total_amount_syp, Decimal("2826.00"))
        self.assertEqual(self.refund_of(sales_return), Decimal("18.00"))
        # Returning a service does not touch stock.
        self.assertEqual(
            get_latest_quantity(self.warehouse.id, self.p1.id),
            OPENING_STOCK[0] - 2,
        )
        self.assertFalse(
            Inventory.objects.filter(item=self.service).exists()
        )

        product_line = invoice.items.get(item=self.p1)
        last = self.return_and_confirm(
            invoice, [(product_line, 2)], self.cash_box
        )
        self.assertEqual(last.total_amount_usd, Decimal("27.00"))
        self.assertEqual(
            sales_return.total_amount_usd + last.total_amount_usd,
            invoice.total_amount_usd,
        )
        self.assertEqual(self.stock(), OPENING_STOCK)
