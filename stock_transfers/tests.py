"""
Stock transfer tests (TEST_CASES TRF-01, TRF-02, TRF-03, TRF-05).

Synthetic data only; uses the shared sales fixture (warehouse with
P1=34, P2=25, P3=25 and a service item).
"""
from decimal import Decimal

from django.test import TestCase
from django.utils import timezone

from inventory.models import Inventory
from inventory.services import get_latest_quantity
from sales.tests import SalesTestDataMixin
from warehouses.models import Warehouse

from .models import StockTransfer


URL = "/api/stock-transfers/"


class StockTransferTests(SalesTestDataMixin, TestCase):
    def setUp(self):
        self.create_sales_fixture()
        self.destination = Warehouse.objects.create(
            name="ST Destination",
            organization=self.organization,
            type="branch",
            branch=self.branch,
        )

    # ---- helpers -------------------------------------------------------

    def payload(self, lines, execute=False, **overrides):
        data = {
            "from_warehouse": self.warehouse.id,
            "to_warehouse": self.destination.id,
            "transfer_date": timezone.now().isoformat(),
            "notes": "synthetic",
            "items": [
                {"item": item.id, "quantity": str(quantity)}
                for item, quantity in lines
            ],
            "execute": execute,
        }
        data.update(overrides)
        return data

    def create(self, lines, execute=False, **overrides):
        return self.client.post(
            URL, self.payload(lines, execute, **overrides), format="json"
        )

    def stock(self, warehouse, item):
        return get_latest_quantity(warehouse.id, item.id)

    def movement_count(self):
        return Inventory.objects.filter(
            operation_type__in=["transfer_in", "transfer_out"]
        ).count()

    # ---- TRF-01 --------------------------------------------------------

    def test_trf01_execute_moves_stock_once_and_conserves_total(self):
        response = self.create([(self.p1, 2)], execute=True)
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["status"], "completed")

        self.assertEqual(self.stock(self.warehouse, self.p1), Decimal("32"))
        self.assertEqual(self.stock(self.destination, self.p1), Decimal("2"))
        self.assertEqual(self.movement_count(), 2)

    def test_draft_changes_no_stock_until_executed(self):
        response = self.create([(self.p1, 3), (self.p2, 1)])
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["status"], "draft")
        self.assertEqual(self.movement_count(), 0)
        self.assertEqual(self.stock(self.warehouse, self.p1), Decimal("34"))

        transfer_id = response.data["id"]
        executed = self.client.post(f"{URL}{transfer_id}/execute/")
        self.assertEqual(executed.status_code, 200, executed.data)
        self.assertEqual(self.stock(self.warehouse, self.p1), Decimal("31"))
        self.assertEqual(self.stock(self.destination, self.p1), Decimal("3"))
        self.assertEqual(self.stock(self.warehouse, self.p2), Decimal("24"))
        self.assertEqual(self.stock(self.destination, self.p2), Decimal("1"))

    def test_completed_transfer_cannot_be_executed_edited_or_deleted(self):
        transfer_id = self.create([(self.p1, 1)], execute=True).data["id"]

        again = self.client.post(f"{URL}{transfer_id}/execute/")
        self.assertEqual(again.status_code, 400)
        edit = self.client.patch(
            f"{URL}{transfer_id}/", {"notes": "changed"}, format="json"
        )
        self.assertEqual(edit.status_code, 400)
        delete = self.client.delete(f"{URL}{transfer_id}/")
        self.assertEqual(delete.status_code, 400)

        self.assertEqual(self.stock(self.warehouse, self.p1), Decimal("33"))
        self.assertEqual(self.movement_count(), 2)

    def test_draft_can_be_edited_and_deleted(self):
        transfer_id = self.create([(self.p1, 1)]).data["id"]

        edit = self.client.patch(
            f"{URL}{transfer_id}/",
            {"items": [{"item": self.p2.id, "quantity": "4"}]},
            format="json",
        )
        self.assertEqual(edit.status_code, 200, edit.data)
        self.assertEqual(len(edit.data["items"]), 1)
        self.assertEqual(edit.data["items"][0]["item"], self.p2.id)

        delete = self.client.delete(f"{URL}{transfer_id}/")
        self.assertEqual(delete.status_code, 204)
        self.assertFalse(StockTransfer.objects.filter(id=transfer_id).exists())

    # ---- TRF-02 / TRF-03 -----------------------------------------------

    def test_trf02_invalid_requests_are_rejected_without_writes(self):
        cases = {
            "same warehouse": self.payload(
                [(self.p1, 1)], to_warehouse=self.warehouse.id
            ),
            "zero": self.payload([(self.p1, 0)]),
            "negative": self.payload([(self.p1, -1)]),
            "fractional": self.payload([(self.p1, "1.25")]),
            "service": self.payload([(self.service, 1)]),
            "duplicate": self.payload([(self.p1, 1), (self.p1, 2)]),
            "no items": self.payload([]),
        }
        for label, data in cases.items():
            with self.subTest(label):
                response = self.client.post(URL, data, format="json")
                self.assertEqual(response.status_code, 400, response.data)

        self.assertEqual(StockTransfer.objects.count(), 0)
        self.assertEqual(self.movement_count(), 0)

    def test_over_available_execute_immediately_is_rejected(self):
        response = self.create([(self.p1, 35)], execute=True)
        self.assertEqual(response.status_code, 400)
        self.assertEqual(StockTransfer.objects.count(), 0)
        self.assertEqual(self.stock(self.warehouse, self.p1), Decimal("34"))

    # ---- TRF-05 (owner decision KI-26) ---------------------------------

    def test_trf05_short_draft_saves_but_execute_moves_nothing(self):
        response = self.create([(self.p1, 4), (self.p2, 333)])
        self.assertEqual(response.status_code, 201, response.data)
        transfer_id = response.data["id"]

        executed = self.client.post(f"{URL}{transfer_id}/execute/")
        self.assertEqual(executed.status_code, 400)
        self.assertIn("Insufficient stock", str(executed.data))

        # Atomic: the available line did not move either.
        self.assertEqual(self.stock(self.warehouse, self.p1), Decimal("34"))
        self.assertEqual(self.stock(self.destination, self.p1), Decimal("0"))
        self.assertEqual(self.movement_count(), 0)
        self.assertEqual(
            StockTransfer.objects.get(id=transfer_id).status, "draft"
        )

    def test_requires_authentication(self):
        from rest_framework.test import APIClient

        response = APIClient().get(URL)
        self.assertEqual(response.status_code, 401)
