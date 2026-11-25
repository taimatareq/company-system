
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIRequestFactory, force_authenticate

from organizations.models import Organization, OrganizationMembership
from branches.models import Branch
from warehouses.models import Warehouse
from customers.models import Customer
from suppliers.models import Supplier
from sales.models import SalesInvoice
from purchases.models import PurchaseInvoice
from sales.views import receivables_payables


class DashboardOrganizationIsolationTests(TestCase):

    def test_company_admin_sees_only_own_company_debts(self):
        org_a = Organization.objects.create(name="Company A")
        org_b = Organization.objects.create(name="Company B")

        user_a = get_user_model().objects.create_user(
            username="company_admin_a",
            password="test-password-only",
        )

        OrganizationMembership.objects.create(
            user=user_a,
            organization=org_a,
            role="company_admin",
            is_active=True,
        )

        customer = Customer.objects.create(
            name="Dashboard Isolation Customer"
        )
        supplier = Supplier.objects.create(
            name="Dashboard Isolation Supplier"
        )

        for organization, sales_amount, purchase_amount in [
            (org_a, "100.00", "50.00"),
            (org_b, "200.00", "80.00"),
        ]:
            branch = Branch.objects.create(
                name=f"Branch {organization.id}",
                organization=organization,
            )

            warehouse = Warehouse.objects.create(
                name=f"Warehouse {organization.id}",
                organization=organization,
                type="branch",
                branch=branch,
            )

            SalesInvoice.objects.create(
                branch=branch,
                warehouse=warehouse,
                customer=customer,
                invoice_date=timezone.now(),
                payment_type="credit",
                status="unpaid",
                total_amount_usd=Decimal(sales_amount),
                is_applied=True,
            )

            PurchaseInvoice.objects.create(
                branch=branch,
                warehouse=warehouse,
                supplier=supplier,
                invoice_date=timezone.now(),
                payment_type="credit",
                status="unpaid",
                total_amount_usd=Decimal(purchase_amount),
                is_applied=True,
            )

        request = APIRequestFactory().get(
            "/api/receivables-payables/"
        )
        force_authenticate(request, user=user_a)

        response = receivables_payables(request)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data["receivables"],
            Decimal("100.00"),
        )
        self.assertEqual(
            response.data["payables"],
            Decimal("50.00"),
        )
