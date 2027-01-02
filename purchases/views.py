from items.models import item_display_name
from rest_framework import status, viewsets
from rest_framework.response import Response
from .services import PurchaseService, get_purchase_invoice_balance
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import ValidationError
from .models import PurchaseInvoice
from rest_framework.decorators import api_view
from rest_framework.response import Response
from .models import PurchaseInvoiceItem
from .models import PurchasePayment
from .serializers import (
    PurchaseInvoiceSerializer,
    PurchaseInvoiceCreateSerializer,
    PurchasePaymentSerializer,
)
from rest_framework.decorators import action
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import render
from django.db.models import Sum
from rest_framework.decorators import api_view
from purchases.models import PurchaseInvoice
from sales.models import SalesInvoice
from returns.services import get_available_return_quantity
from django.shortcuts import get_object_or_404
from rest_framework.exceptions import PermissionDenied
class PurchaseInvoiceViewSet(viewsets.ViewSet):
    permission_classes = [IsAuthenticated]
    def list(self, request):
        membership = getattr(
            request.user,
            "organization_membership",
            None
        )

        if (
            membership is None
            or not membership.is_active
            or not membership.organization.is_active
        ):
            raise PermissionDenied("No active organization.")

        invoices = PurchaseInvoice.objects.filter(
            branch__organization=membership.organization
        ).order_by("-id")

        data = []

        for invoice in invoices:
            balance = get_purchase_invoice_balance(invoice)

            data.append({
                "id": invoice.id,
                "invoice_number": f"PI-{invoice.id:04d}",
                "branch_id": invoice.branch_id,
                "supplier": invoice.supplier.name,
                "warehouse": invoice.warehouse.name,
                "invoice_date": invoice.invoice_date,
                "payment_type": invoice.payment_type,
                "status": invoice.status,
                "total_amount_usd": invoice.total_amount_usd,
                "total_amount_syp": invoice.total_amount_syp,
                "total_paid": balance["total_paid"],
                "total_returned": balance["total_returned"],
                "total_refunded": balance["total_refunded"],
                "net_total": balance["net_total"],
                "net_paid": balance["net_paid"],
                "remaining": balance["remaining"],
                "refundable": balance["refundable"],
            })

        return Response(data)

    def retrieve(self, request, pk=None):
        membership = getattr(
            request.user,
            "organization_membership",
            None
        )

        if (
            membership is None
            or not membership.is_active
            or not membership.organization.is_active
        ):
            raise PermissionDenied("No active organization.")

        invoice = get_object_or_404(
            PurchaseInvoice,
            pk=pk,
            branch__organization=membership.organization
        )

        balance = get_purchase_invoice_balance(invoice)

        items = []

        for invoice_item in invoice.items.all():
            available_quantity = get_available_return_quantity(
                invoice_item, "purchase"
            )
            returned_quantity = max(
                invoice_item.quantity - available_quantity,
                0
            )

            items.append({
                "id": invoice_item.id,
                "item": invoice_item.item.display_name,
                "quantity": invoice_item.quantity,
                "returned_quantity": returned_quantity,
                "available_return_quantity": available_quantity,
                "unit_cost_usd": invoice_item.unit_cost_usd,
                "unit_cost_syp": invoice_item.unit_cost_syp,

                "total_usd": (
                    invoice_item.quantity *
                    invoice_item.unit_cost_usd
                ),
                "total_syp": (
                    invoice_item.quantity *
                    invoice_item.unit_cost_syp
                ),
            })

        return Response({
            "id": invoice.id,
            "invoice_number": f"PI-{invoice.id:04d}",
            "branch": invoice.branch.name,
            "branch_id": invoice.branch_id,
            "warehouse": invoice.warehouse.name,
            "supplier": invoice.supplier.name,
            "invoice_date": invoice.invoice_date,
            "payment_type": invoice.payment_type,
            "status": invoice.status,
            "total_amount_usd": invoice.total_amount_usd,
            "total_amount_syp": invoice.total_amount_syp,
            "items": items,
            "total_paid": balance["total_paid"],
            "total_returned": balance["total_returned"],
            "total_refunded": balance["total_refunded"],
            "net_total": balance["net_total"],
            "net_paid": balance["net_paid"],
            "remaining": balance["remaining"],
            "refundable": balance["refundable"],
        })

    def create(self, request):
        serializer = PurchaseInvoiceCreateSerializer(
            data=request.data
        )
        serializer.is_valid(raise_exception=True)

        invoice = PurchaseService.create_invoice(
            validated_data=serializer.validated_data,
            user=request.user
        )

        return Response(
            {
                "id": invoice.id,
                "message": "Purchase invoice created successfully"
            },
            status=status.HTTP_201_CREATED
        )
    @action(
        detail=True,
        methods=["get"],
        url_path="cash-receipt"
    )
    def cash_receipt(self, request, pk=None):

        membership = getattr(
            request.user,
            "organization_membership",
            None
        )

        if (
            membership is None
            or not membership.is_active
            or not membership.organization.is_active
        ):
            raise PermissionDenied(
                "No active organization."
            )

        invoice = get_object_or_404(
            PurchaseInvoice.objects.select_related(
                "supplier",
                "branch",
                "warehouse",
                "cash_box"
            ),
            pk=pk,
            branch__organization=membership.organization,
            payment_type="cash",
            is_applied=True
        )

        items = []

        for invoice_item in invoice.items.select_related("item"):
            items.append({
                "item": invoice_item.item,
                "quantity": invoice_item.quantity,
                "unit_cost_usd": invoice_item.unit_cost_usd,
                "line_total_usd": (
                    invoice_item.quantity
                    * invoice_item.unit_cost_usd
                ),
            })

        automatic_payments = list(
            invoice.payments.filter(
                notes="Automatic cash purchase payment"
            ).select_related("cash_box")[:2]
        )

        cash_paid = None

        if len(automatic_payments) == 1:
            cash_paid = automatic_payments[0].amount

        language = request.GET.get("lang", "ar")

        if language not in ("ar", "en"):
            language = "ar"

        return render(
            request,
            "receipts/cash_purchase_receipt.html",
            {
                "language": language,
                "invoice": invoice,
                "items": items,
                "cash_paid": cash_paid,
            }
        )
    def update(self, request, pk=None):
        raise ValidationError(
            "Purchase invoices cannot be updated after creation."
        )

    def partial_update(self, request, pk=None):
        raise ValidationError(
            "Purchase invoices cannot be updated after creation."
        )

    def destroy(self, request, pk=None):
        raise ValidationError(
            "Purchase invoices cannot be deleted after creation."
        )
