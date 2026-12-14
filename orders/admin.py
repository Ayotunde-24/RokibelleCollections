from django.contrib import admin
from django.contrib import messages
from django.core.exceptions import ValidationError
from .models import Customer, Order, OrderItem


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 1
    readonly_fields = ("created_at",)
    fields = ("product_name", "category", "quantity", "price", "created_at")


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ("full_name", "phone", "email", "state", "city")
    list_filter = ("state", "created_at")
    search_fields = ("full_name", "phone", "email")
    readonly_fields = ("created_at", "updated_at")


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        "order_number",
        "paystack_reference",
        "customer",
        "status",
        "payment_method",
        "payment_status",
        "total",
        "created_at",
    )
    list_filter = ("status", "payment_method", "payment_status", "created_at")
    search_fields = (
        "order_number",
        "paystack_reference",
        "customer__full_name",
        "customer__phone",
    )
    readonly_fields = (
        "order_number",
        "paystack_reference",
        "paystack_authorization_url",
        "paystack_refund_reference",
        "cancellation_reason",
        "inventory_deducted",
        "created_at",
        "updated_at",
        "paid_at",
        "refunded_at",
    )
    inlines = [OrderItemInline]
    fieldsets = (
        ("Order Info", {
            "fields": (
                "order_number",
                "customer",
                "status",
                "payment_method",
                "payment_status",
                "paystack_reference",
                "paystack_authorization_url",
                "paystack_refund_reference",
                "cancellation_reason",
                "paid_at",
                "refunded_at",
                "inventory_deducted",
                "created_at",
                "updated_at",
            )
        }),
        ("Totals", {
            "fields": ("subtotal", "delivery", "total")
        }),
    )

    def save_model(self, request, obj, form, change):
        requested_status = obj.status
        requested_payment_status = obj.payment_status
        if change:
            previous_order = Order.objects.only("status", "payment_status").get(pk=obj.pk)
            status_changed = "status" in form.changed_data
            payment_changed = "payment_status" in form.changed_data
            if status_changed:
                obj.status = previous_order.status
            if payment_changed:
                obj.payment_status = previous_order.payment_status
            if status_changed or payment_changed:
                super().save_model(request, obj, form, change)
                if status_changed:
                    try:
                        obj.transition_to(requested_status, user=request.user)
                    except ValidationError as error:
                        messages.error(request, " ".join(error.messages))
                if payment_changed:
                    try:
                        obj.transition_payment_to(requested_payment_status)
                    except ValidationError as error:
                        messages.error(request, " ".join(error.messages))
                return

        super().save_model(request, obj, form, change)


@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ("product_name", "order", "quantity", "price", "get_total")
    list_filter = ("category", "created_at")
    search_fields = ("product_name", "order__order_number")
    readonly_fields = ("created_at", "get_total")
