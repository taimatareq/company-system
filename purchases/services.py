from decimal import Decimal, ROUND_HALF_UP
from django.db import transaction
from branches.models import Branch
from warehouses.models import Warehouse
from suppliers.models import Supplier
from finance.models import ExchangeRate
from items.models import Item
from inventory.models import Inventory
from .models import PurchaseInvoice, PurchaseInvoiceItem, PurchasePayment
from cashboxes.models import CashBox, CashBoxTransaction
from rest_framework.exceptions import ValidationError
from inventory.services import get_latest_quantity
from django.shortcuts import get_object_or_404
from django.db.models import Sum
from rest_framework.exceptions import PermissionDenied

UNIT_SCALE = Decimal("0.0001")


class PurchaseService:
    @staticmethod
    @transaction.atomic
    def create_invoice(validated_data, user):
        items_data = validated_data.pop("items")

        membership = getattr(
            user,
            "organization_membership",
            None
        )

        if (
            membership is None
            or not membership.is_active
            or not membership.organization.is_active
        ):
            raise PermissionDenied("No active organization.")

        branch = get_object_or_404(
            Branch,
            pk=validated_data["branch"],
            organization=membership.organization
        )
        warehouse = get_object_or_404(
            Warehouse,
            pk=validated_data["warehouse"],
            organization=membership.organization
        )

        if warehouse.type == "branch" and warehouse.branch_id != branch.id:
            raise PermissionDenied(
                "Warehouse does not belong to the selected branch."
            )
        supplier = get_object_or_404(
            Supplier,
            pk=validated_data["supplier"],
            organization=membership.organization
        )

        if validated_data.get("exchange_rate"):
            exchange_rate_obj = ExchangeRate.objects.filter(
                pk=validated_data["exchange_rate"]
            ).first()

            if exchange_rate_obj is None:
                raise ValidationError({
                    "exchange_rate": "Exchange rate does not exist."
                })
        else:
            exchange_rate_obj = ExchangeRate.objects.order_by("-rate_date").first()

            if exchange_rate_obj is None:
                raise ValidationError({
                    "exchange_rate": "Exchange rate is required."
                })

        exchange_rate_value = exchange_rate_obj.usd_to_syp
        payment_type = validated_data["payment_type"]
        cash_box = None

        if payment_type == "cash":
            cash_box_id = validated_data.get("cash_box")

            if not cash_box_id:
                raise ValidationError({
                    "cash_box": "Cash box is required for cash invoices."
                })

            cash_box = CashBox.objects.filter(
                pk=cash_box_id,
                branch=branch,
                box_type="cash"
            ).first()

            if cash_box is None:
                raise ValidationError({
                    "cash_box": "Invalid cash box for the selected branch."
                })
        invoice_status = (
                "paid"
                if payment_type == "cash"
                else "unpaid"
            )
        invoice = PurchaseInvoice.objects.create(
            created_by=user if user.is_authenticated else None,
            branch=branch,
            cash_box=cash_box,
            warehouse=warehouse,
            supplier=supplier,
            invoice_date=validated_data["invoice_date"],
            payment_type=payment_type,
            due_date=validated_data.get("due_date"),
            status=invoice_status,
            exchange_rate=exchange_rate_obj,
            exchange_rate_value=exchange_rate_value,
            total_amount=Decimal("0.00"),
            total_amount_usd=Decimal("0.00"),
            total_amount_syp=Decimal("0.00"),
            is_applied=True,
        )

        total_usd = Decimal("0.00")
        total_syp = Decimal("0.00")

        for item_data in items_data:
            item = get_object_or_404(
                Item,
                pk=item_data["item"],
                organization=membership.organization
            )
            quantity = item_data["quantity"]
            unit_cost_usd = item_data["unit_cost_usd"].quantize(
                UNIT_SCALE,
                rounding=ROUND_HALF_UP
            )

            # SYP unit cost is always derived on the server from the
            # USD cost and the invoice rate; client SYP is ignored.
            unit_cost_syp = (
                unit_cost_usd * exchange_rate_value
            ).quantize(
                UNIT_SCALE,
                rounding=ROUND_HALF_UP
            )

            line_total_usd = quantity * unit_cost_usd
            line_total_syp = quantity * unit_cost_syp

            PurchaseInvoiceItem.objects.create(
                invoice=invoice,
                item=item,
                quantity=quantity,
                unit_cost_usd=unit_cost_usd,
                unit_cost_syp=unit_cost_syp,
            )
            if item.item_type == "product":
                old_quantity = get_latest_quantity(
                    warehouse_id=warehouse.id,
                    item_id=item.id
                )

                new_quantity = old_quantity + quantity

                Inventory.objects.create(
                    warehouse=warehouse,
                    item=item,
                    quantity=new_quantity,
                    operation_type="purchase"
                )

            total_usd += line_total_usd
            total_syp += line_total_syp

        total_usd = total_usd.quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP
        )

        total_syp = total_syp.quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP
        )

        invoice.total_amount_usd = total_usd
        invoice.total_amount_syp = total_syp
        invoice.total_amount = total_syp
        invoice.save()

        if payment_type == "cash" and invoice.total_amount_usd > 0:
                PurchasePayment.objects.create(
                    invoice=invoice,
                    cash_box=cash_box,
                    payment_date=invoice.invoice_date,
                    amount=invoice.total_amount_usd,
                    notes="Automatic cash purchase payment"
                )

                CashBoxTransaction.objects.create(
                    cash_box=cash_box,
                    transaction_type="out",
                    amount=invoice.total_amount_usd,
                    description=f"Cash purchase - Invoice PI-{invoice.id:04d}"
                )

        return invoice
def get_purchase_invoice_balance(invoice):
    from returns.models import PurchaseReturnRefund

    gross_total = invoice.total_amount_usd

    total_paid = (
        invoice.payments.aggregate(
            total=Sum("amount")
        )["total"] or Decimal("0.00")
    )

    # Support legacy cash invoices.
    if invoice.payment_type == "cash":
        total_paid = gross_total

    total_returned = (
        invoice.returns.filter(
            status="confirmed"
        ).aggregate(
            total=Sum("total_amount_usd")
        )["total"] or Decimal("0.00")
    )

    total_refunded = (
        PurchaseReturnRefund.objects.filter(
            purchase_return__invoice=invoice,
            purchase_return__status="confirmed"
        ).aggregate(
            total=Sum("amount")
        )["total"] or Decimal("0.00")
    )

    net_total = gross_total - total_returned
    net_paid = total_paid - total_refunded

    remaining = max(
        Decimal("0.00"),
        net_total - net_paid
    )

    refundable = max(
        Decimal("0.00"),
        net_paid - net_total
    )

    return {
        "gross_total": gross_total,
        "total_paid": total_paid,
        "total_returned": total_returned,
        "total_refunded": total_refunded,
        "net_total": net_total,
        "net_paid": net_paid,
        "remaining": remaining,
        "refundable": refundable,
    }