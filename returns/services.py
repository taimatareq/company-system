from decimal import Decimal, ROUND_HALF_UP
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Sum
from inventory.models import Inventory
from inventory.services import get_latest_quantity
from cashboxes.models import CashBox, CashBoxTransaction
from .models import SalesReturnRefund, PurchaseReturnRefund
from sales.models import SalesInvoice, SalesInvoiceItem
from sales.services import apply_invoice_discount
from purchases.services import get_purchase_invoice_balance
from purchases.models import PurchaseInvoice, PurchaseInvoiceItem
from .models import (
    SalesReturn,
    SalesReturnItem,
    PurchaseReturn,
    PurchaseReturnItem,
)
from django.utils import timezone

def get_available_return_quantity(invoice_item, return_type):
    """
    Calculate remaining quantity available for return.
    Only confirmed returns are counted.
    """

    if return_type == "sales":
        if not isinstance(invoice_item, SalesInvoiceItem):
            raise ValueError("Expected a sales invoice item")

        return_items = SalesReturnItem.objects.filter(
            invoice_item=invoice_item,
            sales_return__status="confirmed",
        )

    elif return_type == "purchase":
        if not isinstance(invoice_item, PurchaseInvoiceItem):
            raise ValueError("Expected a purchase invoice item")

        return_items = PurchaseReturnItem.objects.filter(
            invoice_item=invoice_item,
            purchase_return__status="confirmed",
        )

    else:
        raise ValueError("Invalid return type")

    returned_quantity = (
        return_items.aggregate(total=Sum("quantity"))["total"]
        or Decimal("0")
    )

    available_quantity = (
        invoice_item.quantity - returned_quantity
    )

    return max(Decimal("0"), available_quantity)


def validate_return_quantity(invoice_item, quantity, return_type):
    """
    Validate the requested return quantity.
    """

    try:
        quantity = Decimal(str(quantity))
    except (TypeError, ValueError, ArithmeticError):
        raise ValidationError("Invalid return quantity.")

    if not quantity.is_finite():
        raise ValidationError("Invalid return quantity.")

    if quantity <= 0:
        raise ValidationError(
            "Return quantity must be greater than zero."
        )

    available_quantity = get_available_return_quantity(
        invoice_item,
        return_type,
    )

    if quantity > available_quantity:
        raise ValidationError(
            f"Cannot return {quantity} units. "
            f"Only {available_quantity} units are available."
        )

    return True


def validate_return_invoice_item(invoice, invoice_item, return_type):
    """
    Ensure invoice item belongs to the selected invoice.
    """

    if return_type == "sales":
        if not isinstance(invoice, SalesInvoice):
            raise ValidationError(
                "Sales returns require a sales invoice."
            )

        if not isinstance(invoice_item, SalesInvoiceItem):
            raise ValidationError(
                "Sales returns require a sales invoice item."
            )

    elif return_type == "purchase":
        if not isinstance(invoice, PurchaseInvoice):
            raise ValidationError(
                "Purchase returns require a purchase invoice."
            )

        if not isinstance(invoice_item, PurchaseInvoiceItem):
            raise ValidationError(
                "Purchase returns require a purchase invoice item."
            )

    else:
        raise ValidationError("Invalid return type.")

    if invoice_item.invoice_id != invoice.id:
        raise ValidationError(
            "This item does not belong to the selected invoice."
        )

    return True


def validate_return_items(invoice, return_items, return_type):
    """
    Validate all return lines together.

    Multiple lines referencing the same invoice item must not
    exceed the remaining quantity available for return.
    """

    quantities_by_invoice_item = {}
    invoice_items_by_id = {}

    for return_item in return_items:
        invoice_item = return_item.invoice_item

        validate_return_invoice_item(
            invoice,
            invoice_item,
            return_type,
        )

        quantity = Decimal(str(return_item.quantity))

        if not quantity.is_finite() or quantity <= 0:
            raise ValidationError(
                "Return quantity must be greater than zero."
            )

        invoice_item_id = invoice_item.pk

        quantities_by_invoice_item[invoice_item_id] = (
            quantities_by_invoice_item.get(
                invoice_item_id,
                Decimal("0"),
            ) + quantity
        )

        invoice_items_by_id[invoice_item_id] = invoice_item

    for invoice_item_id, total_quantity in (
        quantities_by_invoice_item.items()
    ):
        validate_return_quantity(
            invoice_items_by_id[invoice_item_id],
            total_quantity,
            return_type,
        )

    return True


