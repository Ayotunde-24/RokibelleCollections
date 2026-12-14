from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models

from products.models import Product


class StoreContent(models.Model):
    hero_title = models.CharField(max_length=180, default="Find your everyday favorite.")
    hero_subtitle = models.TextField(
        blank=True,
        default="Explore considered pieces in jewelry, beauty, fragrance and more — "
        "chosen to bring a little intention to the everyday.",
    )
    hero_image = models.ImageField(upload_to="store/", blank=True, null=True)
    hero_caption = models.CharField(
        max_length=180,
        blank=True,
        default="Small details. Your kind of style.",
    )
    announcement = models.CharField(
        max_length=200,
        blank=True,
        default="FREE DELIVERY ON ORDERS ABOVE ₦70,000",
    )
    promotional_message = models.CharField(max_length=200, blank=True)
    availability_notice = models.CharField(max_length=200, blank=True)
    contact_phone = models.CharField(max_length=30, blank=True)
    whatsapp_number = models.CharField(max_length=20, blank=True, default="2349160215618")
    contact_email = models.EmailField(blank=True)
    instagram_url = models.URLField(blank=True)
    delivery_information = models.TextField(blank=True)
    free_delivery_threshold = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default="30000.00",
        validators=[MinValueValidator(0)],
    )
    low_stock_threshold = models.PositiveIntegerField(default=5)
    featured_products = models.ManyToManyField(
        Product,
        blank=True,
        related_name="featured_in_store",
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "store content"
        verbose_name_plural = "store content"

    def __str__(self):
        return "Rokibelle store content"


class DeliveryZone(models.Model):
    state = models.CharField(max_length=100, unique=True)
    fee = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )
    is_enabled = models.BooleanField(default=True)

    class Meta:
        ordering = ["state"]

    def clean(self):
        self.state = self.state.strip()
        if not self.state:
            raise ValidationError({"state": "Enter a state or delivery area."})

    def save(self, *args, **kwargs):
        self.state = self.state.strip()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.state
