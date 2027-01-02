from items.models import item_display_name
from django.shortcuts import render
from rest_framework import viewsets
from .models import SalesInvoice
from .serializers import SalesInvoiceSerializer
from .models import SalesRepresentative
from .serializers import SalesRepresentativeSerializer
from rest_framework.decorators import api_view
from rest_framework.response import Response
from inventory.models import Inventory
from inventory.services import get_latest_quantity
from django.db.models import Sum
from .models import SalesInvoiceItem
from purchases.models import PurchaseInvoice
from .models import SalesPayment
from .serializers import SalesPaymentSerializer
from items.models import Item
from rest_framework.decorators import api_view
from django.shortcuts import get_object_or_404
from rest_framework.decorators import permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import PermissionDenied
from returns.models import SalesReturnRefund
from rest_framework.decorators import action
from decimal import Decimal
from returns.models import SalesReturnItem
from django.db.models import OuterRef, Subquery
from django.db.models.functions import Coalesce
from django.db.models import Q, Value
from datetime import datetime
from rest_framework.exceptions import ValidationError
class SalesInvoiceViewSet(viewsets.ModelViewSet):
    queryset = SalesInvoice.objects.none()
    serializer_class = SalesInvoiceSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user

        membership = getattr(
            user,
            "organization_membership",
            None
        )

        if not membership:
            return SalesInvoice.objects.none()

        if not membership.is_active:
            return SalesInvoice.objects.none()

        if not membership.organization.is_active:
            return SalesInvoice.objects.none()

        return SalesInvoice.objects.filter(
            branch__organization=membership.organization
        ).order_by("-id")
    def perform_create(self, serializer):
        serializer.save(
            created_by=self.request.user
        )
    @action(detail=True, methods=["get"], url_path="cash-receipt")
    def cash_receipt(self, request, pk=None):
        invoice = self.get_object()

        if invoice.payment_type != "cash":
            raise ValidationError({
                "detail": "This invoice is not a cash sale."
            })

        if not invoice.is_applied:
            raise ValidationError({
                "detail": "This invoice is not applied."
            })

        language = request.query_params.get("lang", "ar")

        if language not in ("ar", "en"):
            language = "ar"

        items = invoice.items.select_related("item").all()

        automatic_payments = invoice.payments.filter(
            notes="Automatic payment for cash sale"
        )

        cash_received = None

        if automatic_payments.count() == 1:
            cash_received = automatic_payments.first().amount

        created_by_name = (
            invoice.created_by.get_full_name()
            or invoice.created_by.get_username()
        ) if invoice.created_by else "-"

        return render(
            request,
            "receipts/cash_sale_receipt.html",
            {
                "invoice": invoice,
                "items": items,
                "language": language,
                "cash_received": cash_received,
                "created_by_name": created_by_name,
            }
        )
    def update(self, request, *args, **kwargs):
        from rest_framework.exceptions import MethodNotAllowed
        raise MethodNotAllowed(
            "PUT",
            detail="Sales invoices cannot be edited directly."
        )

    def partial_update(self, request, *args, **kwargs):
        from rest_framework.exceptions import MethodNotAllowed
        raise MethodNotAllowed(
            "PATCH",
            detail="Sales invoices cannot be edited directly."
        )
    def destroy(self, request, *args, **kwargs):
        from rest_framework.exceptions import MethodNotAllowed

        raise MethodNotAllowed(
            "DELETE",
            detail="Sales invoices cannot be deleted directly."
        )
from django.shortcuts import render
from .models import SalesInvoice


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def sales_invoice_print(request, invoice_id):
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
        SalesInvoice,
        pk=invoice_id,
        branch__organization=membership.organization
    )

    return render(
        request,
        "invoices/sales_invoice_print.html",
        {"invoice": invoice}
    )
