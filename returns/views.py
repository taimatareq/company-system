
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from rest_framework.exceptions import PermissionDenied
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.shortcuts import render
from rest_framework.exceptions import NotFound
from .models import SalesReturnRefund, PurchaseReturnRefund
from .models import SalesReturn, PurchaseReturn
from decimal import Decimal, ROUND_HALF_UP
from .serializers import (
    SalesReturnSerializer,
    PurchaseReturnSerializer,
)
from .services import (
    confirm_sales_return,
    confirm_purchase_return,
    calculate_purchase_return_totals,
    calculate_sales_return_totals,
)

class BaseReturnViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    def perform_destroy(self, instance):
        with transaction.atomic():
            locked_instance = (
                self.get_queryset()
                .select_for_update(of=("self",))
                .get(pk=instance.pk)
            )

            if locked_instance.status != "draft":
                raise ValidationError(
                    "Only draft returns can be deleted."
                )

            locked_instance.delete()

    def perform_update(self, serializer):
        with transaction.atomic():
            instance = (
                self.get_queryset()
                .select_for_update(of=("self",))
                .get(pk=serializer.instance.pk)
            )

            if instance.status != "draft":
                raise ValidationError(
                    "Only draft returns can be modified."
                )

            serializer.instance = instance
            serializer.save()


class SalesReturnViewSet(BaseReturnViewSet):
    queryset = (
        SalesReturn.objects
        .select_related("invoice", "created_by")
        .prefetch_related("items")
        .all()
    )
    serializer_class = SalesReturnSerializer
    def get_queryset(self):
        membership = getattr(
            self.request.user,
            "organization_membership",
            None
        )

        if (
            membership is None
            or not membership.is_active
            or not membership.organization.is_active
        ):
            raise PermissionDenied("No active organization.")

        return (
            SalesReturn.objects
            .filter(
                invoice__branch__organization=membership.organization
            )
            .select_related("invoice", "created_by")
            .prefetch_related("items")
        )
    def retrieve(self, request, *args, **kwargs):
        sales_return = self.get_object()

        if sales_return.status == "draft":
            try:
                total_usd, total_syp = (
                    calculate_sales_return_totals(
                        sales_return.invoice,
                        sales_return.items.all()
                    )
                )
            except DjangoValidationError as exc:
                raise ValidationError(exc.messages)

            sales_return.total_amount_usd = total_usd
            sales_return.total_amount_syp = total_syp

        serializer = self.get_serializer(sales_return)

        return Response(serializer.data)
    @action(detail=True, methods=["post"])
    def confirm(self, request, pk=None):
        try:
            sales_return = self.get_object()

            cash_box_id = request.data.get("cash_box_id")

            if cash_box_id is not None:
                try:
                    cash_box_id = int(cash_box_id)
                    if cash_box_id <= 0:
                        raise ValueError()
                except (TypeError, ValueError):
                    raise ValidationError({
                        "cash_box_id": "Invalid cash box ID."
                    })

            sales_return = confirm_sales_return(
                sales_return.pk,
                cash_box_id=cash_box_id
            )

        except DjangoValidationError as exc:
            raise ValidationError(exc.messages)

        serializer = self.get_serializer(sales_return)

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )
    @action(
        detail=True,
        methods=["get"],
        url_path="refund-receipt"
    )
    def refund_receipt(self, request, pk=None):
        sales_return = self.get_object()

        if sales_return.status != "confirmed":
            raise NotFound("Confirmed sales return not found.")

        refunds = (
            SalesReturnRefund.objects
            .filter(sales_return=sales_return)
            .select_related("cash_box", "cash_transaction")
            .order_by("id")
        )

        if not refunds.exists():
            raise NotFound(
                "No cash refund exists for this sales return."
            )

        language = request.query_params.get("lang", "ar")

        if language not in ("ar", "en"):
            language = "ar"

        returned_items = []

        for return_item in sales_return.items.select_related(
            "invoice_item__item"
        ).all():
            returned_items.append({
                "name": return_item.invoice_item.item.display_name,
                "quantity": return_item.quantity,
                "unit_price_usd": return_item.unit_price_usd,
                "line_total_usd": (
                    return_item.quantity * return_item.unit_price_usd
                ).quantize(
                    Decimal("0.01"),
                    rounding=ROUND_HALF_UP
                ),
            })
        # Invoice discount: the return is worth less than its lines.
        discount_share_usd = None

        if sales_return.invoice.discount_amount_usd > 0:
            lines_total = sum(
                (row["line_total_usd"] for row in returned_items),
                Decimal("0.00"),
            )
            share = lines_total - sales_return.total_amount_usd

            if share > 0:
                discount_share_usd = share

        return render(
            request,
            "receipts/sales_return_refund_receipt.html",
            {
                "sales_return": sales_return,
                "discount_share_usd": discount_share_usd,
                "returned_items": returned_items,
                "invoice": sales_return.invoice,
                "refunds": refunds,
                "total_refunded": sum(
                    refund.amount for refund in refunds
                ),
                "language": language,
            }
        )

