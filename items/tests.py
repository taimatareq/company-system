"""
Item names in Arabic and English (owner decision 2026-12-29).

- `name` is the Arabic name (required); existing names are Arabic.
- `name_en` is optional.
- Everywhere an item is shown: "Arabic - English", or the Arabic name alone.

Synthetic data only (shared sales fixture).
"""
from decimal import Decimal

from django.test import TestCase

from sales.tests import SalesTestDataMixin

from .models import Item, item_display_name


class DisplayNameTests(TestCase):
    def test_display_name_rules(self):
        self.assertEqual(item_display_name("زيت محرك", "Engine Oil"),
                         "زيت محرك - Engine Oil")
        self.assertEqual(item_display_name("زيت محرك", ""), "زيت محرك")
        self.assertEqual(item_display_name("زيت محرك", None), "زيت محرك")
        self.assertEqual(item_display_name("زيت محرك", "   "), "زيت محرك")
        # Same text twice is shown once.
        self.assertEqual(item_display_name("AD BLUE", "AD BLUE"), "AD BLUE")


class ItemNamesApiTests(SalesTestDataMixin, TestCase):
    def setUp(self):
        self.create_sales_fixture()
        self.p1.name = "زيت محرك"
        self.p1.name_en = "Engine Oil"
        self.p1.save()
        self.both = "زيت محرك - Engine Oil"

    def rows(self, response):
        data = response.data
        return data["results"] if isinstance(data, dict) and "results" in data else data

    def item_payload(self, **overrides):
        payload = {
            "name": "فلتر هواء",
            "item_type": "product",
            "retail_price": "5.00",
            "wholesale_price": "4.00",
        }
        payload.update(overrides)
        return payload

    # ---- create / edit -----------------------------------------------------

    def test_create_with_both_names(self):
        response = self.client.post(
            "/api/items/",
            self.item_payload(name="  فلتر هواء ", name_en=" Air Filter "),
            format="json",
        )
        self.assertEqual(response.status_code, 201, response.data)
        item = Item.objects.get(pk=response.data["id"])
        self.assertEqual(item.name, "فلتر هواء")
        self.assertEqual(item.name_en, "Air Filter")
        self.assertEqual(response.data["display_name"], "فلتر هواء - Air Filter")

    def test_english_name_is_optional(self):
        response = self.client.post("/api/items/", self.item_payload(), format="json")
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["name_en"], "")
        self.assertEqual(response.data["display_name"], "فلتر هواء")

    def test_arabic_name_is_required(self):
        for name in ("", "   "):
            with self.subTest(name=name):
                response = self.client.post(
                    "/api/items/",
                    self.item_payload(name=name, name_en="Air Filter"),
                    format="json",
                )
                self.assertEqual(response.status_code, 400)
        self.assertFalse(Item.objects.filter(name_en="Air Filter").exists())

    def test_edit_adds_and_removes_english_name(self):
        url = f"/api/items/{self.p2.id}/"
        response = self.client.patch(url, {"name_en": "Brake Pads"}, format="json")
        self.assertEqual(response.status_code, 200, response.data)
        self.p2.refresh_from_db()
        self.assertEqual(self.p2.display_name, f"{self.p2.name} - Brake Pads")

        response = self.client.patch(url, {"name_en": ""}, format="json")
        self.assertEqual(response.status_code, 200, response.data)
        self.p2.refresh_from_db()
        self.assertEqual(self.p2.display_name, self.p2.name)

    def test_items_list_has_both_names(self):
        rows = self.rows(self.client.get("/api/items/"))
        row = next(r for r in rows if r["id"] == self.p1.id)
        self.assertEqual(row["name"], "زيت محرك")
        self.assertEqual(row["name_en"], "Engine Oil")
        self.assertEqual(row["display_name"], self.both)

    # ---- where items are shown -------------------------------------------

    def test_sale_screen_lists_and_invoice_lines_show_both(self):
        rows = self.rows(self.client.get(
            "/api/warehouse-items/", {"warehouse": self.warehouse.id}
        ))
        row = next(r for r in rows if r["id"] == self.p1.id)
        self.assertEqual(row["name"], self.both)

        invoice = self.create_invoice([(self.p1, 1, "10")])
        detail = self.client.get(f"/api/sales-invoices/{invoice.id}/").data
        self.assertEqual(detail["items"][0]["item_name"], self.both)

        for url in (
            f"/api/sales-invoices/{invoice.id}/print/",
            f"/api/sales-invoices/{invoice.id}/cash-receipt/",
        ):
            with self.subTest(url=url):
                html = self.client.get(url, {"lang": "en"}).content.decode("utf-8")
                self.assertIn(self.both, html)

    def test_reports_show_both(self):
        self.create_invoice([(self.p1, 2, "10")])

        top = self.rows(self.client.get("/api/top-selling-items/"))
        self.assertIn(self.both, [row["name"] for row in top])

        prices = self.rows(self.client.get(
            "/api/reports/average-sale-price/", {"item": self.p1.id}
        ))
        self.assertEqual(prices[0]["item_name"], self.both)

        stock = self.rows(self.client.get(
            "/api/inventory/item-stock/",
            {"warehouse": self.warehouse.id, "item": "all"},
        ))
        self.assertIn(self.both, [row["item_name"] for row in stock])

    def test_stock_error_names_the_item_with_both(self):
        response = self.post_invoice([(self.p1, 1000, "10")])
        self.assertEqual(response.status_code, 400)
        self.assertIn(self.both, str(response.data))

    def test_items_without_english_name_unchanged(self):
        invoice = self.create_invoice([(self.p2, 1, "10")])
        detail = self.client.get(f"/api/sales-invoices/{invoice.id}/").data
        self.assertEqual(detail["items"][0]["item_name"], self.p2.name)
        self.assertEqual(Decimal(detail["total_amount_usd"]), Decimal("10.00"))
