from django.core.exceptions import ValidationError
from django.db import models, transaction
from django.utils import timezone
from products.models import InventoryMovement, Product


class Customer(models.Model):
    """Store customer information for orders"""
    
    full_name = models.CharField(max_length=200)
    phone = models.CharField(max_length=20)
    email = models.EmailField()
    
    state = models.CharField(max_length=100)
    city = models.CharField(max_length=100)
    address = models.TextField()
    delivery_note = models.TextField(blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.full_name} ({self.phone})"


class Order(models.Model):
    """Store order information"""
    
    STATUS_CHOICES = [
        ("pending", "Pending confirmation"),
        ("received", "Received"),
        ("confirmed", "Confirmed"),
        ("processing", "Processing"),
        ("shipped", "Shipped"),
        ("delivered", "Delivered"),
        ("completed", "Completed"),
        ("cancelled", "Cancelled"),
    ]
    
    PAYMENT_CHOICES = [
        ("whatsapp", "WhatsApp Order"),
        ("online", "Online Payment"),
    ]
    
    PAYMENT_STATUS_CHOICES = [
        ("pending", "Pending"),
        ("paid", "Paid"),
        ("failed", "Failed"),
        ("refunded", "Refunded"),
    ]

    order_number = models.CharField(max_length=50, unique=True)
    paystack_reference = models.CharField(max_length=100,unique=True,null=True,blank=True,)
    paystack_authorization_url = models.URLField(blank=True,null=True,)
    paystack_refund_reference = models.CharField(max_length=100, blank=True)
    cancellation_reason = models.TextField(blank=True)
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name="orders")
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="received")
    payment_method = models.CharField(max_length=20, choices=PAYMENT_CHOICES)
    payment_status = models.CharField(
        max_length=20,
        choices=PAYMENT_STATUS_CHOICES,
        default="pending",
    )
    paid_at = models.DateTimeField(blank=True, null=True)
    refunded_at = models.DateTimeField(blank=True, null=True)
    inventory_deducted = models.BooleanField(default=False)
    
    subtotal = models.DecimalField(max_digits=10, decimal_places=2)
    delivery = models.DecimalField(max_digits=10, decimal_places=2)
    total = models.DecimalField(max_digits=10, decimal_places=2)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"Order {self.order_number} - {self.customer.full_name}"

    def transition_payment_to(
        self,
        new_status,
        *,
        payment_verified=False,
        refund_verified=False,
    ):
        valid_statuses = {
            choice[0] for choice in self.PAYMENT_STATUS_CHOICES
        }

        if new_status not in valid_statuses:
            raise ValidationError("Select a valid payment status.")

        with transaction.atomic():
            order = Order.objects.select_for_update().get(pk=self.pk)

            current_status = order.payment_status

            # Prevent changes to an already refunded payment.
            if current_status == "refunded" and new_status != "refunded":
                raise ValidationError(
                    "A refunded payment cannot be changed."
                )

            # Online payments must be verified by Paystack.
            if (
                order.payment_method == "online"
                and new_status in {"paid", "failed"}
                and not payment_verified
            ):
                raise ValidationError(
                    "Online payment status must be verified by Paystack."
                )

            # Only verified Paystack refunds can be recorded.
            if new_status == "refunded":
                if order.payment_method != "online":
                    raise ValidationError(
                        "This refund workflow only supports online payments."
                    )

                if current_status != "paid" or not refund_verified:
                    raise ValidationError(
                        "Verify the Paystack refund before marking payment as refunded."
                    )

            # Prevent paid payments from being downgraded.
            if current_status == "paid" and new_status in {
                "pending",
                "failed",
            }:
                raise ValidationError(
                    "A paid order cannot be changed to pending or failed."
                )

            # Only allow sensible payment transitions.
            allowed_transitions = {
                "pending": {"paid", "failed"},
                "failed": {"paid"},
                "paid": {"refunded"},
                "refunded": set(),
            }

            if (
                new_status != current_status
                and new_status not in allowed_transitions[current_status]
            ):
                raise ValidationError(
                    "This payment status transition is not allowed."
                )

            if current_status != new_status:
                update_fields = ["payment_status", "updated_at"]
                order.payment_status = new_status

                if new_status == "paid":
                    order.paid_at = timezone.now()
                    update_fields.append("paid_at")

                elif new_status == "refunded":
                    order.refunded_at = timezone.now()
                    update_fields.append("refunded_at")

                order.save(update_fields=update_fields)

        self.payment_status = order.payment_status
        self.paid_at = order.paid_at
        self.refunded_at = order.refunded_at

    def transition_to(self, new_status, *, user=None, cancellation_reason=None):
        valid_statuses = {choice[0] for choice in self.STATUS_CHOICES}
        if new_status not in valid_statuses:
            raise ValidationError("Select a valid order status.")

        with transaction.atomic():
            order = Order.objects.select_for_update().get(pk=self.pk)

            if order.status == "pending" and new_status not in (
                "pending",
                "confirmed",
                "cancelled",
            ):
                raise ValidationError(
                    "Confirm or cancel a pending order before processing it."
                )
            if order.status == "cancelled" and new_status not in (
                "cancelled",
                "confirmed",
            ):
                raise ValidationError(
                    "A cancelled order must be confirmed again before processing."
                )
            if order.inventory_deducted and new_status == "pending":
                raise ValidationError(
                    "An order with deducted stock cannot be moved back to pending."
                )

            if new_status == "cancelled" and order.payment_status == "paid":
                reason = (cancellation_reason or "").strip()
                if not reason:
                    raise ValidationError(
                        "Enter a cancellation reason for a paid order."
                    )
                order.cancellation_reason = reason

            if new_status == "confirmed" and not order.inventory_deducted:
                order._change_product_stock(deduct=True, user=user)
                order.inventory_deducted = True
            elif new_status == "cancelled" and order.inventory_deducted:
                order._change_product_stock(deduct=False, user=user)
                order.inventory_deducted = False

            order.status = new_status
            order.save(
                update_fields=[
                    "status",
                    "inventory_deducted",
                    "cancellation_reason",
                    "updated_at",
                ]
            )

        self.status = order.status
        self.inventory_deducted = order.inventory_deducted

    def _change_product_stock(self, *, deduct, user=None):
        items = list(self.items.all())
        quantities = {}
        for item in items:
            if item.product_id is None:
                if deduct:
                    raise ValidationError(
                        f"{item.product_name} is no longer available to confirm."
                    )
                continue
            quantities[item.product_id] = (
                quantities.get(item.product_id, 0) + item.quantity
            )

        products = {
            product.pk: product
            for product in Product.objects.select_for_update()
            .filter(pk__in=quantities)
            .order_by("pk")
        }

        if deduct:
            for product_id, quantity in quantities.items():
                product = products.get(product_id)
                if product is None or quantity > product.stock:
                    available = product.stock if product is not None else 0
                    name = product.name if product is not None else "A product"
                    raise ValidationError(
                        f"Only {available} unit(s) of {name} are available."
                    )

        for product_id, quantity in quantities.items():
            product = products.get(product_id)
            if product is None:
                continue
            if deduct:
                product.stock -= quantity
            else:
                product.stock += quantity
            product.save(update_fields=["stock"])
            InventoryMovement.objects.create(
                product=product,
                product_name=product.name,
                change=-quantity if deduct else quantity,
                reason="order" if deduct else "cancellation",
                order=self,
                created_by=user,
            )
    
    class Meta:
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        if self._state.adding:
            if self.payment_status != "pending":
                raise ValidationError(
                    "New orders must start with a pending payment status."
                )
        super().save(*args, **kwargs)


class OrderItem(models.Model):
    """Store individual items within an order"""
    
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True, blank=True)
    
    product_name = models.CharField(max_length=200)  # Store name in case product is deleted
    category = models.CharField(max_length=50)
    
    price = models.DecimalField(max_digits=10, decimal_places=2)  # Price at time of purchase
    quantity = models.PositiveIntegerField()
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    def get_total(self):
        return self.price * self.quantity
    
    def __str__(self):
        return f"{self.product_name} x{self.quantity} in Order {self.order.order_number}"
