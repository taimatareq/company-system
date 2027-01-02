from decimal import Decimal, ROUND_HALF_UP, InvalidOperation
from rest_framework import serializers
from django.db.models import Sum
from django.db import transaction
from cashboxes.models import CashBoxTransaction
from .models import (
    PurchaseInvoice,
    PurchaseInvoiceItem,
    PurchasePayment,
)
from .services import get_purchase_invoice_balance
class RoundedDecimalField(serializers.DecimalField):
    def validate_precision(self, value):
        try:
            value = value.quantize(
                Decimal("0.0001"),
                rounding=ROUND_HALF_UP
            )
        except InvalidOperation:
            raise serializers.ValidationError(
                "Invalid decimal value or number is too large."
            )

        return super().validate_precision(value)
class PurchaseInvoiceItemInputSerializer(serializers.Serializer):
    item = serializers.IntegerField()
    quantity = serializers.DecimalField(max_digits=10, decimal_places=2)
    unit_cost_usd = RoundedDecimalField(max_digits=20, decimal_places=4)
    # Accepted for backward compatibility but ignored: the service
    # derives the SYP cost from the USD cost and the invoice rate.
    unit_cost_syp = RoundedDecimalField(
        max_digits=20,
        decimal_places=4,
        required=False,
        allow_null=True,
    )

    def validate_unit_cost_usd(self, value):
        # Owner decision 2026-12-21: a zero purchase cost is not accepted.
        if value <= 0:
            raise serializers.ValidationError(
                "USD unit cost must be greater than zero."
            )
        return value

    def validate_quantity(self, value):
        if value <= 0:
            raise serializers.ValidationError(
                "Purchase quantity must be greater than zero."
            )

        if value != value.to_integral_value():
            raise serializers.ValidationError(
                "Purchase quantity must be a whole number."
            )

        return value


class PurchaseInvoiceCreateSerializer(serializers.Serializer):
    branch = serializers.IntegerField()
    warehouse = serializers.IntegerField()
    supplier = serializers.IntegerField()
    cash_box = serializers.IntegerField(
        required=False,
        allow_null=True,
        min_value=1
    )
    invoice_date = serializers.DateTimeField()
    payment_type = serializers.ChoiceField(choices=["cash", "credit"])
    due_date = serializers.DateField(required=False, allow_null=True)
    status = serializers.ChoiceField(
        choices=["unpaid", "partial", "paid"],
        default="unpaid"
    )
    exchange_rate = serializers.IntegerField(required=False, allow_null=True)
    items = PurchaseInvoiceItemInputSerializer(many=True, allow_empty=False)

    def validate(self, data):
        payment_type = data.get("payment_type")

        if payment_type == "credit" and not data.get("due_date"):
            raise serializers.ValidationError({
                "due_date": "Due date is required for credit invoices."
            })

        if payment_type == "cash" and not data.get("cash_box"):
            raise serializers.ValidationError({
                "cash_box": "Cash box is required for cash invoices."
            })

        if payment_type == "credit":
            data["cash_box"] = None

        return data


class PurchaseInvoiceItemSerializer(serializers.ModelSerializer):
    item_name = serializers.CharField(
        source="item.display_name",
        read_only=True
    )

    returned_quantity = serializers.SerializerMethodField()
    available_return_quantity = serializers.SerializerMethodField()

    class Meta:
        model = PurchaseInvoiceItem
        fields = "__all__"

    def get_returned_quantity(self, obj):
        from returns.models import PurchaseReturnItem

        returned = PurchaseReturnItem.objects.filter(
            invoice_item=obj,
            purchase_return__status="confirmed"
        ).aggregate(
            total=Sum("quantity")
        )["total"]

        return returned or Decimal("0")

    def get_available_return_quantity(self, obj):
        returned = self.get_returned_quantity(obj)
        available = obj.quantity - returned

        return max(Decimal("0"), available)

    def validate_quantity(self, value):
        if value <= 0:
            raise serializers.ValidationError(
                "Purchase quantity must be greater than zero."
            )

        if value != value.to_integral_value():
            raise serializers.ValidationError(
                "Purchase quantity must be a whole number."
            )

        return value


