from rest_framework import serializers
from .models import Damage, DamageItem


class DamageItemInputSerializer(serializers.Serializer):
    item = serializers.IntegerField()
    quantity = serializers.DecimalField(max_digits=10, decimal_places=2)

    def validate_quantity(self, value):
        # Owner decision 2026-12-21: whole quantities only, like sales,
        # purchases and transfers. Existing damage records are unchanged.
        if value <= 0:
            raise serializers.ValidationError(
                "Damage quantity must be greater than zero."
            )
        if value != value.to_integral_value():
            raise serializers.ValidationError(
                "Damage quantity must be a whole number."
            )
        return value


class DamageCreateSerializer(serializers.Serializer):
    warehouse = serializers.IntegerField()
    damage_date = serializers.DateTimeField()
    notes = serializers.CharField(
        required=False,
        max_length=255,
        allow_blank=True,
        allow_null=True
    )
    items = DamageItemInputSerializer(
        many=True,
        allow_empty=False
    )


class DamageItemListSerializer(serializers.ModelSerializer):
    item_name = serializers.CharField(source="item.display_name", read_only=True)

    class Meta:
        model = DamageItem
        fields = [
            "id",
            "item",
            "item_name",
            "quantity",
        ]


class DamageListSerializer(serializers.ModelSerializer):
    warehouse_name = serializers.CharField(
        source="warehouse.name",
        read_only=True
    )
    created_by_name = serializers.CharField(
        source="created_by.username",
        read_only=True
    )
    items = DamageItemListSerializer(many=True, read_only=True)

    class Meta:
        model = Damage
        fields = [
            "id",
            "warehouse",
            "warehouse_name",
            "damage_date",
            "notes",
            "created_by",
            "created_by_name",
            "is_applied",
            "items",
        ]