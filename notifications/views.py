from django.db.models import F
from django.utils import timezone
from rest_framework.decorators import api_view
from rest_framework.response import Response

from inventory.models import Inventory
from purchases.models import PurchaseInvoice
from purchases.services import get_purchase_invoice_balance
from sales.models import SalesInvoice
from sales.services import get_sales_invoice_balance


ALERT_DUE_STATUSES = ("overdue", "due_today", "due_soon")


def get_due_status(due_date, today):
    if not due_date:
        return "no_due_date", None

    days = (due_date - today).days

    if days < 0:
        return "overdue", -days

    if days == 0:
        return "due_today", 0

    if days <= 7:
        return "due_soon", days

    return "upcoming", days


@api_view(["GET"])
def notifications_summary(request):
    today = timezone.localdate()

    # Customer debts: net remaining after confirmed returns, payments
    # and refunds (see get_sales_invoice_balance).
    customer_debts = 0
    customer_debt_items = []

    sales_invoices = (
        SalesInvoice.objects.filter(is_applied=True)
        .select_related("customer")
        .order_by(F("due_date").asc(nulls_last=True), "id")
    )

    for invoice in sales_invoices:
        # Legacy cash invoices may have no payment rows; their "paid"
        # status keeps them out of the debt count.
        if invoice.status == "paid":
            continue

        balance = get_sales_invoice_balance(invoice)
        remaining = balance["remaining"]

        if remaining <= 0:
            continue

        customer_debts += 1

        due_status, days_difference = get_due_status(invoice.due_date, today)

        if due_status in ALERT_DUE_STATUSES:
            customer_debt_items.append({
                "invoice_id": invoice.id,
                "invoice_number": f"SI-{invoice.id:04d}",
                "customer": invoice.customer.name,
                "status": invoice.status,
                "due_date": invoice.due_date,
                "total": invoice.total_amount_usd,
                "paid": balance["net_paid"],
                "remaining": remaining,
                "due_status": due_status,
                "days_difference": days_difference,
            })

    # Supplier debts: net remaining after confirmed purchase returns,
    # payments and supplier refunds (see get_purchase_invoice_balance).
    supplier_debts = 0

    for invoice in PurchaseInvoice.objects.filter(is_applied=True):
        if get_purchase_invoice_balance(invoice)["remaining"] > 0:
            supplier_debts += 1

    # Out of stock: latest cumulative snapshot per warehouse/item <= 0.
    out_of_stock = 0
    latest_records = {}

    for record in Inventory.objects.all().order_by(
        "warehouse_id", "item_id", "-operation_date", "-id"
    ):
        key = (record.warehouse_id, record.item_id)

        if key not in latest_records:
            latest_records[key] = record

    for record in latest_records.values():
        if record.quantity <= 0:
            out_of_stock += 1

    total = customer_debts + supplier_debts + out_of_stock

    return Response({
        "total": total,
        "customer_debts": customer_debts,
        "supplier_debts": supplier_debts,
        "out_of_stock": out_of_stock,
        "customer_debt_items": customer_debt_items,
        "customer_alerts": len(customer_debt_items),
    })
