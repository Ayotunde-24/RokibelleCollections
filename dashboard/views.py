from datetime import timedelta
from functools import wraps
import logging

from django.contrib import messages
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, DecimalField, ExpressionWrapper, F, Q, Sum
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST
import requests

from orders.models import Customer, Order, OrderItem
from products.models import Category, InventoryMovement, Product

logger = logging.getLogger(__name__)

from .forms import (
    CategoryForm,
    CustomerForm,
    DeliveryZoneForm,
    FreeDeliveryForm,
    OrderPaymentForm,
    ProductForm,
    StockChangeForm,
    StaffCreateForm,
    StockAdjustmentForm,
    StoreContentForm,
)
from .models import DeliveryZone, StoreContent


def staff_required(view):
    @login_required(login_url="dashboard:login")
    @wraps(view)
    def wrapped(request, *args, **kwargs):
        if not request.user.is_staff:
            raise PermissionDenied
        return view(request, *args, **kwargs)

    return wrapped


def get_store_content():
    content, _ = StoreContent.objects.get_or_create(pk=1)
    return content


@staff_required
def home(request):
    content = get_store_content()
    accepted_orders = Order.objects.exclude(status__in=("pending", "cancelled"))
    context = {
        "product_count": Product.objects.count(),
        "order_count": Order.objects.count(),
        "pending_orders": Order.objects.filter(status="pending").count(),
        "customer_count": Customer.objects.count(),
        "low_stock_count": Product.objects.filter(
            stock__gt=0,
            stock__lte=content.low_stock_threshold,
            is_published=True,
        ).count(),
        "out_of_stock_count": Product.objects.filter(
            stock=0,
            is_published=True,
        ).count(),
        "pending_payment_count": accepted_orders.filter(
            payment_status="pending"
        ).count(),
        "failed_payment_count": accepted_orders.filter(
            payment_status="failed"
        ).count(),
        "recent_orders": Order.objects.select_related("customer")[:8],
        "sales_total": accepted_orders.filter(
            payment_status="paid"
        ).aggregate(total=Sum("total"))["total"] or 0,
        "accepted_unpaid_total": accepted_orders.filter(
            payment_status="pending"
        ).aggregate(total=Sum("total"))["total"] or 0,
    }
    return render(request, "dashboard/home.html", context)


@staff_required
def product_list(request):
    products = Product.objects.order_by("-updated_at")
    query = request.GET.get("q", "").strip()
    category = request.GET.get("category", "").strip()
    publication = request.GET.get("published", "").strip()
    if query:
        products = products.filter(
            Q(name__icontains=query)
            | Q(slug__icontains=query)
            | Q(description__icontains=query)
        )
    if category:
        products = products.filter(category=category)
    if publication in ("yes", "no"):
        products = products.filter(is_published=(publication == "yes"))
    page = Paginator(products, 25).get_page(request.GET.get("page"))
    return render(
        request,
        "dashboard/products.html",
        {
            "page": page,
            "categories": Category.objects.all(),
            "query": query,
            "selected_category": category,
            "selected_publication": publication,
        },
    )


@staff_required
def product_create(request):
    form = ProductForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        product = form.save()
        messages.success(request, f"{product.name} was added.")
        return redirect("dashboard:products")
    return render(request, "dashboard/product_form.html", {"form": form, "title": "Add product"})


@staff_required
def product_edit(request, product_id):
    product = get_object_or_404(Product, pk=product_id)
    form = ProductForm(request.POST or None, request.FILES or None, instance=product)
    if request.method == "POST" and form.is_valid():
        product = form.save()
        messages.success(request, f"{product.name} was updated.")
        return redirect("dashboard:products")
    return render(
        request,
        "dashboard/product_form.html",
        {"form": form, "title": f"Edit {product.name}", "product": product},
    )


@staff_required
def product_delete(request, product_id):
    product = get_object_or_404(Product, pk=product_id)
    if request.method == "POST":
        name = product.name
        product.delete()
        messages.success(request, f"{name} was deleted.")
        return redirect("dashboard:products")
    return render(request, "dashboard/product_delete.html", {"product": product})


@staff_required
def category_list(request):
    categories = list(Category.objects.all())
    counts = dict(
        Product.objects.values("category")
        .annotate(total=Count("id"))
        .values_list("category", "total")
    )
    for category in categories:
        category.product_count = counts.get(category.slug, 0)
    return render(request, "dashboard/categories.html", {"categories": categories})


@staff_required
def category_create(request):
    form = CategoryForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Category created.")
        return redirect("dashboard:categories")
    return render(request, "dashboard/category_form.html", {"form": form, "title": "Add category"})