class PurchaseReturnViewSet(BaseReturnViewSet):
    queryset = (
        PurchaseReturn.objects
        .select_related("invoice", "created_by")
        .prefetch_related("items", "refunds")
        .all()
    )

    serializer_class = PurchaseReturnSerializer

    def get_queryset(self):
        membership = getattr(
            self.request.user,
            "organization_membership",
            None
        )

        if (
            membership is None
            or not membership.is_active
            or not membership.organization.is_active
        ):
            raise PermissionDenied("No active organization.")

        return (
            PurchaseReturn.objects
            .filter(
                invoice__branch__organization=membership.organization
            )
            .select_related("invoice", "created_by")
            .prefetch_related("items", "refunds")
        )
    def retrieve(self, request, *args, **kwargs):
        purchase_return = self.get_object()

        if purchase_return.status == "draft":
            try:
                total_usd, total_syp = (
                    calculate_purchase_return_totals(
                        purchase_return.invoice,
                        purchase_return.items.all()
                    )
                )
            except DjangoValidationError as exc:
                raise ValidationError(exc.messages)

            purchase_return.total_amount_usd = total_usd
            purchase_return.total_amount_syp = total_syp

        serializer = self.get_serializer(purchase_return)

        return Response(serializer.data)
    @action(detail=True, methods=["post"])
    def confirm(self, request, pk=None):
        try:
            purchase_return = self.get_object()

            cash_box_id = request.data.get("cash_box_id")

            if cash_box_id is not None:
                try:
                    if not str(cash_box_id).isdigit():
                        raise ValueError()

                    cash_box_id = int(cash_box_id)

                    if cash_box_id <= 0:
                        raise ValueError()

                except (TypeError, ValueError):
                    raise ValidationError({
                        "cash_box_id": "Invalid cash box ID."
                    })

            purchase_return = confirm_purchase_return(
                purchase_return.pk,
                cash_box_id=cash_box_id
            )

        except DjangoValidationError as exc:
            raise ValidationError(exc.messages)

        serializer = self.get_serializer(purchase_return)

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )
    @action(
        detail=True,
        methods=["get"],
        url_path="refund-receipt"
    )
    def refund_receipt(self, request, pk=None):
        purchase_return = self.get_object()

        if purchase_return.status != "confirmed":
            raise NotFound(
                "Confirmed purchase return not found."
            )

        refunds = (
            PurchaseReturnRefund.objects
            .filter(purchase_return=purchase_return)
            .select_related("cash_box", "cash_transaction")
            .order_by("id")
        )

        if not refunds.exists():
            raise NotFound(
                "No cash refund exists for this purchase return."
            )

        language = request.query_params.get("lang", "ar")

        if language not in ("ar", "en"):
            language = "ar"

        returned_items = []

        for return_item in purchase_return.items.select_related(
            "invoice_item__item"
        ):
            returned_items.append({
                "name": return_item.invoice_item.item.display_name,
                "quantity": return_item.quantity,
                "unit_cost_usd": return_item.unit_cost_usd,
                "total_usd": (
                    return_item.quantity *
                    return_item.unit_cost_usd
                ),
            })
        return render(
            request,
            "receipts/purchase_return_refund_receipt.html",
            {
                "purchase_return": purchase_return,
                "invoice": purchase_return.invoice,
                "refunds": refunds,
                "total_refunded": sum(
                    refund.amount for refund in refunds
                ),
                "language": language,
                "returned_items": returned_items,
            }
        )