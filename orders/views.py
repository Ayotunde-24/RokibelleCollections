import json
import logging
import uuid
import requests
from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import transaction
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.conf import settings
from django.urls import reverse
from django.http import HttpResponseRedirect
from django.utils import timezone
from django.views.decorators.http import require_GET
from django.core import signing

from .models import Customer, Order, OrderItem
from products.models import InventoryMovement, Product
from dashboard.services import delivery_quote

logger = logging.getLogger(__name__)

@require_POST
def create_order(request):
    try:
        data = json.loads(request.body)

        if not isinstance(data, dict):
            raise ValueError("The request body must be a JSON object.")

        customer_data = data.get("customer", {})
        if not isinstance(customer_data, dict):
            raise ValueError("Customer information must be a JSON object.")

        items = data.get("items")
        if isinstance(items, dict):
            normalized_items = list(items.items())
        elif isinstance(items, list):
            normalized_items = []
            seen_product_ids = set()
            for item in items:
                if not isinstance(item, dict):
                    raise ValueError("Each cart item must be a JSON object.")

                product_id = item.get("id") or item.get("product_id")
                if product_id is None:
                    raise ValueError("A product ID is missing from the order.")

                product_id = str(product_id)
                if product_id in seen_product_ids:
                    raise ValueError("A product can only appear once in the cart.")

                seen_product_ids.add(product_id)
                normalized_items.append((product_id, item))
        else:
            raise ValueError("Order items must be a list or object.")

        if not normalized_items:
            raise ValueError("Your cart is empty.")

        full_name = (
            customer_data.get("full_name")
            or customer_data.get("fullName")
            or customer_data.get("name")
        )
        phone = customer_data.get("phone")
        email = customer_data.get("email")
        state = customer_data.get("state")
        city = customer_data.get("city")
        address = customer_data.get("address")
        delivery_note = (
            customer_data.get("delivery_note")
            or customer_data.get("deliveryNote")
            or ""
        )
        if not isinstance(delivery_note, str):
            raise ValueError("Delivery note must be text.")

        # =========================================
        # VALIDATE CUSTOMER INFORMATION
        # =========================================

        required_fields = [
            ("full_name", full_name),
            ("phone", phone),
            ("email", email),
            ("state", state),
            ("city", city),
            ("address", address),
        ]

        for field_name, value in required_fields:
            if not isinstance(value, str) or not value.strip():
                return JsonResponse(
                    {
                        "success": False,
                        "message": f"{field_name.replace('_', ' ').title()} is required.",
                    },
                    status=400,
                )

        try:
            validate_email(email)
        except ValidationError:
            return JsonResponse(
                {
                    "success": False,
                    "message": "Enter a valid email address.",
                },
                status=400,
            )

        payment_method = (
            data.get("payment_method")
            or data.get("paymentMethod")
            or "whatsapp"
        )
        valid_payment_methods = {choice[0] for choice in Order.PAYMENT_CHOICES}
        if not isinstance(payment_method, str) or payment_method not in valid_payment_methods:
            raise ValueError("Select a valid payment method.")

        state = state.strip()
        customer_values = {
            "full_name": full_name.strip(),
            "phone": phone.strip(),
            "email": email.strip(),
            "state": state,
            "city": city.strip(),
            "address": address.strip(),
            "delivery_note": delivery_note.strip(),
        }

        with transaction.atomic():
            subtotal = Decimal("0.00")
            validated_items = []
            for product_id, item_data in normalized_items:
                if not isinstance(item_data, dict):
                    raise ValueError("Each cart item must be a JSON object.")
                if not product_id:
                    raise ValueError("A product ID is missing from the order.")
                try:
                    product = Product.objects.select_for_update().get(
                        id=product_id,
                        availability="ready_stock",
                        is_published=True,
                    )
                except (Product.DoesNotExist, ValueError, TypeError):
                    raise ValueError(f"Product with ID {product_id} is unavailable.")
                try:
                    quantity_value = Decimal(str(item_data.get("quantity", 1)))
                except (InvalidOperation, TypeError, ValueError):
                    raise ValueError("Invalid product quantity.")
                if (
                    not quantity_value.is_finite()
                    or quantity_value != quantity_value.to_integral_value()
                    or quantity_value < 1
                ):
                    raise ValueError("Invalid product quantity.")
                quantity = int(quantity_value)
                if quantity > product.stock:
                    raise ValueError(
                        f"Only {product.stock} unit(s) of {product.name} are available."
                    )
                price = product.price
                if price is None:
                    raise ValueError(f"The price for {product.name} has not been set yet.")
                subtotal += price * quantity
                validated_items.append((product, quantity, price))

            try:
                state, delivery = delivery_quote(state, subtotal)
            except ValidationError as error:
                raise ValueError(" ".join(error.messages)) from error
            customer_values["state"] = state

            customer = Customer.objects.create(**customer_values)
            order_number = f"RB-{uuid.uuid4().hex[:8].upper()}"
            order = Order.objects.create(
                order_number=order_number,
                customer=customer,
                payment_method=payment_method,
                status="pending" if payment_method == "whatsapp" else "received",
                inventory_deducted=False,
                subtotal=Decimal("0.00"),
                delivery=Decimal("0.00"),
                total=Decimal("0.00"),
            )

            for product, quantity, price in validated_items:
                OrderItem.objects.create(
                    order=order,
                    product=product,
                    product_name=product.name,
                    category=product.category,
                    price=price,
                    quantity=quantity,
                )

            total = subtotal + delivery

            order.subtotal = subtotal
            order.delivery = delivery
            order.total = total

            order.save(
                update_fields=[
                    "subtotal",
                    "delivery",
                    "total",
                    "updated_at",
                ]
            )

        # =========================================
        # SUCCESS RESPONSE
        # =========================================

        return JsonResponse(
            {
                "success": True,
                "message": "Order created successfully.",
                "order": {
                    "id": order.id,
                    "order_number": order.order_number,
                    "status": order.get_status_display(),
                    "payment_status": order.get_payment_status_display(),
                    "subtotal": str(order.subtotal),
                    "delivery": format(order.delivery, ".2f"),
                    "total": str(order.total),
                },
                "order_number": order.order_number,
                "order_token": signing.dumps(
                    {"order_number": order.order_number},
                    salt="orders.initialize-payment",
                ),
                "subtotal": str(order.subtotal),
                "delivery": format(order.delivery, ".2f"),
                "total": str(order.total),
            },
            status=201,
        )

    # =============================================
    # INVALID JSON
    # =============================================

    except json.JSONDecodeError:

        return JsonResponse(
            {
                "success": False,
                "message": "Invalid request data.",
            },
            status=400,
        )

    # =============================================
    # VALIDATION ERROR
    # =============================================

    except ValueError as e:

        return JsonResponse(
            {
                "success": False,
                "message": str(e),
            },
            status=400,
        )

    # =============================================
    # UNEXPECTED ERROR
    # =============================================

    except Exception:

        logger.exception("Unexpected error while creating an order.")

        return JsonResponse(
            {
                "success": False,
                "message": "Something went wrong while creating the order.",
            },
            status=500,
        )


