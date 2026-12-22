"""
Reports, dashboard, lookups and printable receipts (TEST_CASES RPT-*, PRN-*).

Scenario: SI-0081 equivalent cash sale ($92.41), one unit of P1 returned
($22.35 refund), and a credit sale of 3 x 10.00 with a $10 payment.
"""
from decimal import Decimal

from django.test import TestCase
from django.utils import timezone

from returns.test_sales_returns_decimal import SalesReturnTestMixin


class ReportsAndReceiptsTests(SalesReturnTestMixin, TestCase):
    def setUp(self):
        super().setUp()
        self.cash_invoice = self.create_si_0081()
        p1_line = self.lines(self.cash_invoice)[0]
        self.sales_return = self.return_and_confirm(
            self.cash_invoice, [(p1_line, 1)], cash_box=self.cash_box
        )
        self.credit_invoice = self.create_invoice(
            [(self.p3, 3, "10.00")], payment_type="credit"
        )
        payment = self.pay(self.credit_invoice, "10.00")
        self.assertEqual(payment.status_code, 201, payment.data)
        self.payment_id = payment.data["id"]

    def rows(self, response):
        data = response.data
        return data["results"] if isinstance(data, dict) and "results" in data else data

    # ---- dashboard / reports -------------------------------------------

    def test_receivables_use_net_remaining(self):
        response = self.client.get("/api/receivables-payables/")
        self.assertEqual(response.status_code, 200)
        # Cash invoice settled; credit 30.00 - 10.00 paid.
        self.assertEqual(Decimal(str(response.data["receivables"])), Decimal("20.00"))
        self.assertEqual(Decimal(str(response.data["payables"])), Decimal("0.00"))

    def test_top_selling_uses_net_quantities(self):
        response = self.client.get("/api/top-selling-items/")
        self.assertEqual(response.status_code, 200)
        quantities = {row["name"]: Decimal(str(row["quantity"])) for row in response.data}
        self.assertEqual(quantities[self.p1.name], Decimal("2"))   # 3 sold - 1 returned
        self.assertEqual(quantities[self.p2.name], Decimal("2"))
        self.assertEqual(quantities[self.p3.name], Decimal("4"))   # 1 cash + 3 credit

    def test_monthly_trend_matches_net_sales(self):
        response = self.client.get("/api/monthly-sales-trend/")
        self.assertEqual(response.status_code, 200)
        total = sum(Decimal(str(row["total"])) for row in response.data)
        # 92.41 - 22.35 returned + 30.00 credit
        self.assertEqual(total, Decimal("100.06"))

    def test_average_sale_price_report(self):
        response = self.client.get(
            "/api/reports/average-sale-price/", {"item": self.p1.id}
        )
        self.assertEqual(response.status_code, 200, response.data)
        row = self.rows(response)[0]
        self.assertEqual(Decimal(str(row["net_quantity"])), Decimal("2"))
        self.assertEqual(
            Decimal(str(row["average_price_usd"])).quantize(Decimal("0.0001")),
            Decimal("22.3470"),
        )

    def test_average_sale_price_rejects_bad_dates(self):
        response = self.client.get(
            "/api/reports/average-sale-price/",
            {"date_from": "2026-12-31", "date_to": "2026-01-01"},
        )
        self.assertEqual(response.status_code, 400)

    def test_inventory_and_stock_lookups(self):
        self.assertEqual(self.client.get("/api/inventory/").status_code, 200)
        stock = self.client.get(
            "/api/inventory/item-stock/",
            {"warehouse": self.warehouse.id, "item": self.p1.id},
        )
        self.assertEqual(stock.status_code, 200, stock.data)
        items = self.client.get("/api/warehouse-items/", {"warehouse": self.warehouse.id})
        self.assertEqual(items.status_code, 200)
        self.assertTrue(any(row.get("id") == self.p1.id or row.get("item_id") == self.p1.id
                            for row in self.rows(items)))

    def test_item_price_lookups(self):
        price = self.client.get("/api/items/price/", {"item": self.p1.id})
        self.assertEqual(price.status_code, 200)
        self.assertEqual(Decimal(str(price.data["retail_price"])), Decimal("25.00"))
        self.p1.barcode = "RPT-BARCODE"
        self.p1.save()
        found = self.client.get("/api/items/by-barcode/", {"barcode": "RPT-BARCODE"})
        self.assertEqual(found.status_code, 200)

    # ---- printable documents (both languages) ---------------------------

    def assert_html(self, url, *expected):
        for lang in ("ar", "en"):
            with self.subTest(url=url, lang=lang):
                response = self.client.get(url, {"lang": lang})
                self.assertEqual(response.status_code, 200, url)
                html = response.content.decode("utf-8")
                for text in expected:
                    self.assertIn(text, html)

    def test_cash_sale_receipt(self):
        self.assert_html(
            f"/api/sales-invoices/{self.cash_invoice.id}/cash-receipt/", "92.41", "22.347"
        )

    def test_sales_invoice_print(self):
        self.assert_html(f"/api/sales-invoices/{self.cash_invoice.id}/print/", "92.41")

    def test_sales_payment_receipt(self):
        self.assert_html(f"/api/sales-payments/{self.payment_id}/receipt/", "10.00")

    def test_sales_refund_receipt(self):
        self.assert_html(
            f"/api/sales-returns/{self.sales_return.id}/refund-receipt/", "22.35"
        )

    def test_receipts_require_authentication(self):
        from rest_framework.test import APIClient

        response = APIClient().get(
            f"/api/sales-invoices/{self.cash_invoice.id}/cash-receipt/"
        )
        self.assertIn(response.status_code, (401, 403))