class SalesRepresentativeViewSet(viewsets.ModelViewSet):
    queryset = SalesRepresentative.objects.none()
    serializer_class = SalesRepresentativeSerializer
    permission_classes = [IsAuthenticated]

    def get_organization(self):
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
            raise PermissionDenied(
                "User does not belong to an active organization."
            )

        return membership.organization

    def get_queryset(self):
        return SalesRepresentative.objects.filter(
            organization=self.get_organization(),
            is_active=True
        ).order_by("-id")

    def perform_create(self, serializer):
        serializer.save(
            organization=self.get_organization()
        )

    def perform_update(self, serializer):
        serializer.save(
            organization=self.get_organization()
        )
from rest_framework.response import Response

from inventory.models import Inventory
from inventory.services import get_latest_quantity


@api_view(["GET"])
def warehouse_items(request):
    warehouse_id = request.GET.get("warehouse")

    if not warehouse_id:
        return Response([])

    data = []

    item_ids = (
        Inventory.objects
        .filter(warehouse_id=warehouse_id)
        .values_list("item_id", flat=True)
        .distinct()
    )

    for item_id in item_ids:
        quantity = get_latest_quantity(
            warehouse_id=warehouse_id,
            item_id=item_id
        )

        if quantity > 0:
            last_record = (
                Inventory.objects
                .filter(
                    warehouse_id=warehouse_id,
                    item_id=item_id
                )
                .order_by("-operation_date", "-id")
                .first()
            )

            data.append({
                "id": last_record.item.id,
                "name": last_record.item.display_name,
                "retail_price": last_record.item.retail_price,
                "available_quantity": quantity,
                "item_type": last_record.item.item_type,
            })

    services = Item.objects.filter(
        item_type="service",
        # is_active=True
    )

    for service in services:
        data.append({
            "id": service.id,
            "name": service.display_name,
            "retail_price": service.retail_price,
            "available_quantity": 0,
            "item_type": "service",
        })

    return Response(data)
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def top_selling_items(request):
    from django.db.models import F, DecimalField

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

    returned_quantity = (
        SalesReturnItem.objects.filter(
            invoice_item_id=OuterRef("pk"),
            sales_return__status="confirmed"
        )
        .order_by()
        .values("invoice_item_id")
        .annotate(total=Sum("quantity"))
        .values("total")[:1]
    )

    quantity_field = DecimalField(
        max_digits=18,
        decimal_places=2
    )

    data = (
        SalesInvoiceItem.objects
        .filter(
            invoice__is_applied=True,
            invoice__branch__organization=membership.organization
        )
        .annotate(
            returned_quantity=Coalesce(
                Subquery(
                    returned_quantity,
                    output_field=quantity_field
                ),
                Value(
                    Decimal("0.00"),
                    output_field=quantity_field
                )
            )
        )
        .annotate(
            net_quantity=F("quantity") - F("returned_quantity")
        )
        .values("item_id", "item__name", "item__name_en")
        .annotate(total_quantity=Sum("net_quantity"))
        .filter(total_quantity__gt=0)
        .order_by("-total_quantity", "item_id")[:5]
    )

    return Response([
        {
            "name": item_display_name(row["item__name"], row["item__name_en"]),
            "quantity": row["total_quantity"]
        }
        for row in data
    ])
from django.db.models import Sum
from django.db.models.functions import TruncMonth
from rest_framework.decorators import api_view
from rest_framework.response import Response


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def monthly_sales_trend(request):
    from django.db.models.functions import TruncMonth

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

    invoices = (
        SalesInvoice.objects.filter(
            is_applied=True,
            branch__organization=membership.organization
        )
        .annotate(month=TruncMonth("invoice_date"))
        .prefetch_related("returns")
        .order_by("month")
    )

    monthly_totals = {}

    for invoice in invoices:
        returned = sum(
            (
                item.total_amount_usd
                for item in invoice.returns.all()
                if item.status == "confirmed"
            ),
            Decimal("0.00")
        )

        net_total = invoice.total_amount_usd - returned

        month = invoice.month.strftime("%Y-%m")

        monthly_totals[month] = (
            monthly_totals.get(
                month,
                Decimal("0.00")
            ) + net_total
        )

    return Response([
    {
        "month": datetime.strptime(month, "%Y-%m").strftime("%b"),
        "total": total
    }
    for month, total in sorted(monthly_totals.items())
])
from rest_framework.decorators import api_view
from rest_framework.response import Response
from django.db.models import Sum

