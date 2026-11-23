
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIRequestFactory, force_authenticate

from organizations.models import Organization
from branches.models import Branch
from cashboxes.models import CashBox, CashBoxTransaction

from .models import Expense, ExpenseCategory
from .views import ExpenseViewSet


class ExpenseDataEntryTests(TestCase):

    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="expense_test_user",
            password="test-password"
        )

        self.organization = Organization.objects.create(
            name="Expense Test Organization"
        )

        self.branch = Branch.objects.create(
            name="Test Branch",
            organization=self.organization
        )

        self.cash_box = CashBox.objects.create(
            name="Test Cash Box",
            branch=self.branch,
            box_type="cash"
        )

        self.category = ExpenseCategory.objects.create(
            name="Test Category"
        )

        self.factory = APIRequestFactory()

    def create_expense(self, **changes):
        data = {
            "category": self.category.id,
            "branch": self.branch.id,
            "cash_box": self.cash_box.id,
            "amount": "25.50",
            "currency": "USD",
            "expense_date": timezone.now().isoformat(),
            "notes": "Test expense"
        }

        data.update(changes)

        request = self.factory.post(
            "/api/expenses/",
            data,
            format="json"
        )
        force_authenticate(request, user=self.user)

        view = ExpenseViewSet.as_view({
            "post": "create"
        })

        return view(request)

    def test_usd_expense_creates_one_cash_transaction(self):
        response = self.create_expense()

        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(Expense.objects.count(), 1)
        self.assertEqual(CashBoxTransaction.objects.count(), 1)

        expense = Expense.objects.get()
        transaction = CashBoxTransaction.objects.get()

        self.assertEqual(expense.currency, "USD")
        self.assertEqual(expense.amount, Decimal("25.50"))

        self.assertEqual(transaction.cash_box_id, self.cash_box.id)
        self.assertEqual(transaction.transaction_type, "out")
        self.assertEqual(transaction.amount, Decimal("25.50"))
        self.assertEqual(
            transaction.description,
            f"expense:{expense.id}"
        )

    def test_syp_expense_is_rejected(self):
        response = self.create_expense(currency="SYP")

        self.assertEqual(response.status_code, 400)
        self.assertIn("currency", response.data)

        self.assertEqual(Expense.objects.count(), 0)
        self.assertEqual(CashBoxTransaction.objects.count(), 0)

    def test_zero_amount_is_rejected(self):
        response = self.create_expense(amount="0.00")

        self.assertEqual(response.status_code, 400)
        self.assertIn("amount", response.data)

        self.assertEqual(Expense.objects.count(), 0)
        self.assertEqual(CashBoxTransaction.objects.count(), 0)

    def test_negative_amount_is_rejected(self):
        response = self.create_expense(amount="-10.00")

        self.assertEqual(response.status_code, 400)
        self.assertIn("amount", response.data)

        self.assertEqual(Expense.objects.count(), 0)
        self.assertEqual(CashBoxTransaction.objects.count(), 0)

    def test_editing_notes_does_not_duplicate_cash_transaction(self):
        response = self.create_expense()
        self.assertEqual(response.status_code, 201, response.data)

        expense = Expense.objects.get()

        request = self.factory.patch(
            f"/api/expenses/{expense.id}/",
            {"notes": "Updated expense notes"},
            format="json"
        )
        force_authenticate(request, user=self.user)

        view = ExpenseViewSet.as_view({
            "patch": "partial_update"
        })

        update_response = view(request, pk=expense.id)

        self.assertEqual(
            update_response.status_code,
            200,
            update_response.data
        )

        expense.refresh_from_db()

        self.assertEqual(expense.notes, "Updated expense notes")
        self.assertEqual(expense.amount, Decimal("25.50"))
        self.assertEqual(expense.currency, "USD")

        self.assertEqual(Expense.objects.count(), 1)
        self.assertEqual(CashBoxTransaction.objects.count(), 1)

        transaction = CashBoxTransaction.objects.get()
        self.assertEqual(transaction.amount, Decimal("25.50"))
        self.assertEqual(transaction.transaction_type, "out")

    def test_deleting_expense_is_not_allowed(self):
        response = self.create_expense()
        self.assertEqual(response.status_code, 201, response.data)

        expense = Expense.objects.get()

        request = self.factory.delete(
            f"/api/expenses/{expense.id}/"
        )
        force_authenticate(request, user=self.user)

        view = ExpenseViewSet.as_view({
            "delete": "destroy"
        })

        delete_response = view(request, pk=expense.id)

        self.assertEqual(delete_response.status_code, 405)

        self.assertEqual(Expense.objects.count(), 1)
        self.assertEqual(CashBoxTransaction.objects.count(), 1)

        expense.refresh_from_db()
        transaction = CashBoxTransaction.objects.get()

        self.assertEqual(expense.amount, Decimal("25.50"))
        self.assertEqual(transaction.amount, Decimal("25.50"))
        self.assertEqual(transaction.transaction_type, "out")