def calculate_sales_return_totals(invoice, return_items):
    previous_usd = Decimal("0.00")
    previous_syp = Decimal("0.00")

    confirmed_items = SalesReturnItem.objects.filter(
        sales_return__invoice=invoice,
        sales_return__status="confirmed"
    ).select_related("invoice_item")

    for item in confirmed_items:
        previous_usd += (
            item.quantity * item.invoice_item.unit_price_usd
        )
        previous_syp += (
            item.quantity * item.invoice_item.unit_price_syp
        )

    current_usd = Decimal("0.00")
    current_syp = Decimal("0.00")

    for item in return_items:
        current_usd += (
            item.quantity * item.invoice_item.unit_price_usd
        )
        current_syp += (
            item.quantity * item.invoice_item.unit_price_syp
        )

    previous_totals = invoice.returns.filter(
        status="confirmed"
    ).aggregate(
        usd=Sum("total_amount_usd"),
        syp=Sum("total_amount_syp")
    )

    # Cumulative value at the original prices, rounded once; then the
    # invoice discount share (no change for invoices without a discount),
    # so that returning everything gives exactly the invoice total.
    cumulative_usd = apply_invoice_discount(
        invoice,
        (previous_usd + current_usd).quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP
        ),
        "usd",
    )

    cumulative_syp = apply_invoice_discount(
        invoice,
        (previous_syp + current_syp).quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP
        ),
        "syp",
    )

    total_usd = cumulative_usd - (previous_totals["usd"] or Decimal("0.00"))
    total_syp = cumulative_syp - (previous_totals["syp"] or Decimal("0.00"))

    if total_usd < 0 or total_syp < 0:
        raise ValidationError(
            "Invalid cumulative return totals."
        )

    return total_usd, total_syp    
