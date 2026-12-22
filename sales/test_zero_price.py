"""Owner decision 2026-12-21: zero prices/costs and fractional damage
quantities are rejected. Synthetic data only."""
from decimal import Decimal

from django.test import TestCase
from django.utils import timezone

from damages.models import Damage
from inventory.services import get_latest_quantity
from purchases.models import PurchaseInvoice

from .models import SalesInvoice
from .tests import SalesTestDataMixin


class ZeroPriceAndWholeDamageTests(SalesTestDataMixin, TestCase):
    def setUp(self):
        self.create_sales_fixture()

    def test_zero_or_rounded_to_zero_sale_price_rejected(self):
        for price in ["0", "0.00", "0.00004"]:
            with self.subTest(price=price):
                response = self.post_invoice([(self.p1, 1, price)])
                self.assertEqual(response.status_code, 400, response.data)
        self.assertEqual(SalesInvoice.objects.count(), 0)
        self.assertEqual(get_latest_quantity(self.warehouse.id, self.p1.id),
                         Decimal("34"))

    def test_zero_retail_price_rejected_when_price_comes_from_item(self):
        self.p1.retail_price = Decimal("0")
        self.p1.save()
        payload = self.invoice_payload([(self.p1, 1, "1")])
        del payload["items"][0]["unit_price_usd"]
        response = self.client.post("/api/sales-invoices/", payload, format="json")
        self.assertEqual(response.status_code, 400, response.data)
        self.assertEqual(SalesInvoice.objects.count(), 0)

    def test_smallest_positive_price_still_accepted(self):
        self.create_invoice([(self.p1, 1, "0.0001")])

    def test_zero_purchase_cost_rejected(self):
        for cost in ["0", "0.00004"]:
            with self.subTest(cost=cost):
                response = self.client.post("/api/purchase-invoices/", {
                    "branch": self.branch.id,
                    "warehouse": self.warehouse.id,
                    "supplier": self.make_supplier().id,
                    "exchange_rate": self.rate.id,
                    "invoice_date": timezone.now().isoformat(),
                    "payment_type": "cash",
                    "cash_box": self.cash_box.id,
                    "items": [{"item": self.p1.id, "quantity": "1",
                               "unit_cost_usd": cost}],
                }, format="json")
                self.assertEqual(response.status_code, 400, response.data)
        self.assertEqual(PurchaseInvoice.objects.count(), 0)

    def test_fractional_damage_quantity_rejected(self):
        response = self.client.post("/api/damages/", {
            "warehouse": self.warehouse.id,
            "damage_date": timezone.now().isoformat(),
            "items": [{"item": self.p1.id, "quantity": "1.5"}],
        }, format="json")
        self.assertEqual(response.status_code, 400, response.data)
        self.assertEqual(Damage.objects.count(), 0)
        self.assertEqual(get_latest_quantity(self.warehouse.id, self.p1.id),
                         Decimal("34"))

    def make_supplier(self):
        from suppliers.models import Supplier
        return Supplier.objects.get_or_create(
            name="ZP Supplier", organization=self.organization
        )[0]
