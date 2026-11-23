from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.utils import timezone

from rest_framework.exceptions import ValidationError

from organizations.models import Organization, OrganizationMembership
from warehouses.models import Warehouse
from items.models import Item
from inventory.models import Inventory

from .models import Damage, DamageItem
from .services import DamageService


class DamageServiceTests(TestCase):

    def setUp(self):
        self.organization = Organization.objects.create(
            name="Damage Test Organization"
        )

        self.user = User.objects.create_user(
            username="damage_test_user",
            password="test-password"
        )

        OrganizationMembership.objects.create(
            user=self.user,
            organization=self.organization,
            role="company_admin",
            is_active=True
        )

        self.warehouse = Warehouse.objects.create(
            name="Main Test Warehouse",
            organization=self.organization,
            type="main"
        )

        self.product = Item.objects.create(
            organization=self.organization,
            item_type="product",
            name="Test Product",
            code="TEST-PRODUCT",
            barcode="TEST-PRODUCT-BARCODE",
            retail_price=Decimal("10.00"),
            wholesale_price=Decimal("8.00")
        )

        self.service = Item.objects.create(
            organization=self.organization,
            item_type="service",
            name="Test Service",
            code="TEST-SERVICE",
            barcode="TEST-SERVICE-BARCODE",
            retail_price=Decimal("20.00"),
            wholesale_price=Decimal("15.00")
        )

        Inventory.objects.create(
            warehouse=self.warehouse,
            item=self.product,
            quantity=Decimal("10.00"),
            operation_type="purchase"
        )

    def test_service_in_damage_rolls_back_entire_operation(self):
        validated_data = {
            "warehouse": self.warehouse.id,
            "damage_date": timezone.now(),
            "notes": "Testing service rejection",
            "items": [
                {
                    "item": self.product.id,
                    "quantity": Decimal("2.00")
                },
                {
                    "item": self.service.id,
                    "quantity": Decimal("1.00")
                }
            ]
        }

        with self.assertRaises(ValidationError) as context:
            DamageService.create_damage(
                validated_data=validated_data,
                user=self.user
            )

        self.assertEqual(
            str(context.exception.detail["item"]),
            "Services cannot be damaged."
        )

        self.assertEqual(Damage.objects.count(), 0)
        self.assertEqual(DamageItem.objects.count(), 0)

        self.assertEqual(
            Inventory.objects.filter(
                warehouse=self.warehouse,
                item=self.product
            ).count(),
            1
        )

        latest_record = Inventory.objects.filter(
            warehouse=self.warehouse,
            item=self.product
        ).order_by("-operation_date", "-id").first()

        self.assertIsNotNone(latest_record)
        self.assertEqual(
            latest_record.quantity,
            Decimal("10.00")
        )

        self.assertEqual(
            Inventory.objects.filter(operation_type="damage").count(),
            0
        )