from rest_framework.decorators import api_view
from .models import PurchaseInvoiceItem

from items.models import Item
@api_view(["GET"])
def last_purchase_price(request, item_id):

    last_item = (
        PurchaseInvoiceItem.objects
        .filter(item_id=item_id)
        .order_by("-id")
        .first()
    )

    if last_item:
        return Response({
            "unit_cost_usd": last_item.unit_cost_usd,
            "unit_cost_syp": last_item.unit_cost_syp,
        })

    item = Item.objects.get(pk=item_id)

    return Response({
        "unit_cost_usd": item.retail_price,
        "unit_cost_syp": 0,
    })
class PurchasePaymentViewSet(viewsets.ModelViewSet):
    queryset = PurchasePayment.objects.all().order_by("-payment_date")
    serializer_class = PurchasePaymentSerializer

    permission_classes = [IsAuthenticated]

    http_method_names = ["get", "post", "head", "options"]

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def purchase_payment_receipt_print(
        request,
        payment_id
    ):

        membership = getattr(
            request.user,
            "organization_membership",
            None
        )

        if (
            membership is None
            or not membership.is_active
            or not membership.organization.is_active
        ):
            raise PermissionDenied("No active organization.")

        payment = get_object_or_404(
            PurchasePayment.objects.select_related("invoice"),
            pk=payment_id,
            invoice__branch__organization=membership.organization
        )

        invoice = payment.invoice

        from decimal import Decimal
        from returns.models import PurchaseReturnRefund
        from django.db.models import Q

        zero = Decimal("0.00")
        receipt_time = payment.created_at

        # Payments recorded up to this receipt.
        total_paid = (
            invoice.payments.filter(
                id__lte=payment.id
            ).aggregate(
                total=Sum("amount")
            )["total"] or zero
        )

        # Returns confirmed before this payment was recorded.
        total_returned = (
            invoice.returns.filter(
                status="confirmed"
            ).filter(
                Q(confirmed_at__lte=receipt_time) |
                Q(
                    confirmed_at__isnull=True,
                    return_date__lte=receipt_time
                )
            ).aggregate(
                total=Sum("total_amount_usd")
            )["total"] or zero
        )

        # Refunds recorded before this payment.
        total_refunded = (
            PurchaseReturnRefund.objects.filter(
                purchase_return__invoice=invoice,
                purchase_return__status="confirmed",
                created_at__lte=receipt_time
            ).aggregate(
                total=Sum("amount")
            )["total"] or zero
        )

        net_total = (
            invoice.total_amount_usd - total_returned
        )

        net_paid = total_paid - total_refunded

        previous_paid = net_paid - payment.amount

        remaining = max(
            zero,
            net_total - net_paid
        )
        language = request.GET.get("lang", "ar")

        if language not in ("ar", "en"):
            language = "ar"

        return render(
            request,
            "receipts/purchase_payment_receipt.html",
            {
                "language": language,
                "payment": payment,
                "invoice": invoice,
                "total_returned": total_returned,
                "total_refunded": total_refunded,
                "net_total": net_total,
                "previous_paid": previous_paid,
                "total_paid": total_paid,
                "net_paid": net_paid,
                "remaining": remaining,
            }
        )
