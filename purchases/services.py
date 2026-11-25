from decimal import Decimal
from django.db import transaction
from branches.models import Branch
from warehouses.models import Warehouse
from suppliers.models import Supplier
from finance.models import ExchangeRate
from items.models import Item
from inventory.models import Inventory
from .models import PurchaseInvoice, PurchaseInvoiceItem
from inventory.services import get_latest_quantity
from django.shortcuts import get_object_or_404
from rest_framework.exceptions import PermissionDenied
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

        exchange_rate_obj = None
        exchange_rate_value = Decimal("0.00")

        if validated_data.get("exchange_rate"):
             exchange_rate_obj = ExchangeRate.objects.get(pk=validated_data["exchange_rate"])
        else:
             exchange_rate_obj = ExchangeRate.objects.order_by("-rate_date").first()

        if exchange_rate_obj:
            exchange_rate_value = exchange_rate_obj.usd_to_syp
        payment_type = validated_data["payment_type"]

        invoice_status = (
                "paid"
                if payment_type == "cash"
                else "unpaid"
            )
        invoice = PurchaseInvoice.objects.create(
            created_by=user if user.is_authenticated else None,
            branch=branch,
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
            unit_cost_usd = item_data["unit_cost_usd"]
            unit_cost_syp = item_data["unit_cost_syp"]

            line_total_usd = quantity * unit_cost_usd
            line_total_syp = quantity * unit_cost_syp

            PurchaseInvoiceItem.objects.create(
                invoice=invoice,
                item=item,
                quantity=quantity,
                unit_cost_usd=unit_cost_usd,
                unit_cost_syp=unit_cost_syp,
            )
            old_quantity = get_latest_quantity(
                warehouse_id=warehouse.id,
                item_id=item.id)
            new_quantity = old_quantity + quantity
            Inventory.objects.create(
            warehouse=warehouse,
            item=item,
            quantity=new_quantity,
            operation_type='purchase'
)

            total_usd += line_total_usd
            total_syp += line_total_syp

        invoice.total_amount_usd = total_usd
        invoice.total_amount_syp = total_syp
        invoice.total_amount = total_syp
        invoice.save()

        return invoice