@require_POST
def initialize_paystack_payment(request):
    try:
        data = json.loads(request.body)
        order_token = data.get("order_token")
        if not order_token:
            return JsonResponse(
                {
                    "success": False,
                    "message": "Order authorization token is required.",
                },
                status=400,
            )

        try:
            token_data = signing.loads(
                order_token,
                salt="orders.initialize-payment",
                max_age=86400,
            )
        except (signing.BadSignature, signing.SignatureExpired):
            return JsonResponse(
                {
                    "success": False,
                    "message": "Invalid or expired order authorization token.",
                },
                status=403,
            )

        if not settings.PAYSTACK_SECRET_KEY:
            logger.error("Paystack secret key is not configured.")
            return JsonResponse(
                {
                    "success": False,
                    "message": "Payment service is currently unavailable.",
                },
                status=503,
            )

        order_number = token_data.get("order_number")
        try:
            with transaction.atomic():
                order = Order.objects.select_for_update().get(
                    order_number=order_number,
                    payment_method="online",
                )

                if order.payment_status != "pending":
                    return JsonResponse(
                        {"success": False, "message": "This order is not awaiting payment."},
                        status=400,
                    )

                if order.paystack_authorization_url and order.paystack_reference:
                    return JsonResponse({
                        "success": True,
                        "authorization_url": order.paystack_authorization_url,
                        "reference": order.paystack_reference,
                    })

                if not order.paystack_reference:
                    order.paystack_reference = f"RB-{uuid.uuid4().hex.upper()}"
                    order.save(update_fields=["paystack_reference", "updated_at"])

                reference = order.paystack_reference
                payload = {
                    "email": order.customer.email,
                    "amount": int(order.total * 100),
                    "currency": "NGN",
                    "reference": reference,
                    "callback_url": request.build_absolute_uri(
                        reverse("paystack_callback")
                    ),
                }

                try:
                    response = requests.post(
                        f"{settings.PAYSTACK_BASE_URL}/transaction/initialize",
                        json=payload,
                        headers={
                            "Authorization": f"Bearer {settings.PAYSTACK_SECRET_KEY}",
                            "Content-Type": "application/json",
                        },
                        timeout=30,
                    )
                    paystack_data = response.json()
                except (requests.RequestException, ValueError):
                    logger.exception(
                        "Paystack initialization failed for order %s.",
                        order.order_number,
                    )
                    return JsonResponse(
                        {"success": False, "message": "Could not initialize payment. Please retry."},
                        status=502,
                    )

                payment_data = paystack_data.get("data", {})
                authorization_url = payment_data.get("authorization_url")
                if (
                    response.status_code != 200
                    or not paystack_data.get("status")
                    or not authorization_url
                    or payment_data.get("reference") != reference
                ):
                    logger.error(
                        "Paystack initialization failed for order %s: %s",
                        order.order_number,
                        paystack_data.get("message", "Invalid response"),
                    )
                    return JsonResponse(
                        {"success": False, "message": "Unable to initialize payment. Please retry."},
                        status=502,
                    )

                order.paystack_authorization_url = authorization_url
                order.save(update_fields=["paystack_authorization_url", "updated_at"])
                return JsonResponse({
                    "success": True,
                    "authorization_url": authorization_url,
                    "reference": reference,
                })
        except Order.DoesNotExist:
            return JsonResponse(
                {"success": False, "message": "Online order not found."},
                status=404,
            )

    except json.JSONDecodeError:
        return JsonResponse(
            {
                "success": False,
                "message": "Invalid request data.",
            },
            status=400,
        )

    except requests.RequestException:
        logger.exception("Paystack connection error.")
        return JsonResponse(
            {
                "success": False,
                "message": "Could not connect to the payment service.",
            },
            status=502,
        )

    except Exception:
        logger.exception("Unexpected error initializing Paystack payment.")
        return JsonResponse(
            {
                "success": False,
                "message": "Something went wrong while initializing payment.",
            },
            status=500,
        )

