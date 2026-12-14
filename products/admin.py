from django.contrib import admin
from .models import Category, InventoryMovement, Product


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "category",
        "price",
        "stock",
        "availability",
        "is_published",
        "created_at",
    )
    list_filter = ("category", "availability", "created_at")
    search_fields = ("name", "description")
    prepopulated_fields = {"slug": ("name",)}
    list_editable = ("price", "stock", "availability", "is_published")
    ordering = ("-created_at",)
    fieldsets = (
        (
            "Product Information",
            {
                "fields": (
                    "name",
                    "slug",
                    "description",
                    "category",
                    "subcategory",
                    "image",
                    "local_image_path",
                    "is_published",
                )
            },
        ),
        (
            "Pricing and Inventory",
            {
                "fields": ("price", "stock", "availability")
            },
        ),
    )


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "is_published", "updated_at")
    list_filter = ("is_published",)
    search_fields = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(InventoryMovement)
class InventoryMovementAdmin(admin.ModelAdmin):
    list_display = (
        "product_name",
        "change",
        "reason",
        "order",
        "created_by",
        "created_at",
    )
    list_filter = ("reason", "created_at")
    search_fields = ("product_name", "order__order_number", "note")
    readonly_fields = (
        "product",
        "product_name",
        "change",
        "reason",
        "note",
        "order",
        "created_by",
        "created_at",
    )