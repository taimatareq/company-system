from decimal import Decimal
from django.db.models import Sum


def get_sales_invoice_balance(invoice):
    from returns.models import SalesReturnRefund

    zero = Decimal("0.00")

    gross_total = invoice.total_amount_usd

    total_paid = (
        invoice.payments.aggregate(
            total=Sum("amount")
        )["total"] or zero
    )

    total_returned = (
        invoice.returns.filter(
            status="confirmed"
        ).aggregate(
            total=Sum("total_amount_usd")
        )["total"] or zero
    )

    total_refunded = (
        SalesReturnRefund.objects.filter(
            sales_return__invoice=invoice,
            sales_return__status="confirmed"
        ).aggregate(
            total=Sum("amount")
        )["total"] or zero
    )

    net_total = gross_total - total_returned
    net_paid = total_paid - total_refunded

    remaining = max(zero, net_total - net_paid)
    refundable = max(zero, net_paid - net_total)

    return {
        "gross_total": gross_total,
        "total_paid": total_paid,
        "total_returned": total_returned,
        "total_refunded": total_refunded,
        "net_total": net_total,
        "net_paid": net_paid,
        "remaining": remaining,
        "refundable": refundable
    }