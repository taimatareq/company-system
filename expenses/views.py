from core.deletion import ProtectedDeleteMixin
from django.db import transaction
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from cashboxes.models import CashBoxTransaction
from .models import Expense, ExpenseCategory
from .serializers import ExpenseSerializer, ExpenseCategorySerializer
from rest_framework.decorators import action
from django.http import HttpResponse
from django.utils.html import escape
from django.utils import timezone
from django.shortcuts import render

from rest_framework.exceptions import PermissionDenied
class ExpenseViewSet(viewsets.ModelViewSet):
    http_method_names = ["get", "post", "put", "patch", "head", "options", "trace"]
    queryset = Expense.objects.all().order_by("-expense_date", "-id")
    serializer_class = ExpenseSerializer
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def perform_create(self, serializer):
        expense = serializer.save(
            created_by=self.request.user
        )

        CashBoxTransaction.objects.create(
            cash_box=expense.cash_box,
            transaction_type="out",
            amount=expense.amount,
           description=f"expense:{expense.id}"
           )
    @action(detail=True, methods=["get"], url_path="receipt")
    def receipt(self, request, pk=None):
        membership = getattr(
            request.user,
            "organization_membership",
            None
        )

        if (
            request.user.is_superuser
            or not membership
            or not membership.is_active
            or not membership.organization.is_active
        ):
            raise PermissionDenied(
                "You cannot access this receipt."
            )

        expense = self.get_object()

        if (
            expense.branch.organization_id
            != membership.organization_id
        ):
            raise PermissionDenied(
                "You cannot access this receipt."
            )

        language = request.query_params.get("lang", "ar")

        if language not in ("ar", "en"):
            language = "ar"

        created_by_name = (
            expense.created_by.get_full_name()
            or expense.created_by.get_username()
        ) if expense.created_by else "-"

        return render(
            request,
            "receipts/expense_receipt.html",
            {
                "expense": expense,
                "language": language,
                "created_by_name": created_by_name,
            }
        )

class ExpenseCategoryViewSet(ProtectedDeleteMixin, viewsets.ModelViewSet):
    protected_delete_message = "Expense category has related records and cannot be deleted."
    queryset = ExpenseCategory.objects.all().order_by("-id")
    serializer_class = ExpenseCategorySerializer
    permission_classes = [IsAuthenticated]