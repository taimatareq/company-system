from rest_framework import serializers
from .models import Expense, ExpenseCategory


class ExpenseSerializer(serializers.ModelSerializer):
    branch_name = serializers.CharField(
        source="branch.name",
        read_only=True
    )

    cash_box_name = serializers.CharField(
        source="cash_box.name",
        read_only=True
    )

    category_name = serializers.CharField(
        source="category.name",
        read_only=True
    )

    created_by_name = serializers.CharField(
        source="created_by.username",
        read_only=True
    )

    class Meta:
        model = Expense
        fields = "__all__"
        read_only_fields = ["created_by"]

    def validate_currency(self, value):
        if value != "USD":
            raise serializers.ValidationError(
                "Expenses must be in USD only."
            )
        return value

    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("Amount must be greater than zero.")
        return value

    def update(self, instance, validated_data):
        for field in ("amount", "cash_box", "branch", "currency"):
            validated_data.pop(field, None)
        return super().update(instance, validated_data)


class ExpenseCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = ExpenseCategory
        fields = "__all__"