class PurchaseInvoiceSerializer(serializers.ModelSerializer):
    supplier_name = serializers.CharField(
        source="supplier.name",
        read_only=True
    )

    warehouse_name = serializers.CharField(
        source="warehouse.name",
        read_only=True
    )

    branch_name = serializers.CharField(
        source="branch.name",
        read_only=True
    )

    total_paid = serializers.SerializerMethodField()
    remaining = serializers.SerializerMethodField()

    items = PurchaseInvoiceItemSerializer(
        many=True,
        read_only=True
    )

    class Meta:
        model = PurchaseInvoice
        fields = "__all__"

    def get_total_paid(self, obj):
        if obj.payment_type == "cash":
            return obj.total_amount_usd

        return (
            obj.payments.aggregate(
                total=Sum("amount")
            )["total"]
            or 0
        )

    def get_remaining(self, obj):
        if obj.payment_type == "cash":
            return 0

        paid = self.get_total_paid(obj)
        remaining = obj.total_amount_usd - paid

        return max(remaining, 0)


class PurchasePaymentSerializer(serializers.ModelSerializer):
    invoice_number = serializers.SerializerMethodField()

    supplier = serializers.IntegerField(
        source="invoice.supplier.id",
        read_only=True
    )

    supplier_name = serializers.CharField(
        source="invoice.supplier.name",
        read_only=True
    )

    invoice_total = serializers.DecimalField(
        source="invoice.total_amount_usd",
        max_digits=18,
        decimal_places=2,
        read_only=True
    )

    class Meta:
        model = PurchasePayment
        fields = "__all__"

        extra_kwargs = {
            "cash_box": {
                "required": True,
                "allow_null": False,
            }
        }

    def get_invoice_number(self, obj):
        return f"PI{str(obj.invoice.id).zfill(5)}"

    def get_organization(self):
        request = self.context.get("request")

        membership = getattr(
            request.user,
            "organization_membership",
            None
        ) if request else None

        if (
            membership is None
            or not membership.is_active
            or not membership.organization.is_active
        ):
            raise serializers.ValidationError(
                "No active organization."
            )

        return membership.organization

    def get_invoice_balance(self, invoice):
        balance = get_purchase_invoice_balance(invoice)

        return (
            balance["net_total"],
            balance["net_paid"],
            balance["remaining"],
        )
    def validate_payment(self, invoice, cash_box, amount):
        organization = self.get_organization()

        if invoice.branch.organization_id != organization.id:
            raise serializers.ValidationError({
                "invoice": "Invoice does not belong to your organization."
            })

        if not invoice.is_applied:
            raise serializers.ValidationError({
                "invoice": "Invoice is not applied."
            })

        if invoice.payment_type != "credit":
            raise serializers.ValidationError({
                "invoice": "Manual payments are only allowed for credit invoices."
            })

        if cash_box.branch.organization_id != organization.id:
            raise serializers.ValidationError({
                "cash_box": "Cash box does not belong to your organization."
            })

        if cash_box.box_type != "cash":
            raise serializers.ValidationError({
                "cash_box": "Selected cash box must be a cash box."
            })

        if cash_box.branch_id != invoice.branch_id:
            raise serializers.ValidationError({
                "cash_box": "Cash box must belong to the invoice branch."
            })

        if amount <= 0:
            raise serializers.ValidationError({
                "amount": "Payment amount must be greater than zero."
            })

        net_total, net_paid, remaining = (
            self.get_invoice_balance(invoice)
        )

        if remaining <= 0:
            raise serializers.ValidationError({
                "invoice": "Invoice is already fully paid."
            })

        if amount > remaining:
            raise serializers.ValidationError({
                "amount": (
                    f"Payment cannot exceed remaining amount: "
                    f"{remaining}"
                )
            })

        return net_total, net_paid

    def validate(self, data):
        self.validate_payment(
            invoice=data["invoice"],
            cash_box=data["cash_box"],
            amount=data["amount"]
        )

        return data

    @transaction.atomic
    def create(self, validated_data):
        invoice = PurchaseInvoice.objects.select_for_update().get(
            pk=validated_data["invoice"].pk
        )

        cash_box = validated_data["cash_box"]
        amount = validated_data["amount"]

        net_total, net_paid = self.validate_payment(
            invoice=invoice,
            cash_box=cash_box,
            amount=amount
        )

        validated_data["invoice"] = invoice

        payment = PurchasePayment.objects.create(
            **validated_data
        )

        new_total_paid = net_paid + amount

        if new_total_paid < net_total:
            invoice.status = "partial"
        else:
            invoice.status = "paid"

        invoice.save(update_fields=["status"])

        CashBoxTransaction.objects.create(
            cash_box=cash_box,
            transaction_type="out",
            amount=amount,
            description=f"purchase_payment:{payment.id}:{invoice.id}"
        )

        return payment