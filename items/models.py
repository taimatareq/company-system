from django.db import models
from organizations.models import Organization


def item_display_name(name, name_en=None):
    """
    Item names are shown with both languages (owner decision 2026-12-29):
    "Arabic - English", or just the Arabic name when there is no English one.
    """
    name = (name or "").strip()
    name_en = (name_en or "").strip()

    if name_en and name_en != name:
        return f"{name} - {name_en}"

    return name

class Item(models.Model):
    ITEM_TYPES = [
    ("product", "Product"),
    ("service", "Service"),
    ]

    item_type = models.CharField(
        max_length=20,
        choices=ITEM_TYPES,
        default="product"
    )
    # Arabic name (required). Existing names are treated as Arabic.
    name = models.CharField(max_length=100)
    # English name (optional, 2026-12-29).
    name_en = models.CharField(max_length=100, blank=True, default="")
    organization = models.ForeignKey(
        Organization,
        on_delete=models.PROTECT,
        related_name="items",
    )
    code = models.CharField(
     max_length=50
    )

    barcode = models.CharField(
        max_length=100,
        null=True,
        blank=True
    )

    retail_price = models.DecimalField(max_digits=10, decimal_places=2)

    retail_tax_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0)

    wholesale_price = models.DecimalField(max_digits=10, decimal_places=2)

    wholesale_tax_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0)

    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "code"],
                name="unique_item_code_per_organization",
            ),
            models.UniqueConstraint(
                fields=["organization", "barcode"],
                name="unique_item_barcode_per_organization",
            ),
        ]
    @property
    def display_name(self):
        return item_display_name(self.name, self.name_en)

    def __str__(self):

        return self.display_name
 