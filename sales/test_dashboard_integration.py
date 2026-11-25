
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

from sales.models import SalesInvoice, SalesPayment
from purchases.models import PurchaseInvoice, PurchasePayment
from returns.models import SalesReturn, PurchaseReturn
from sales.views import receivables_payables

class DashboardIntegrationTests(TestCase):

    def setUp(self):
        self.organization = Organization.objects.create(
            name="Dashboard Integration Test Organization"
        )

        self.branch = Branch.objects.create(
            name="Dashboard Test Branch",
            organization=self.organization,
        )

        self.warehouse = Warehouse.objects.create(
            name="Dashboard Test Warehouse",
            organization=self.organization,
            type="branch",
            branch=self.branch,
        )

        self.customer = Customer.objects.create(
            name="Dashboard Test Customer"
        )

        self.supplier = Supplier.objects.create(
            name="Dashboard Test Supplier"
        )

        
        self.factory = APIRequestFactory()

        self.user = get_user_model().objects.create_user(
            username="dashboard_integration_test",
            password="test-password-only",
        )

        OrganizationMembership.objects.create(
            user=self.user,
            organization=self.organization,
            role="company_admin",
            is_active=True,
        )


    def create_sales_invoice(
        self, amount, status="unpaid", payment_type="credit"
    ):
        return SalesInvoice.objects.create(
            branch=self.branch,
            warehouse=self.warehouse,
            customer=self.customer,
            invoice_date=timezone.now(),
            payment_type=payment_type,
            status=status,
            total_amount_usd=Decimal(str(amount)),
            is_applied=True,
        )

    def create_purchase_invoice(
        self, amount, status="unpaid", payment_type="credit"
    ):
        return PurchaseInvoice.objects.create(
            branch=self.branch,
            warehouse=self.warehouse,
            supplier=self.supplier,
            invoice_date=timezone.now(),
            payment_type=payment_type,
            status=status,
            total_amount_usd=Decimal(str(amount)),
            is_applied=True,
        )

    def get_dashboard(self):
        request = self.factory.get(
            "/api/receivables-payables/"
        )
        force_authenticate(request, user=self.user)

        response = receivables_payables(request)
        self.assertEqual(response.status_code, 200)

        return response.data

    def test_unpaid_invoices(self):
        self.create_sales_invoice(40)
        self.create_purchase_invoice(60)

        result = self.get_dashboard()

        self.assertEqual(
            result["receivables"], Decimal("40.00")
        )
        self.assertEqual(
            result["payables"], Decimal("60.00")
        )

    def test_paid_cash_invoices_are_excluded(self):
        # Explicit status: this tests reporting, not invoice creation.
        self.create_sales_invoice(
            100, status="paid", payment_type="cash"
        )
        self.create_purchase_invoice(
            200, status="paid", payment_type="cash"
        )

        result = self.get_dashboard()

        self.assertEqual(result["receivables"], 0)
        self.assertEqual(result["payables"], 0)

    def test_partial_payments(self):
        sale = self.create_sales_invoice(
            100, status="partial"
        )
        purchase = self.create_purchase_invoice(
            100, status="partial"
        )

        SalesPayment.objects.create(
            invoice=sale,
            payment_date=timezone.now(),
            amount=Decimal("30.00"),
        )

        PurchasePayment.objects.create(
            invoice=purchase,
            payment_date=timezone.now(),
            amount=Decimal("40.00"),
        )

        result = self.get_dashboard()

        self.assertEqual(
            result["receivables"], Decimal("70.00")
        )
        self.assertEqual(
            result["payables"], Decimal("60.00")
        )

    def test_confirmed_returns_reduce_debt(self):
        sale = self.create_sales_invoice(30)
        purchase = self.create_purchase_invoice(30)

        SalesReturn.objects.create(
            invoice=sale,
            status="confirmed",
            total_amount_usd=Decimal("20.00"),
        )

        PurchaseReturn.objects.create(
            invoice=purchase,
            status="confirmed",
            total_amount_usd=Decimal("20.00"),
        )

        result = self.get_dashboard()

        self.assertEqual(
            result["receivables"], Decimal("10.00")
        )
        self.assertEqual(
            result["payables"], Decimal("10.00")
        )

    def test_draft_returns_do_not_reduce_debt(self):
        sale = self.create_sales_invoice(30)
        purchase = self.create_purchase_invoice(30)

        SalesReturn.objects.create(
            invoice=sale,
            status="draft",
            total_amount_usd=Decimal("20.00"),
        )

        PurchaseReturn.objects.create(
            invoice=purchase,
            status="draft",
            total_amount_usd=Decimal("20.00"),
        )

        result = self.get_dashboard()

        self.assertEqual(
            result["receivables"], Decimal("30.00")
        )
        self.assertEqual(
            result["payables"], Decimal("30.00")
        )

    def test_returns_cannot_make_debt_negative(self):
        sale = self.create_sales_invoice(
            50, status="partial"
        )
        purchase = self.create_purchase_invoice(
            1000, status="partial"
        )

        SalesPayment.objects.create(
            invoice=sale,
            payment_date=timezone.now(),
            amount=Decimal("35.00"),
        )

        PurchasePayment.objects.create(
            invoice=purchase,
            payment_date=timezone.now(),
            amount=Decimal("900.00"),
        )

        SalesReturn.objects.create(
            invoice=sale,
            status="confirmed",
            total_amount_usd=Decimal("30.00"),
        )

        PurchaseReturn.objects.create(
            invoice=purchase,
            status="confirmed",
            total_amount_usd=Decimal("200.00"),
        )

        result = self.get_dashboard()

        self.assertEqual(result["receivables"], 0)
        self.assertEqual(result["payables"], 0)
