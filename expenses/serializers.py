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

    def create(self, validated_data):
        validated_data["currency"] = "USD"
        return super().create(validated_data)
    def validate_currency(self, value):
        if self.instance is None:
            if value != "USD":
                raise serializers.ValidationError(
                    "Expenses must be in USD only."
                )
        elif value != self.instance.currency:
            raise serializers.ValidationError(
                "Expense currency cannot be changed."
            )

        return value
    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError(
                "Amount must be greater than zero."
            )
        return value

    def update(self, instance, validated_data):
        for field in (
            "amount",
            "cash_box",
            "branch",
            "currency",
            "expense_date"
        ):
            validated_data.pop(field, None)

        return super().update(instance, validated_data)


class ExpenseCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = ExpenseCategory
        fields = "__all__"