class SalesPaymentViewSet(viewsets.ModelViewSet):
    http_method_names = ["get", "post", "head", "options"]
    serializer_class = SalesPaymentSerializer
    permission_classes = [IsAuthenticated]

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
            SalesPayment.objects
            .filter(
                invoice__branch__organization=membership.organization
            )
            .order_by("-payment_date")
        )
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def sales_payment_receipt_print(request, payment_id):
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
        SalesPayment.objects.select_related(
            "invoice", "cash_box"
        ),
        pk=payment_id,
        invoice__branch__organization=membership.organization
    )

    invoice = payment.invoice

    total_paid = (
        invoice.payments
        .filter(id__lte=payment.id)
        .aggregate(total=Sum("amount"))["total"]
        or 0
    )

    total_returned = (
    invoice.returns.filter(
        status="confirmed"
    ).aggregate(
        total=Sum("total_amount_usd")
        )["total"] or 0
    )

    from returns.models import SalesReturnRefund

    total_refunded = (
        SalesReturnRefund.objects.filter(
            sales_return__invoice=invoice,
            sales_return__status="confirmed",
        ).aggregate(
            total=Sum("amount")
        )["total"] or 0
    )

    remaining = max(
        invoice.total_amount_usd
        - total_returned
        - total_paid
        + total_refunded,
        0
    )

    cash_box_name = (
        payment.cash_box.name
        if payment.cash_box_id
        else "-"
    )
    language = request.GET.get("lang", "en")

    if language not in ["ar", "en"]:
        language = "en"
    return render(request, "receipts/sales_payment_receipt.html", {
        "payment": payment,
        "invoice": invoice,
        "total_paid": total_paid,
        "remaining": remaining,
        "cash_box_name": cash_box_name,
        "language": language,
        "total_returned": total_returned,
    })

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def receivables_payables(request):
    from purchases.services import get_purchase_invoice_balance
    from sales.services import get_sales_invoice_balance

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

    sales_total = Decimal("0.00")
    purchase_total = Decimal("0.00")

    sales_invoices = SalesInvoice.objects.filter(
        branch__organization=membership.organization,
        is_applied=True
    )
    for invoice in sales_invoices:
        balance = get_sales_invoice_balance(invoice)
        sales_total += balance["remaining"]
    purchase_invoices = PurchaseInvoice.objects.filter(
        branch__organization=membership.organization,
        is_applied=True
    )

    for invoice in purchase_invoices:
        balance = get_purchase_invoice_balance(invoice)
        purchase_total += balance["remaining"]

    return Response({
        "receivables": sales_total,
        "payables": purchase_total
    })

from django.db.models import F, Min, Max, Count, Sum, DecimalField, ExpressionWrapper
from django.utils.dateparse import parse_date


