from django.conf import settings
from django.db import models

# Create your models here.


class Category(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(max_length=50, unique=True)
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to="categories/", blank=True, null=True)
    is_published = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "categories"

    def __str__(self):
        return self.name


class Product(models.Model):
    CATEGORY_CHOICES = [
        ("jewelry", "Jewelry"),
        ("beauty", "Beauty"),
        ("fragrance", "Fragrance"),
        ("watches", "Watches"),
        ("gifts", "Gifts"),
        ("accessories", "Accessories"),
        ("other", "Other products"),
    ]

    AVAILABLE_CHOICES = [
        ("ready_stock", "Ready Stock"),
        ("pre_order", "Pre Order"),
        ("unavailable", "Unavailable"),
        ("confirma_availability", "Confirm Availability"),
    ]

    name = models.CharField(max_length=200)
    slug = models.SlugField(unique=True)
    description = models.TextField(blank=True)
    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        blank=True,
        null=True,
    )

    category = models.CharField(max_length=50)
    subcategory = models.CharField(max_length=100, blank=True)

    image = models.ImageField(
        upload_to="products/",
        blank=True,
        null=True
    )
    local_image_path = models.CharField(max_length=500, blank=True)

    stock = models.PositiveIntegerField(default=0)
    is_published = models.BooleanField(default=True)
    availability = models.CharField(
        max_length=50,
        choices=AVAILABLE_CHOICES,
        default="ready_stock"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name


class InventoryMovement(models.Model):
    REASON_CHOICES = [
        ("order", "Order confirmed"),
        ("cancellation", "Order cancelled"),
        ("adjustment", "Manual adjustment"),
    ]

    product = models.ForeignKey(
        Product,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="inventory_movements",
    )
    product_name = models.CharField(max_length=200)
    change = models.IntegerField()
    reason = models.CharField(max_length=20, choices=REASON_CHOICES)
    note = models.CharField(max_length=500, blank=True)
    order = models.ForeignKey(
        "orders.Order",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="inventory_movements",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-pk"]

    def __str__(self):
        return f"{self.product_name}: {self.change:+d}"
