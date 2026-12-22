"""
Purchase-side reports and printable receipts, plus the expense receipt
(TEST_CASES RPT-*, PRN-*).

Scenario: PI-0057 equivalent cash purchase ($1050.31), one unit of the
first product returned (+$22.35 refund), and a credit purchase of
3 x 10.1234 ($30.37) with a $10 payment.
"""
from decimal import Decimal

from django.test import TestCase
from django.utils import timezone

from expenses.models import ExpenseCategory
from returns.test_purchase_returns_decimal import PurchaseReturnTestMixin


class PurchaseReportsAndReceiptsTests(PurchaseReturnTestMixin, TestCase):
    def setUp(self):
        super().setUp()
        self.cash_invoice = self.create_pi_0057()
        first_line = self.lines(self.cash_invoice)[0]
        self.purchase_return = self.return_and_confirm(
            self.cash_invoice, [(first_line, 1)], cash_box=self.cash_box
        )
        self.credit_invoice = self.create_purchase(
            [(self.products[1], 3, "10.1234")], payment_type="credit"
        )
        payment = self.pay(self.credit_invoice, "10.00")
        self.assertEqual(payment.status_code, 201, payment.data)
        self.payment_id = payment.data["id"]

    def rows(self, response):
        data = response.data
        return data["results"] if isinstance(data, dict) and "results" in data else data

    def test_payables_use_net_remaining(self):
        response = self.client.get("/api/receivables-payables/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Decimal(str(response.data["payables"])), Decimal("20.37"))

    def test_last_purchase_price(self):
        product = self.products[1]
        response = self.client.get(f"/api/items/{product.id}/last-purchase-price/")
        self.assertEqual(response.status_code, 200, response.data)
        self.assertIn("10.1234", str(response.data))

    def test_average_purchase_price_report(self):
        first = self.products[0]
        response = self.client.get(
            "/api/reports/average-purchase-price/", {"item": first.id}
        )
        self.assertEqual(response.status_code, 200, response.data)
        row = self.rows(response)[0]
        self.assertEqual(Decimal(str(row["net_quantity"])), Decimal("29"))
        self.assertEqual(
            Decimal(str(row["average_price_usd"])).quantize(Decimal("0.0001")),
            Decimal("22.3470"),
        )

    def assert_html(self, url, *expected):
        for lang in ("ar", "en"):
            with self.subTest(url=url, lang=lang):
                response = self.client.get(url, {"lang": lang})
                self.assertEqual(response.status_code, 200, url)
                html = response.content.decode("utf-8")
                for text in expected:
                    self.assertIn(text, html)

    def test_cash_purchase_receipt(self):
        self.assert_html(
            f"/api/purchase-invoices/{self.cash_invoice.id}/cash-receipt/",
            "1050.31",
            "22.347",
        )

    def test_purchase_payment_receipt(self):
        self.assert_html(f"/api/purchase-payments/{self.payment_id}/receipt/", "10.00")

    def test_purchase_refund_receipt(self):
        self.assert_html(
            f"/api/purchase-returns/{self.purchase_return.id}/refund-receipt/", "22.35"
        )

    def test_expense_receipt(self):
        category = ExpenseCategory.objects.create(name="PR Category")
        response = self.client.post(
            "/api/expenses/",
            {
                "branch": self.branch.id,
                "cash_box": self.cash_box.id,
                "category": category.id,
                "amount": "12.50",
                "currency": "USD",
                "expense_date": timezone.now().isoformat(),
                "notes": "synthetic",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201, response.data)
        self.assert_html(f"/api/expenses/{response.data['id']}/receipt/", "12.50")

    def test_exchange_rate_crud_and_validation(self):
        created = self.client.post(
            "/api/exchange-rates/",
            {"rate_date": str(timezone.localdate()), "usd_to_syp": "160"},
            format="json",
        )
        self.assertEqual(created.status_code, 201, created.data)
        for bad in ("0", "-5", "abc"):
            with self.subTest(rate=bad):
                response = self.client.post(
                    "/api/exchange-rates/",
                    {"rate_date": str(timezone.localdate()), "usd_to_syp": bad},
                    format="json",
                )
                self.assertEqual(response.status_code, 400, response.data)
