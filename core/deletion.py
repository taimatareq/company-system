"""Refuse deleting master data that other records still point to.

Several foreign keys cascade (e.g. SalesInvoice.customer, CashBoxTransaction
.cash_box), so a plain delete would silently remove financial history.
"""
from rest_framework.exceptions import ValidationError


def has_related_records(instance):
    return any(
        relation.related_model.objects.filter(
            **{relation.field.name: instance}
        ).exists()
        for relation in instance._meta.related_objects
    )


class ProtectedDeleteMixin:
    """ModelViewSet mixin: DELETE returns 400 while related records exist."""

    protected_delete_message = "Record has related records and cannot be deleted."

    def perform_destroy(self, instance):
        if has_related_records(instance):
            raise ValidationError({"detail": self.protected_delete_message})
        instance.delete()
