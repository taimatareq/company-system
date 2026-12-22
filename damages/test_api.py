"""
Damage API tests (TEST_CASES DMG-01, DMG-02) and POS station smoke test.

Synthetic data only; uses the shared sales fixture (P1=34, P2=25, P3=25).
"""
from decimal import Decimal

from django.test import TestCase
from django.utils import timezone

from inventory.models import Inventory
from inventory.services import get_latest_quantity
from sales.tests import SalesTestDataMixin

from .models import Damage

URL = "/api/damages/"


class DamageApiTests(SalesTestDataMixin, TestCase):
    def setUp(self):
        self.create_sales_fixture()

    def post(self, lines):
        return self.client.post(URL, {
            "warehouse": self.warehouse.id,
            "damage_date": timezone.now().isoformat(),
            "notes": "synthetic",
            "items": [{"item": i.id, "quantity": str(q)} for i, q in lines],
        }, format="json")

    def stock(self, item):
        return get_latest_quantity(self.warehouse.id, item.id)

    def test_dmg01_damage_reduces_stock_once(self):
        response = self.post([(self.p1, 4), (self.p2, 1)])
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(self.stock(self.p1), Decimal("30"))
        self.assertEqual(self.stock(self.p2), Decimal("24"))
        self.assertEqual(
            Inventory.objects.filter(operation_type="damage").count(), 2
        )
        listed = self.client.get(URL)
        self.assertEqual(listed.status_code, 200)
        self.assertEqual(len(listed.data), 1)

    def test_dmg02_over_damage_rejected_and_nothing_applied(self):
        # The first line is valid, the second exceeds stock: all or nothing.
        response = self.post([(self.p1, 2), (self.p2, 26)])
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.stock(self.p1), Decimal("34"))
        self.assertEqual(Damage.objects.count(), 0)
        self.assertFalse(
            Inventory.objects.filter(operation_type="damage").exists()
        )

    def test_invalid_damage_inputs_rejected(self):
        for lines in ([(self.service, 1)], [(self.p1, 0)], [(self.p1, -1)], []):
            response = self.post(lines)
            self.assertEqual(response.status_code, 400, lines)
        self.assertEqual(self.stock(self.p1), Decimal("34"))
        self.assertEqual(Damage.objects.count(), 0)

    def test_damage_requires_authentication(self):
        self.client.force_authenticate(user=None)
        self.assertEqual(self.post([(self.p1, 1)]).status_code, 401)


class POSStationTests(SalesTestDataMixin, TestCase):
    def setUp(self):
        self.create_sales_fixture()

    def test_pos_station_crud(self):
        created = self.client.post("/api/pos/", {
            "branch": self.branch.id, "warehouse": self.warehouse.id,
            "name": "POS 1", "code": "P1",
        }, format="json")
        self.assertEqual(created.status_code, 201, created.data)
        self.assertEqual(created.data["warehouse_name"], self.warehouse.name)
        pk = created.data["id"]
        updated = self.client.patch(f"/api/pos/{pk}/", {"name": "POS 2"},
                                    format="json")
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(self.client.get("/api/pos/").status_code, 200)
        self.assertEqual(self.client.delete(f"/api/pos/{pk}/").status_code, 204)