@api_view(["GET"])
def sales_average_price_report(request):
    item_id = request.GET.get("item")
    customer_id = request.GET.get("customer")
    date_from = request.GET.get("date_from")
    date_to = request.GET.get("date_to")

    queryset = (
        SalesInvoiceItem.objects
        .select_related("item", "invoice", "invoice__customer")
        .filter(invoice__is_applied=True)
    )

    # فلترة حسب المادة
    if item_id:
        queryset = queryset.filter(item_id=item_id)

    # فلترة حسب الزبون
    if customer_id:
        queryset = queryset.filter(
            invoice__customer_id=customer_id
        )

        # فلترة من تاريخ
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

    # فلترة إلى تاريخ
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

    # التحقق من الفترة الزمنية
    if date_from and date_to and parsed_from > parsed_to:
        return Response(
            {"detail": "date_from must not be after date_to"},
            status=400
        )
        if date_from and date_to and parsed_from > parsed_to:
            return Response(
                {"detail": "date_from must not be after date_to"},
                status=400
            )
    # احتساب المرتجعات المؤكدة
    confirmed_returns = SalesReturnItem.objects.filter(
        invoice_item_id=OuterRef("pk"),
        sales_return__status="confirmed"
    )

    if date_to:
        confirmed_returns = confirmed_returns.filter(
            Q(
                sales_return__confirmed_at__date__lte=parsed_to
            ) |
            Q(
                sales_return__confirmed_at__isnull=True,
                sales_return__return_date__date__lte=parsed_to
            )
        )

    returned_quantity_subquery = (
        confirmed_returns
        .order_by()
        .values("invoice_item_id")
        .annotate(total_returned=Sum("quantity"))
        .values("total_returned")[:1]
    )

    queryset = queryset.annotate(
        returned_quantity=Coalesce(
            Subquery(
                returned_quantity_subquery,
                output_field=DecimalField(
                    max_digits=18,
                    decimal_places=2
                )
            ),
            Value(Decimal("0.00")),
            output_field=DecimalField(
                max_digits=18,
                decimal_places=2
            )
        )
    ).annotate(
        net_quantity=F("quantity") - F("returned_quantity")
    )
    queryset = queryset.annotate(
        total_line_usd=ExpressionWrapper(
            F("net_quantity") * F("unit_price_usd"),
            output_field=DecimalField(
                max_digits=28,
                decimal_places=4
            )
        ),
        total_line_syp=ExpressionWrapper(
            F("net_quantity") * F("unit_price_syp"),
            output_field=DecimalField(
                max_digits=28,
                decimal_places=4
            )
        ),
    )

    rows = (
        queryset
        .values(
            "item_id",
            "item__name",
            "item__name_en",
        )
        .annotate(
            total_quantity=Sum("quantity"),
            total_returned_quantity=Sum("returned_quantity"),
            total_net_quantity=Sum("net_quantity"),

            total_sales_usd=Sum("total_line_usd"),
            total_sales_syp=Sum("total_line_syp"),

            min_price_usd=Min(
                "unit_price_usd",
                filter=Q(net_quantity__gt=0)
            ),
            max_price_usd=Max(
                "unit_price_usd",
                filter=Q(net_quantity__gt=0)
            ),

            min_price_syp=Min(
                "unit_price_syp",
                filter=Q(net_quantity__gt=0)
            ),
            max_price_syp=Max(
                "unit_price_syp",
                filter=Q(net_quantity__gt=0)
            ),

            invoice_count=Count(
                "invoice_id",
                distinct=True,
                filter=Q(net_quantity__gt=0)
            ),
        )
        .order_by("item__name")
    )

    result = []

    for row in rows:
        quantity = row["total_quantity"] or Decimal("0")
        returned = row["total_returned_quantity"] or Decimal("0")
        net_quantity = row["total_net_quantity"] or Decimal("0")

        total_usd = row["total_sales_usd"] or Decimal("0")
        total_syp = row["total_sales_syp"] or Decimal("0")

        result.append({
            "item_id": row["item_id"],
            "item_name": item_display_name(
                row["item__name"], row["item__name_en"]
            ),

            "total_quantity": quantity,
            "returned_quantity": returned,
            "net_quantity": net_quantity,

            "average_price_usd":
                total_usd / net_quantity
                if net_quantity > 0 else None,

            "average_price_syp":
                total_syp / net_quantity
                if net_quantity > 0 else None,

            "min_price_usd": row["min_price_usd"],
            "max_price_usd": row["max_price_usd"],

            "min_price_syp": row["min_price_syp"],
            "max_price_syp": row["max_price_syp"],

            "invoice_count": row["invoice_count"],
        })

    return Response(result)