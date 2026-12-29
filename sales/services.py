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

CENT = Decimal("0.01")


def calculate_invoice_discount(subtotal_usd, discount_type, discount_value, rate):
    """
    Invoice-level discount (owner decision 2026-12-22).

    subtotal_usd is the rounded sum of the lines. Returns the discount in USD
    and SYP, both rounded once to 2 places (ROUND_HALF_UP). A percent discount
    is taken from the USD subtotal; the SYP discount is always the USD discount
    times the invoice rate, like the line prices.
    """
    from decimal import ROUND_HALF_UP

    zero = Decimal("0.00")

    if discount_type in (None, "", "none"):
        return zero, zero

    value = Decimal(str(discount_value))

    if discount_type == "percent":
        discount_usd = (subtotal_usd * value / Decimal("100")).quantize(
            CENT, rounding=ROUND_HALF_UP
        )
    else:
        discount_usd = value.quantize(CENT, rounding=ROUND_HALF_UP)

    discount_syp = (discount_usd * Decimal(str(rate))).quantize(
        CENT, rounding=ROUND_HALF_UP
    )

    return discount_usd, discount_syp


def apply_invoice_discount(invoice, cumulative_gross, currency):
    """
    Share of the invoice discount for returns.

    cumulative_gross is the rounded value (2 places) of all returned lines so
    far, at the original prices. The result is the amount the customer is
    owed back in total, so that returning everything gives exactly the
    invoice total. Invoices without a discount are returned unchanged.
    """
    from decimal import ROUND_HALF_UP

    if currency == "usd":
        subtotal = invoice.subtotal_usd
        total = invoice.total_amount_usd
        discount = invoice.discount_amount_usd
    else:
        subtotal = invoice.subtotal_syp
        total = invoice.total_amount_syp
        discount = invoice.discount_amount_syp

    if not discount or discount <= 0 or not subtotal or subtotal <= 0:
        return cumulative_gross

    return (cumulative_gross * total / subtotal).quantize(
        CENT, rounding=ROUND_HALF_UP
    )