@transaction.atomic
def confirm_sales_return(return_id, cash_box_id=None):
    """
    Confirm a sales return, restore stock,
    and refund the customer when necessary.
    """

    sales_return = (
        SalesReturn.objects
        .select_for_update()
        .select_related("invoice")
        .get(pk=return_id)
    )

    if sales_return.status != "draft":
        raise ValidationError(
            "Only draft sales returns can be confirmed."
        )

    invoice = SalesInvoice.objects.select_for_update().get(
        pk=sales_return.invoice_id
    )

    if not invoice.is_applied:
        raise ValidationError(
            "The original sales invoice must be applied first."
        )

    return_items = list(
        sales_return.items.select_related(
            "invoice_item__item"
        )
    )

    if not return_items:
        raise ValidationError(
            "Cannot confirm an empty sales return."
        )

    validate_return_items(
        invoice,
        return_items,
        "sales",
    )

    total_usd, total_syp = calculate_sales_return_totals(
        invoice,
        return_items
    )

    # Previous confirmed returns.
    previous_returns = (
        invoice.returns.filter(
            status="confirmed"
        ).aggregate(
            total=Sum("total_amount_usd")
        )["total"] or Decimal("0.00")
    )

    # Total customer payments.
    total_paid = (
        invoice.payments.aggregate(
            total=Sum("amount")
        )["total"] or Decimal("0.00")
    )

    # Previous cash refunds for this invoice.
    previous_refunds = (
        SalesReturnRefund.objects.filter(
            sales_return__invoice=invoice
        ).aggregate(
            total=Sum("amount")
        )["total"] or Decimal("0.00")
    )

    total_returns_after = previous_returns + total_usd

    net_total = (
        invoice.total_amount_usd - total_returns_after
    )
    if net_total < Decimal("0.00"):
        raise ValidationError(
            "Total returns cannot exceed the invoice total."
        )
    # Total refund entitlement after this return.
    refundable_total = max(
        Decimal("0.00"),
        total_paid - net_total
    )

    # Subtract refunds already issued.
    refund_amount = max(
        Decimal("0.00"),
        refundable_total - previous_refunds
    )

    selected_cash_box = None

    # Validate cash box before modifying inventory.
    if refund_amount > 0:

        if cash_box_id is None:
            raise ValidationError(
                "Cash box is required for this refund."
            )

        selected_cash_box = (
            CashBox.objects.select_for_update()
            .filter(
                pk=cash_box_id,
                branch_id=invoice.branch_id,
                box_type="cash",
            )
            .first()
        )

        if selected_cash_box is None:
            raise ValidationError(
                "Invalid cash box for this invoice branch."
            )

    # Restore inventory.
    for return_item in return_items:
        item = return_item.invoice_item.item

        if item.item_type == "service":
            continue

        old_quantity = get_latest_quantity(
            warehouse_id=invoice.warehouse_id,
            item_id=item.id,
        )

        Inventory.objects.create(
            warehouse_id=invoice.warehouse_id,
            item=item,
            quantity=old_quantity + return_item.quantity,
            operation_type="sales_return",
        )

    # Confirm sales return.
    sales_return.total_amount_usd = total_usd
    sales_return.total_amount_syp = total_syp
    sales_return.status = "confirmed"
    sales_return.confirmed_at = timezone.now()

    sales_return.save(
        update_fields=[
            "total_amount_usd",
            "total_amount_syp",
            "status",
            "confirmed_at",
        ]
    )

    # Record cash refund.
    if refund_amount > 0:

        cash_transaction = CashBoxTransaction.objects.create(
            cash_box=selected_cash_box,
            transaction_type="out",
            amount=refund_amount,
            description=(
                f"Sales return refund #{sales_return.id} "
                f"for invoice #{invoice.id}"
            ),
        )

        SalesReturnRefund.objects.create(
            sales_return=sales_return,
            cash_box=selected_cash_box,
            amount=refund_amount,
            cash_transaction=cash_transaction,
        )

    # Net payments after refunds.
    net_paid = total_paid - (
        previous_refunds + refund_amount
    )

    # Update invoice status.
    if net_paid >= net_total:
        invoice.status = "paid"
    elif net_paid > 0:
        invoice.status = "partial"
    else:
        invoice.status = "unpaid"

    invoice.save(update_fields=["status"])

    return sales_return

def calculate_purchase_return_totals(invoice, return_items):
    previous_usd = Decimal("0.00")
    previous_syp = Decimal("0.00")

    confirmed_items = PurchaseReturnItem.objects.filter(
        purchase_return__invoice=invoice,
        purchase_return__status="confirmed"
    ).select_related("invoice_item")

    for item in confirmed_items:
        previous_usd += (
            item.quantity * item.invoice_item.unit_cost_usd
        )
        previous_syp += (
            item.quantity * item.invoice_item.unit_cost_syp
        )

    current_usd = Decimal("0.00")
    current_syp = Decimal("0.00")

    for item in return_items:
        current_usd += (
            item.quantity * item.invoice_item.unit_cost_usd
        )
        current_syp += (
            item.quantity * item.invoice_item.unit_cost_syp
        )

    previous_totals = invoice.returns.filter(
        status="confirmed"
    ).aggregate(
        usd=Sum("total_amount_usd"),
        syp=Sum("total_amount_syp")
    )

    total_usd = (
        previous_usd + current_usd
    ).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    ) - (previous_totals["usd"] or Decimal("0.00"))

    total_syp = (
        previous_syp + current_syp
    ).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    ) - (previous_totals["syp"] or Decimal("0.00"))

    if total_usd < 0 or total_syp < 0:
        raise ValidationError(
            "Invalid cumulative return totals."
        )

    return total_usd, total_syp

