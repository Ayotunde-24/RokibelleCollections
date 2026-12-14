from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils.text import slugify

from orders.models import Customer, Order
from products.models import Category, Product

from .models import DeliveryZone, StoreContent


class StaffAuthenticationForm(AuthenticationForm):
    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if not user.is_staff:
            raise ValidationError("This account cannot access store management.")


class CategoryForm(forms.ModelForm):
    slug = forms.SlugField(required=False, help_text="Generated from the category name if left blank.")

    class Meta:
        model = Category
        fields = ("name", "slug", "description", "image", "is_published")

    def clean_slug(self):
        slug = (
            self.cleaned_data.get("slug")
            or (self.instance.slug if self.instance.pk else "")
            or slugify(self.cleaned_data["name"])
        )
        if not slug:
            raise forms.ValidationError("Enter a category name that can form a URL slug.")
        if Category.objects.filter(slug=slug).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("A category with this URL slug already exists.")
        return slug

    def save(self, commit=True):
        if not commit:
            return super().save(commit=False)
        with transaction.atomic():
            old_slug = self.instance.slug if self.instance.pk else None
            category = super().save(commit=True)
            if old_slug and old_slug != category.slug:
                Product.objects.filter(category=old_slug).update(category=category.slug)
        return category


class ProductForm(forms.ModelForm):
    category = forms.ChoiceField()

    class Meta:
        model = Product
        fields = (
            "name",
            "slug",
            "description",
            "category",
            "subcategory",
            "price",
            "stock",
            "availability",
            "image",
            "is_published",
        )
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["category"].choices = [("", "Choose a category")] + [
            (category.slug, category.name)
            for category in Category.objects.order_by("name")
        ]
        self.fields["slug"].required = False

    def clean_slug(self):
        return self.cleaned_data.get("slug") or slugify(self.cleaned_data["name"])


class CustomerForm(forms.ModelForm):
    class Meta:
        model = Customer
        fields = (
            "full_name",
            "phone",
            "email",
            "state",
            "city",
            "address",
            "delivery_note",
        )


class OrderPaymentForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ("payment_status",)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        if self.instance.payment_method == "online":
            self.fields["payment_status"].disabled = True
            self.fields["payment_status"].help_text = (
                "Online payment status is controlled by Paystack verification."
            )
        else:
            self.fields["payment_status"].choices = [
                choice
                for choice in Order.PAYMENT_STATUS_CHOICES
                if choice[0] != "refunded"
            ]


class StockAdjustmentForm(forms.Form):
    new_stock = forms.IntegerField(min_value=0, label="New stock quantity")
    note = forms.CharField(
        max_length=500,
        required=True,
        widget=forms.Textarea(attrs={"rows": 2}),
        label="Reason for adjustment",
    )


class StockChangeForm(forms.Form):
    DIRECTION_CHOICES = (
        ("add", "Add stock"),
        ("remove", "Remove stock"),
    )

    direction = forms.ChoiceField(choices=DIRECTION_CHOICES, label="Action")
    quantity = forms.IntegerField(min_value=1, label="Quantity")
    note = forms.CharField(
        max_length=500,
        required=True,
        widget=forms.Textarea(attrs={"rows": 2}),
        label="Reason for adjustment",
    )


class DeliveryZoneForm(forms.ModelForm):
    class Meta:
        model = DeliveryZone
        fields = ("state", "fee", "is_enabled")

    def clean_state(self):
        state = self.cleaned_data["state"].strip()
        if (
            DeliveryZone.objects.filter(state__iexact=state)
            .exclude(pk=self.instance.pk)
            .exists()
        ):
            raise forms.ValidationError("A delivery area with this name already exists.")
        return state


class FreeDeliveryForm(forms.Form):
    free_delivery_threshold = forms.DecimalField(
        min_value=0,
        max_digits=10,
        decimal_places=2,
        label="Free delivery from (₦)",
    )


class StoreContentForm(forms.ModelForm):
    class Meta:
        model = StoreContent
        fields = (
            "hero_title",
            "hero_subtitle",
            "hero_image",
            "hero_caption",
            "announcement",
            "promotional_message",
            "availability_notice",
            "contact_phone",
            "whatsapp_number",
            "contact_email",
            "instagram_url",
            "delivery_information",
            "free_delivery_threshold",
            "low_stock_threshold",
            "featured_products",
        )
        widgets = {
            "hero_subtitle": forms.Textarea(attrs={"rows": 3}),
            "delivery_information": forms.Textarea(attrs={"rows": 4}),
            "featured_products": forms.CheckboxSelectMultiple(),
        }

    def clean_whatsapp_number(self):
        number = self.cleaned_data["whatsapp_number"]
        if number and not number.isdigit():
            raise forms.ValidationError(
                "Enter the WhatsApp number with country code using digits only."
            )
        if number and not 8 <= len(number) <= 20:
            raise forms.ValidationError("WhatsApp number must contain 8 to 20 digits.")
        return number


User = get_user_model()


class StaffCreateForm(UserCreationForm):
    email = forms.EmailField(required=True)
    first_name = forms.CharField(max_length=150, required=False)
    last_name = forms.CharField(max_length=150, required=False)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email", "first_name", "last_name")

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        user.first_name = self.cleaned_data["first_name"]
        user.last_name = self.cleaned_data["last_name"]
        user.is_staff = True
        if commit:
            user.save()
        return user
