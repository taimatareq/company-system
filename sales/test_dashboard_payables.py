
from decimal import Decimal
from unittest.mock import Mock, patch

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase
from rest_framework.test import APIRequestFactory, force_authenticate

from sales.views import receivables_payables


class DashboardPayablesTests(SimpleTestCase):

    def make_invoice(self, total, paid=0, returned=0):
        invoice = Mock()
        invoice.total_amount_usd = Decimal(str(total))

        invoice.payments.aggregate.return_value = {
            "total": Decimal(str(paid))
        }

        invoice.returns.filter.return_value.aggregate.return_value = {
            "total": Decimal(str(returned))
        }

        return invoice

    def calculate(self, sales=None, purchases=None):
        request = APIRequestFactory().get(
            "/api/receivables-payables/"
        )

        user = get_user_model()(username="dashboard_test")
        force_authenticate(request, user=user)

        organization = Mock()
        organization.id = 1

        membership = Mock()
        membership.organization = organization

        with (
            patch(
                "organizations.models.OrganizationMembership.objects.filter"
            ) as membership_filter,
            patch(
                "sales.views.SalesInvoice.objects.filter"
            ) as sales_query,
            patch(
                "sales.views.PurchaseInvoice.objects.filter"
            ) as purchase_query,
        ):
            membership_filter.return_value.select_related.return_value.first.return_value = membership

            sales_query.return_value.exclude.return_value = (
                sales if sales is not None else []
            )

            purchase_query.return_value.exclude.return_value = (
                purchases if purchases is not None else []
            )

            response = receivables_payables(request)

        self.assertEqual(response.status_code, 200)

        membership_filter.assert_called_once_with(
            user=user,
            is_active=True,
            organization__is_active=True,
        )

        sales_query.assert_called_once_with(
            branch__organization=organization
        )

        purchase_query.assert_called_once_with(
            branch__organization=organization
        )

        sales_query.return_value.exclude.assert_called_once_with(
            status="paid"
        )

        purchase_query.return_value.exclude.assert_called_once_with(
            status="paid"
        )

        return response.data

    def test_cash_paid_purchase_is_excluded(self):
        result = self.calculate()
        self.assertEqual(result["payables"], 0)

    def test_unpaid_purchase(self):
        invoice = self.make_invoice(100)
        result = self.calculate(purchases=[invoice])
        self.assertEqual(result["payables"], Decimal("100"))

    def test_partial_purchase_payment(self):
        invoice = self.make_invoice(100, paid=30)
        result = self.calculate(purchases=[invoice])
        self.assertEqual(result["payables"], Decimal("70"))

    def test_confirmed_purchase_return(self):
        invoice = self.make_invoice(30, returned=20)
        result = self.calculate(purchases=[invoice])

        self.assertEqual(result["payables"], Decimal("10"))
        invoice.returns.filter.assert_called_once_with(
            status="confirmed"
        )

    def test_purchase_return_exceeds_debt(self):
        invoice = self.make_invoice(
            1000, paid=900, returned=200
        )
        result = self.calculate(purchases=[invoice])
        self.assertEqual(result["payables"], 0)

    def test_draft_purchase_return_not_counted(self):
        invoice = self.make_invoice(30, returned=0)
        result = self.calculate(purchases=[invoice])

        self.assertEqual(result["payables"], Decimal("30"))
        invoice.returns.filter.assert_called_once_with(
            status="confirmed"
        )

    def test_partial_sales_payment(self):
        invoice = self.make_invoice(100, paid=30)
        result = self.calculate(sales=[invoice])
        self.assertEqual(result["receivables"], Decimal("70"))

    def test_confirmed_sales_return(self):
        invoice = self.make_invoice(30, returned=20)
        result = self.calculate(sales=[invoice])
        self.assertEqual(result["receivables"], Decimal("10"))

    def test_sales_return_exceeds_debt(self):
        invoice = self.make_invoice(
            50, paid=35, returned=30
        )
        result = self.calculate(sales=[invoice])
        self.assertEqual(result["receivables"], 0)