@staff_required
def category_edit(request, category_id):
    category = get_object_or_404(Category, pk=category_id)
    form = CategoryForm(request.POST or None, request.FILES or None, instance=category)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Category updated.")
        return redirect("dashboard:categories")
    return render(
        request,
        "dashboard/category_form.html",
        {"form": form, "title": f"Edit {category.name}"},
    )


@staff_required
def category_delete(request, category_id):
    category = get_object_or_404(Category, pk=category_id)
    if request.method == "POST":
        if Product.objects.filter(category=category.slug).exists():
            messages.error(request, "Move or delete this category's products before removing it.")
        else:
            category.delete()
            messages.success(request, "Category deleted.")
        return redirect("dashboard:categories")
    return render(request, "dashboard/category_delete.html", {"category": category})


@staff_required
def order_list(request):
    orders = Order.objects.select_related("customer").order_by("-created_at")
    query = request.GET.get("q", "").strip()
    status = request.GET.get("status", "").strip()
    payment_method = request.GET.get("payment_method", "").strip()
    payment_status = request.GET.get("payment_status", "").strip()
    if query:
        orders = orders.filter(
            Q(order_number__icontains=query)
            | Q(paystack_reference__icontains=query)
            | Q(customer__full_name__icontains=query)
            | Q(customer__phone__icontains=query)
            | Q(customer__email__icontains=query)
        )
    if status:
        orders = orders.filter(status=status)
    if payment_method:
        orders = orders.filter(payment_method=payment_method)
    if payment_status:
        orders = orders.filter(payment_status=payment_status)
    page = Paginator(orders, 25).get_page(request.GET.get("page"))
    return render(
        request,
        "dashboard/orders.html",
        {
            "page": page,
            "query": query,
            "selected_status": status,
            "selected_payment_method": payment_method,
            "selected_payment_status": payment_status,
            "status_choices": Order.STATUS_CHOICES,
            "payment_choices": Order.PAYMENT_CHOICES,
            "payment_status_choices": Order.PAYMENT_STATUS_CHOICES,
        },
    )