@require_GET
def paystack_callback(request):
    reference = (
        request.GET.get("reference")
        or request.GET.get("trxref")
    )

    if not reference:
        return HttpResponseRedirect(
            "/order-success.html?payment=unverified"
        )

    try:
        order = Order.objects.get(
            paystack_reference=reference,
            payment_method="online",
        )
    except Order.DoesNotExist:
        return HttpResponseRedirect(
            "/order-success.html?payment=unverified"
        )
    payment_token = signing.dumps(
        {"order_number": order.order_number},
        salt="orders.payment-status",
    )

    if not settings.PAYSTACK_SECRET_KEY:
        logger.error(
            "Paystack secret key is not configured. "
            "Cannot verify payment for order %s.",
            order.order_number,
        )

        return HttpResponseRedirect(
            f"/order-success.html?payment=pending&token={payment_token}"
        )

    try:
        response = requests.get(
            f"{settings.PAYSTACK_BASE_URL}/transaction/verify/{reference}",
            headers={
                "Authorization": f"Bearer {settings.PAYSTACK_SECRET_KEY}",
                "Content-Type": "application/json",
            },
            timeout=30,
        )

        response.raise_for_status()
        paystack_data = response.json()

    except (requests.RequestException, ValueError):
        logger.exception(
            "Unable to verify Paystack transaction for order %s.",
            order.order_number,
        )

        return HttpResponseRedirect(
            f"/order-success.html?payment=pending&token={payment_token}"
        )

    transaction_data = paystack_data.get("data", {})

    expected_amount = int(order.total * 100)

    is_verified = (
        paystack_data.get("status") is True
        and transaction_data.get("status") == "success"
        and transaction_data.get("reference") == reference
        and transaction_data.get("amount") == expected_amount
        and transaction_data.get("currency") == "NGN"
    )

    if not is_verified:
        logger.warning(
            "Paystack verification unsuccessful for order %s.",
            order.order_number,
        )

        return HttpResponseRedirect(
            f"/order-success.html?payment=unverified&token={payment_token}"
        )

    result = "verified"

    try:
        with transaction.atomic():
            locked_order = Order.objects.select_for_update().get(
                pk=order.pk
            )

            if locked_order.payment_status == "paid":
                if not locked_order.inventory_deducted:
                    result = "review"

            elif locked_order.payment_status != "pending":
                result = "unverified"

            else:
                locked_order.transition_payment_to(
                    "paid",
                    payment_verified=True,
                )

                if not locked_order.inventory_deducted:
                    try:
                        locked_order._change_product_stock(
                            deduct=True
                        )
                        locked_order.inventory_deducted = True

                    except ValidationError:
                        result = "review"

                        logger.critical(
                            "PAYMENT RECEIVED BUT INVENTORY COULD NOT "
                            "BE DEDUCTED. Order: %s",
                            locked_order.order_number,
                        )

                locked_order.save(
                    update_fields=[
                        "inventory_deducted",
                        "updated_at",
                    ]
                )

    except Exception:
        logger.exception(
            "Error processing verified payment for order %s.",
            order.order_number,
        )

        return HttpResponseRedirect(
            f"/order-success.html?payment=pending&token={payment_token}"
        )

    return HttpResponseRedirect(
        f"/order-success.html?payment={result}"
        f"&order_number={order.order_number}"
        f"&token={payment_token}"
    )