@api_view(["GET"])
def receivables_payables(request):

    sales_total = 0

    for invoice in SalesInvoice.objects.all():

        paid = (

            invoice.payments.aggregate(
                total=Sum("amount")
            )["total"]

            or 0

        )

        remaining = (
            invoice.total_amount_usd
            - paid
        )

        sales_total += max(
            remaining,
            0
        )

    purchase_total = 0

    for invoice in PurchaseInvoice.objects.all():

        paid = (

            invoice.payments.aggregate(
                total=Sum("amount")
            )["total"]

            or 0

        )

        remaining = (
            invoice.total_amount_usd
            - paid
        )

        purchase_total += max(
            remaining,
            0
        )

    return Response({

        "receivables":
        sales_total,

        "payables":
        purchase_total

    })

from django.db.models import F, Min, Max, Count, DecimalField, ExpressionWrapper
from django.utils.dateparse import parse_date


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def purchase_average_price_report(request):
    from decimal import Decimal
    from returns.models import PurchaseReturnItem
    from django.db.models import OuterRef, Subquery, Value, Q
    from django.db.models.functions import Coalesce

    membership = getattr(
        request.user,
        "organization_membership",
        None
    )

    if (
        membership is None
        or not membership.is_active
        or not membership.organization.is_active
    ):
        raise PermissionDenied("No active organization.")

    item_id = request.GET.get("item")
    supplier_id = request.GET.get("supplier")
    date_from = request.GET.get("date_from")
    date_to = request.GET.get("date_to")

    parsed_from = None
    parsed_to = None

    queryset = (
        PurchaseInvoiceItem.objects
        .select_related("item", "invoice")
        .filter(
            invoice__is_applied=True,
            invoice__branch__organization=membership.organization
        )
    )

    if item_id:
        queryset = queryset.filter(item_id=item_id)

    if supplier_id:
        queryset = queryset.filter(
            invoice__supplier_id=supplier_id
        )

    if date_from:
        parsed_from = parse_date(date_from)

        if not parsed_from:
            return Response(
                {"detail": "Invalid date_from"},
                status=400
            )

        queryset = queryset.filter(
            invoice__invoice_date__date__gte=parsed_from
        )

    if date_to:
        parsed_to = parse_date(date_to)

        if not parsed_to:
            return Response(
                {"detail": "Invalid date_to"},
                status=400
            )

        queryset = queryset.filter(
            invoice__invoice_date__date__lte=parsed_to
        )

    if parsed_from and parsed_to and parsed_from > parsed_to:
        return Response(
            {"detail": "Invalid date range"},
            status=400
        )

    returned_items = PurchaseReturnItem.objects.filter(
        invoice_item_id=OuterRef("pk"),
        purchase_return__status="confirmed"
    )

    if parsed_to:
        returned_items = returned_items.filter(
            purchase_return__return_date__date__lte=parsed_to
        )

    returned_items = (
        returned_items
        .order_by()
        .values("invoice_item_id")
        .annotate(total=Sum("quantity"))
        .values("total")[:1]
    )

    quantity_field = DecimalField(
        max_digits=18,
        decimal_places=2
    )

    money_field = DecimalField(
        max_digits=28,
        decimal_places=4
    )

    queryset = queryset.annotate(
        returned_quantity=Coalesce(
            Subquery(
                returned_items,
                output_field=quantity_field
            ),
            Value(Decimal("0.00")),
            output_field=quantity_field
        )
    ).annotate(
        net_quantity=ExpressionWrapper(
            F("quantity") - F("returned_quantity"),
            output_field=quantity_field
        )
    ).annotate(
        net_line_usd=ExpressionWrapper(
            F("net_quantity") * F("unit_cost_usd"),
            output_field=money_field
        ),
        net_line_syp=ExpressionWrapper(
            F("net_quantity") * F("unit_cost_syp"),
            output_field=money_field
        )
    )

    rows = (
        queryset
        .values("item_id", "item__name", "item__name_en")
        .annotate(
            total_quantity=Sum("quantity"),
            returned_total=Sum("returned_quantity"),
            net_total_quantity=Sum("net_quantity"),

            total_purchase_usd=Sum("net_line_usd"),
            total_purchase_syp=Sum("net_line_syp"),

            min_price_usd=Min(
                "unit_cost_usd",
                filter=Q(net_quantity__gt=0)
            ),
            max_price_usd=Max(
                "unit_cost_usd",
                filter=Q(net_quantity__gt=0)
            ),
            min_price_syp=Min(
                "unit_cost_syp",
                filter=Q(net_quantity__gt=0)
            ),
            max_price_syp=Max(
                "unit_cost_syp",
                filter=Q(net_quantity__gt=0)
            ),

            invoice_count=Count(
                "invoice_id",
                distinct=True,
                filter=Q(net_quantity__gt=0)
            )
        )
        .order_by("item__name")
    )

    result = []

    for row in rows:
        quantity = row["net_total_quantity"] or Decimal("0")
        total_usd = row["total_purchase_usd"] or Decimal("0")
        total_syp = row["total_purchase_syp"] or Decimal("0")

        result.append({
            "item_id": row["item_id"],
            "item_name": item_display_name(
                row["item__name"], row["item__name_en"]
            ),

            "total_quantity": row["total_quantity"],
            "returned_quantity": row["returned_total"],
            "net_quantity": quantity,

            "average_price_usd":
                total_usd / quantity
                if quantity > 0 else None,

            "average_price_syp":
                total_syp / quantity
                if quantity > 0 else None,

            "min_price_usd": row["min_price_usd"],
            "max_price_usd": row["max_price_usd"],
            "min_price_syp": row["min_price_syp"],
            "max_price_syp": row["max_price_syp"],

            "invoice_count": row["invoice_count"]
        })

    return Response(result)