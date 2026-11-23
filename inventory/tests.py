
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIRequestFactory, force_authenticate

from organizations.models import Organization, OrganizationMembership
from warehouses.models import Warehouse
from items.models import Item

from .models import Inventory
from .views import InventoryViewSet, item_stock


class InventoryServiceTests(TestCase):

    def setUp(self):
        self.organization = Organization.objects.create(
            name="Inventory Test Organization"
        )

        self.user = get_user_model().objects.create_user(
            username="inventory_test_user"
        )

        OrganizationMembership.objects.create(
            user=self.user,
            organization=self.organization,
            role="company_admin"
        )

        self.warehouse = Warehouse.objects.create(
            name="Inventory Test Warehouse",
            organization=self.organization,
            type="main"
        )

        self.product = Item.objects.create(
            organization=self.organization,
            name="Test Product",
            code="INV-PRODUCT",
            item_type="product",
            retail_price=Decimal("10.00"),
            wholesale_price=Decimal("8.00")
        )

        self.service = Item.objects.create(
            organization=self.organization,
            name="Test Service",
            code="INV-SERVICE",
            item_type="service",
            retail_price=Decimal("20.00"),
            wholesale_price=Decimal("15.00")
        )

        for item in (self.product, self.service):
            Inventory.objects.create(
                warehouse=self.warehouse,
                item=item,
                quantity=Decimal("10.00"),
                operation_type="purchase"
            )

        self.factory = APIRequestFactory()

    def test_inventory_list_excludes_services(self):
        request = self.factory.get("/api/inventory/")
        force_authenticate(request, user=self.user)

        view = InventoryViewSet.as_view({"get": "list"})
        response = view(request)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(
            response.data[0]["item"],
            self.product.id
        )

    def test_stock_report_excludes_services(self):
        request = self.factory.get(
            "/api/inventory/item-stock/",
            {"warehouse": "all", "item": "all"}
        )
        force_authenticate(request, user=self.user)

        response = item_stock(request)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(
            response.data[0]["item_name"],
            "Test Product"
        )
        self.assertEqual(
            Decimal(str(response.data[0]["quantity"])),
            Decimal("10.00")
        )