@require_GET
def payment_status(request):
    token = request.GET.get("token")

    if not token:
        return JsonResponse(
            {
                "success": False,
                "message": "Payment verification token is required.",
            },
            status=400,
        )

    try:
        token_data = signing.loads(
            token,
            salt="orders.payment-status",
            max_age=86400,
        )

    except (signing.BadSignature, signing.SignatureExpired):
        return JsonResponse(
            {
                "success": False,
                "message": "Invalid or expired payment verification token.",
            },
            status=403,
        )

    order_number = token_data.get("order_number")

    try:
        order = Order.objects.get(order_number=order_number)

    except Order.DoesNotExist:
        return JsonResponse(
            {
                "success": False,
                "message": "Order not found.",
            },
            status=404,
        )

    return JsonResponse(
        {
            "success": True,
            "order": {
                "order_number": order.order_number,
                "status": order.get_status_display(),
                "payment_method": order.payment_method,
                "payment_status": order.payment_status,
                "payment_status_display": order.get_payment_status_display(),
                "total": str(order.total),
                "paid_at": (
                    order.paid_at.isoformat()
                    if order.paid_at
                    else None
                ),
                "inventory_review_required": (
                   order.payment_status == "paid"
                   and not order.inventory_deducted
                ),
            },
        }
    )