@staff_required
def order_detail(request, order_id):
    order = get_object_or_404(
        Order.objects.select_related("customer").prefetch_related("items__product"),
        pk=order_id,
    )
    if request.method == "POST":
        if "update_status" in request.POST:
            try:
                order.transition_to(
                    request.POST.get("status", ""),
                    user=request.user,
                    cancellation_reason=request.POST.get("cancellation_reason"),
                )
                messages.success(request, f"Order {order.order_number} status updated.")
            except ValidationError as error:
                messages.error(request, " ".join(error.messages))
        elif "update_payment" in request.POST:
            if order.payment_method == "online":
                messages.error(
                    request,
                    "Online payment status is managed through Paystack verification.",
                )
            else:
                form = OrderPaymentForm(request.POST, instance=order)
                if form.is_valid():
                    try:
                        order.transition_payment_to(
                            form.cleaned_data["payment_status"]
                        )
                        messages.success(request, "Payment status updated.")
                    except ValidationError as error:
                        messages.error(request, " ".join(error.messages))
                else:
                    messages.error(request, "Select a valid payment status.")
        elif "verify_refund" in request.POST:
            refund_reference = request.POST.get(
                "refund_reference", ""
            ).strip()
            if (
                order.status != "cancelled"
                or order.payment_status != "paid"
                or order.payment_method != "online"
                or not order.paystack_reference
            ):
                messages.error(
                    request,
                    "This order is not awaiting a Paystack refund."
                )
            elif not refund_reference:
                messages.error(
                    request,
                    "Enter the refund reference from Paystack."
                )
            elif (
                order.paystack_refund_reference
                and order.paystack_refund_reference != refund_reference
            ):
                messages.error(
                    request,
                    "A different refund reference is already recorded."
                )
            elif not settings.PAYSTACK_SECRET_KEY:
                messages.error(
                    request,
                    "Paystack is not configured; refund was not verified."
                )
            else:
                headers = {
                    "Authorization": f"Bearer {settings.PAYSTACK_SECRET_KEY}",
                    "Content-Type": "application/json",
                }
                try:
                    transaction_response = requests.get(
                        f"{settings.PAYSTACK_BASE_URL}/transaction/verify/"
                        f"{order.paystack_reference}",
                        headers=headers,
                        timeout=20,
                    )
                    transaction_response.raise_for_status()
                    transaction_payload = transaction_response.json()
                    transaction_data = transaction_payload.get("data") or {}
                    transaction_id = transaction_data.get("id")

                    original_transaction_valid = (
                        transaction_payload.get("status") is True
                        and transaction_data.get("status") == "success"
                        and transaction_data.get("reference")
                        == order.paystack_reference
                        and transaction_data.get("amount")
                        == int(order.total * 100)
                        and transaction_data.get("currency") == "NGN"
                        and transaction_id is not None
                    )

                    if not original_transaction_valid:
                        messages.error(
                            request,
                            "The original Paystack transaction could not be verified."
                        )
                    else:
                        refund_response = requests.get(
                            f"{settings.PAYSTACK_BASE_URL}/refund",
                            params={"reference": refund_reference},
                            headers=headers,
                            timeout=20,
                        )
                        refund_response.raise_for_status()
                        refund_payload = refund_response.json()
                        refunds = refund_payload.get("data") or []

                        valid_refund = any(
                            refund.get("reference") == refund_reference
                            and refund.get("transaction") == transaction_id
                            and refund.get("status") == "processed"
                            and refund.get("currency") == "NGN"
                            and refund.get("amount") == int(order.total * 100)
                            and refund.get("fully_deducted") in (True, 1)
                            and refund.get("domain")
                            == transaction_data.get("domain")
                            for refund in refunds
                        )

                        if (
                            refund_payload.get("status") is not True
                            or not valid_refund
                        ):
                            messages.error(
                                request,
                                "Paystack has not confirmed a completed full refund for this order."
                            )
                        else:
                            with transaction.atomic():
                                locked_order = Order.objects.select_for_update().get(
                                    pk=order.pk
                                )

                                if (
                                    locked_order.status != "cancelled"
                                    or locked_order.payment_status != "paid"
                                    or locked_order.payment_method != "online"
                                ):
                                    messages.error(
                                        request,
                                        "The order changed while the refund was being verified."
                                    )
                                elif (
                                    locked_order.paystack_refund_reference
                                    and locked_order.paystack_refund_reference
                                    != refund_reference
                                ):
                                    messages.error(
                                        request,
                                        "A different refund reference is already recorded."
                                    )
                                else:
                                    locked_order.paystack_refund_reference = (
                                        refund_reference
                                    )
                                    locked_order.save(
                                        update_fields=[
                                            "paystack_refund_reference",
                                            "updated_at",
                                        ]
                                    )
                                    locked_order.transition_payment_to(
                                        "refunded",
                                        refund_verified=True,
                                    )
                                    messages.success(
                                        request,
                                        "Paystack refund verified and recorded."
                                    )
                except (requests.RequestException, ValueError):
                    logger.exception(
                        "Unable to verify Paystack refund for order %s.",
                        order.order_number,
                    )
                    messages.error(
                        request,
                        "Could not verify the refund with Paystack. Try again later."
                    )
        return redirect("dashboard:order-detail", order_id=order.pk)
    return render(
        request,
        "dashboard/order_detail.html",
        {
            "order": order,
            "status_choices": Order.STATUS_CHOICES,
            "payment_form": OrderPaymentForm(instance=order),
        },
    )


@staff_required
def customer_list(request):
    customers = Customer.objects.annotate(order_count=Count("orders")).order_by("-created_at")
    query = request.GET.get("q", "").strip()
    if query:
        customers = customers.filter(
            Q(full_name__icontains=query)
            | Q(phone__icontains=query)
            | Q(email__icontains=query)
            | Q(city__icontains=query)
        )
    page = Paginator(customers, 25).get_page(request.GET.get("page"))
    return render(request, "dashboard/customers.html", {"page": page, "query": query})


@staff_required
def customer_detail(request, customer_id):
    customer = get_object_or_404(Customer, pk=customer_id)
    form = CustomerForm(request.POST or None, instance=customer)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Customer details updated.")
        return redirect("dashboard:customer-detail", customer_id=customer.pk)
    orders = customer.orders.order_by("-created_at")
    return render(
        request,
        "dashboard/customer_detail.html",
        {"customer": customer, "form": form, "orders": orders},
    )


@staff_required
def inventory(request):
    content = get_store_content()
    products = Product.objects.order_by("stock", "name")
    query = request.GET.get("q", "").strip()
    low_only = request.GET.get("low", "") == "1"
    out_only = request.GET.get("out", "") == "1"
    if query:
        products = products.filter(Q(name__icontains=query) | Q(category__icontains=query))
    if low_only:
        products = products.filter(stock__gt=0, stock__lte=content.low_stock_threshold)
    if out_only:
        products = products.filter(stock=0, is_published=True)
    page = Paginator(products, 30).get_page(request.GET.get("page"))
    movements = InventoryMovement.objects.select_related(
        "product", "order", "created_by"
    )[:30]
    return render(
        request,
        "dashboard/inventory.html",
        {
            "page": page,
            "movements": movements,
            "query": query,
            "low_only": low_only,
            "out_only": out_only,
            "low_stock_threshold": content.low_stock_threshold,
        },
    )


