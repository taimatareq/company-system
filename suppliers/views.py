from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import PermissionDenied

from .models import Supplier
from .serializers import SupplierSerializer


class SupplierViewSet(viewsets.ModelViewSet):
    serializer_class = SupplierSerializer
    permission_classes = [IsAuthenticated]

    def get_organization(self):
        membership = getattr(
            self.request.user,
            "organization_membership",
            None
        )

        if (
            membership is None
            or not membership.is_active
            or not membership.organization.is_active
        ):
            raise PermissionDenied("No active organization.")

        return membership.organization

    def get_queryset(self):
        return Supplier.objects.filter(
            organization=self.get_organization()
        ).order_by("-id")

    def perform_create(self, serializer):
        serializer.save(
            organization=self.get_organization()
        )

    def perform_update(self, serializer):
        serializer.save(
            organization=self.get_organization()
        )