@transaction.atomic
def confirm_purchase_return(return_id, cash_box_id=None):
    """
    Confirm a purchase return, deduct stock,
    and receive a supplier refund when necessary.
    """

    zero = Decimal("0.00")

    purchase_return = (
        PurchaseReturn.objects
        .select_for_update()
        .get(pk=return_id)
    )

    if purchase_return.status != "draft":
        raise ValidationError(
            "Only draft purchase returns can be confirmed."
        )

    # Lock original invoice.
    invoice = PurchaseInvoice.objects.select_for_update().get(
        pk=purchase_return.invoice_id
    )

    if not invoice.is_applied:
        raise ValidationError(
            "The original purchase invoice must be applied first."
        )

    return_items = list(
        purchase_return.items.select_related(
            "invoice_item__item"
        )
    )

    if not return_items:
        raise ValidationError(
            "Cannot confirm an empty purchase return."
        )

    # Validate return quantities.
    validate_return_items(
        invoice,
        return_items,
        "purchase",
    )

    total_usd, total_syp = calculate_purchase_return_totals(
        invoice,
        return_items
    )

    # Current invoice financial balance.
    balance = get_purchase_invoice_balance(invoice)

    total_paid = balance["total_paid"]
    previous_returns = balance["total_returned"]
    previous_refunds = balance["total_refunded"]

    total_returns_after = previous_returns + total_usd

    net_total = (
        invoice.total_amount_usd - total_returns_after
    )

    if net_total < zero:
        raise ValidationError(
            "Total returns cannot exceed the invoice total."
        )

    # Existing refund entitlement before this return.
    previous_refundable = balance["refundable"]

    # Refund entitlement after the new return.
    refundable_after = max(
        zero,
        total_paid - previous_refunds - net_total
    )

    # Refund only the amount generated by this return.
    refund_amount = max(
        zero,
        refundable_after - previous_refundable
    )

    selected_cash_box = None

    # Validate cash box before modifying inventory.
    if refund_amount > zero:

        if cash_box_id is None:
            raise ValidationError(
                "Cash box is required for this refund."
            )

        selected_cash_box = (
            CashBox.objects.select_for_update()
            .filter(
                pk=cash_box_id,
                branch_id=invoice.branch_id,
                box_type="cash",
            )
            .first()
        )

        if selected_cash_box is None:
            raise ValidationError(
                "Invalid cash box for this invoice branch."
            )

    # Deduct returned products from inventory.
    for return_item in return_items:

        item = return_item.invoice_item.item

        if item.item_type == "service":
            continue

        old_quantity = get_latest_quantity(
            warehouse_id=invoice.warehouse_id,
            item_id=item.id,
        )

        if old_quantity < return_item.quantity:
            raise ValidationError(
                f"Not enough stock for {item.display_name}. "
                f"Available: {old_quantity}"
            )

        Inventory.objects.create(
            warehouse_id=invoice.warehouse_id,
            item=item,
            quantity=old_quantity - return_item.quantity,
            operation_type="purchase_return",
        )

    # Confirm purchase return.
    purchase_return.total_amount_usd = total_usd
    purchase_return.total_amount_syp = total_syp
    purchase_return.status = "confirmed"
    purchase_return.confirmed_at = timezone.now()

    purchase_return.save(
        update_fields=[
            "total_amount_usd",
            "total_amount_syp",
            "status",
            "confirmed_at",
        ]
    )

    # Record supplier cash refund.
    if refund_amount > zero:

        cash_transaction = CashBoxTransaction.objects.create(
            cash_box=selected_cash_box,
            transaction_type="in",
            amount=refund_amount,
            description=(
                f"Purchase return refund #{purchase_return.id} "
                f"for invoice #{invoice.id}"
            ),
        )

        PurchaseReturnRefund.objects.create(
            purchase_return=purchase_return,
            cash_box=selected_cash_box,
            amount=refund_amount,
            cash_transaction=cash_transaction,
        )

    # Net payments after refunds.
    net_paid = total_paid - (
        previous_refunds + refund_amount
    )

    # Update invoice status.
    if net_paid >= net_total:
        invoice.status = "paid"

    elif net_paid > zero:
        invoice.status = "partial"

    else:
        invoice.status = "unpaid"

    invoice.save(update_fields=["status"])

    return purchase_return