@staff_required
@require_POST
def inventory_adjust(request, product_id):
    form = StockAdjustmentForm(request.POST)
    if not form.is_valid():
        messages.error(
            request,
            "Enter a valid non-negative stock quantity and provide a reason.",
        )
        return redirect("dashboard:inventory")

    with transaction.atomic():
        product = get_object_or_404(Product.objects.select_for_update(), pk=product_id)
        new_stock = form.cleaned_data["new_stock"]
        change = new_stock - product.stock
        if change:
            product.stock = new_stock
            product.save(update_fields=["stock", "updated_at"])
            InventoryMovement.objects.create(
                product=product,
                product_name=product.name,
                change=change,
                reason="adjustment",
                note=form.cleaned_data["note"],
                created_by=request.user,
            )
    messages.success(request, f"Stock updated for {product.name}.")
    return redirect("dashboard:inventory")


@staff_required
@require_POST
def inventory_change(request, product_id):
    form = StockChangeForm(request.POST)
    if not form.is_valid():
        messages.error(
            request,
            "Choose whether to add or remove stock, enter a positive quantity, and provide a reason.",
        )
        return redirect("dashboard:inventory")

    with transaction.atomic():
        product = get_object_or_404(Product.objects.select_for_update(), pk=product_id)
        quantity = form.cleaned_data["quantity"]
        change = quantity if form.cleaned_data["direction"] == "add" else -quantity

        if product.stock + change < 0:
            messages.error(
                request,
                f"Cannot remove {quantity} units from {product.name}; only {product.stock} are in stock.",
            )
            return redirect("dashboard:inventory")

        product.stock += change
        product.save(update_fields=["stock", "updated_at"])
        InventoryMovement.objects.create(
            product=product,
            product_name=product.name,
            change=change,
            reason="adjustment",
            note=form.cleaned_data["note"],
            created_by=request.user,
        )

    messages.success(
        request,
        f"Stock updated for {product.name}: {change:+d} units.",
    )
    return redirect("dashboard:inventory")


@staff_required
def reports(request):
    start_date = timezone.now() - timedelta(days=30)
    completed_orders = Order.objects.filter(
        status__in=("received", "confirmed", "processing", "shipped", "delivered", "completed")
    )
    recent_orders = completed_orders.filter(created_at__gte=start_date)
    paid_orders = completed_orders.filter(payment_status="paid")
    recent_paid_orders = paid_orders.filter(paid_at__gte=start_date)
    pending_payment_orders = completed_orders.filter(payment_status="pending")
    refunded_orders = Order.objects.filter(payment_status="refunded")
    top_products = (
        OrderItem.objects.filter(order__in=paid_orders)
        .values("product_name")
        .annotate(
            units=Sum("quantity"),
            sales=Sum(
                ExpressionWrapper(
                    F("price") * F("quantity"),
                    output_field=DecimalField(max_digits=12, decimal_places=2),
                )
            ),
        )
        .order_by("-units")[:10]
    )
    context = {
        "order_count": completed_orders.count(),
        "recent_order_count": recent_orders.count(),
        "sales_total": completed_orders.aggregate(total=Sum("total"))["total"] or 0,
        "recent_sales_total": recent_orders.aggregate(total=Sum("total"))["total"] or 0,
        "paid_total": paid_orders.aggregate(total=Sum("total"))["total"] or 0,
        "recent_paid_total": recent_paid_orders.aggregate(total=Sum("total"))["total"] or 0,
        "outstanding_payments": pending_payment_orders.aggregate(
            total=Sum("total")
        )["total"] or 0,
        "refunded_total": refunded_orders.aggregate(total=Sum("total"))["total"] or 0,
        "top_products": top_products,
    }
    return render(request, "dashboard/reports.html", context)


@staff_required
def store_settings(request):
    content = get_store_content()
    form = StoreContentForm(request.POST or None, request.FILES or None, instance=content)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Store content and settings saved.")
        return redirect("dashboard:settings")
    return render(request, "dashboard/settings.html", {"form": form})


@staff_required
def delivery_settings(request):
    form = DeliveryZoneForm(request.POST or None)
    threshold_form = FreeDeliveryForm(
        request.POST if request.POST.get("save_threshold") else None,
        initial={"free_delivery_threshold": get_store_content().free_delivery_threshold},
    )
    if request.method == "POST" and "save_threshold" in request.POST:
        if threshold_form.is_valid():
            content = get_store_content()
            content.free_delivery_threshold = threshold_form.cleaned_data[
                "free_delivery_threshold"
            ]
            content.save(update_fields=["free_delivery_threshold", "updated_at"])
            messages.success(request, "Free-delivery minimum updated.")
            return redirect("dashboard:delivery-settings")
        form = DeliveryZoneForm()
    if request.method == "POST" and form.is_valid():
        zone = form.save()
        messages.success(request, f"Delivery details saved for {zone.state}.")
        return redirect("dashboard:delivery-settings")
    return render(
        request,
        "dashboard/delivery_settings.html",
        {
            "form": form,
            "zones": DeliveryZone.objects.all(),
            "store_content": get_store_content(),
            "threshold_form": threshold_form,
        },
    )


@staff_required
def delivery_zone_edit(request, zone_id):
    zone = get_object_or_404(DeliveryZone, pk=zone_id)
    form = DeliveryZoneForm(request.POST or None, instance=zone)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, f"Delivery details saved for {zone.state}.")
        return redirect("dashboard:delivery-settings")
    return render(
        request,
        "dashboard/delivery_zone_form.html",
        {"form": form, "zone": zone},
    )


@staff_required
@require_POST
def delivery_zone_delete(request, zone_id):
    zone = get_object_or_404(DeliveryZone, pk=zone_id)
    state = zone.state
    zone.delete()
    messages.success(request, f"Delivery area {state} removed.")
    return redirect("dashboard:delivery-settings")


@staff_required
def staff_list(request):
    if not request.user.is_superuser:
        raise PermissionDenied
    staff = get_user_model().objects.filter(is_staff=True).order_by("username")
    return render(request, "dashboard/staff.html", {"staff_members": staff})


@staff_required
def staff_create(request):
    if not request.user.is_superuser:
        raise PermissionDenied
    form = StaffCreateForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        messages.success(request, f"Staff account {user.username} created.")
        return redirect("dashboard:staff")
    return render(request, "dashboard/staff_form.html", {"form": form})


@staff_required
@require_POST
def staff_toggle(request, user_id):
    if not request.user.is_superuser:
        raise PermissionDenied
    user = get_object_or_404(get_user_model(), pk=user_id, is_staff=True)
    if user.pk == request.user.pk or user.is_superuser:
        messages.error(request, "You cannot disable your own account or another superuser.")
    else:
        user.is_active = not user.is_active
        user.save(update_fields=["is_active"])
        messages.success(
            request,
            f"Staff account {user.username} "
            f"{'enabled' if user.is_active else 'disabled'}.",
        )
    return redirect("dashboard:staff")


@require_GET
def public_store_content(request):
    content = get_store_content()
    response = JsonResponse(
        {
            "hero_title": content.hero_title,
            "hero_subtitle": content.hero_subtitle,
            "hero_image": content.hero_image.url if content.hero_image else "",
            "hero_caption": content.hero_caption,
            "announcement": content.announcement,
            "promotional_message": content.promotional_message,
            "availability_notice": content.availability_notice,
            "whatsapp_number": content.whatsapp_number,
            "contact_phone": content.contact_phone,
            "contact_email": content.contact_email,
            "instagram_url": content.instagram_url,
            "delivery_information": content.delivery_information,
            "free_delivery_threshold": str(content.free_delivery_threshold),
            "featured_product_ids": list(
                content.featured_products.values_list("pk", flat=True)
            ),
        }
    )
    response["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response["Pragma"] = "no-cache"
    return response


@require_GET
def public_categories(request):
    categories = Category.objects.filter(is_published=True).order_by("name")
    return JsonResponse(
        {
            "categories": [
                {
                    "slug": category.slug,
                    "name": category.name,
                    "image": category.image.url if category.image else "",
                }
                for category in categories
            ]
        }
    )


@require_GET
def public_delivery_zones(request):
    content = get_store_content()
    response = JsonResponse(
        {
            "free_delivery_threshold": str(content.free_delivery_threshold),
            "zones": [
                {"state": zone.state, "fee": str(zone.fee)}
                for zone in DeliveryZone.objects.filter(is_enabled=True)
            ],
        }
    )
    response["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response["Pragma"] = "no-cache"
    response["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response["Pragma"] = "no-cache"
    return response
