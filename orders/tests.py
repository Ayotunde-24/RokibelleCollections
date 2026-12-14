import json
from unittest.mock import Mock, patch

from django.core.exceptions import ValidationError
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Customer, Order, OrderItem
from dashboard.models import DeliveryZone, StoreContent
from products.models import Product


class CreateOrderApiTests(TestCase):
    def create_product(self, **overrides):
        product_data = {
            "name": "Gold Ring",
            "slug": "gold-ring",
            "description": "Test product",
            "price": "2500.00",
            "category": "jewelry",
            "stock": 5,
            "availability": "ready_stock",
        }
        product_data.update(overrides)
        return Product.objects.create(**product_data)

    def checkout_payload(self, product, **overrides):
        payload = {
            "customer": {
                "fullName": "Ada Johnson",
                "phone": "08012345678",
                "email": "ada@example.com",
                "state": "Lagos",
                "city": "Ikeja",
                "address": "12 Marina Road",
                "deliveryNote": "Ring the bell",
            },
            "items": [
                {
                    "id": product.id,
                    "name": product.name,
                    "category": product.category,
                    "price": 1,
                    "quantity": 2,
                }
            ],
            "paymentMethod": "online",
            "subtotal": 1,
            "delivery": 0,
            "total": 1,
        }
        payload.update(overrides)
        return payload

    def post_order(self, payload):
        return self.client.post(
            "/orders/create/",
            data=json.dumps(payload),
            content_type="application/json",
            HTTP_HOST="localhost",
        )

    def create_payment_order(self, payment_method="online"):
        product = self.create_product()
        payload = self.checkout_payload(
            product,
            paymentMethod=payment_method,
        )

        response = self.post_order(payload)

        self.assertEqual(response.status_code, 201)

        return Order.objects.get(
            order_number=response.json()["order_number"]
        )

    def prepare_paystack_order(self):
        order = self.create_payment_order("online")

        order.paystack_reference = "RB-TEST-REFERENCE-001"
        order.save(update_fields=["paystack_reference"])

        return order

    def mock_successful_paystack_response(self, order):
        response = Mock()
        response.raise_for_status.return_value = None
        response.json.return_value = {
            "status": True,
            "data": {
                "status": "success",
                "reference": order.paystack_reference,
                "amount": int(order.total * 100),
                "currency": "NGN",
            },
        }

        return response

    def test_create_order_accepts_checkout_payload(self):
        product = self.create_product()
        payload = self.checkout_payload(product)

        response = self.post_order(payload)

        self.assertEqual(response.status_code, 201)
        self.assertTrue(response.json()["success"])
        self.assertIn("order_number", response.json())
        self.assertEqual(response.json()["subtotal"], "5000.00")
        self.assertEqual(response.json()["delivery"], "2500.00")
        self.assertEqual(response.json()["total"], "7500.00")
        self.assertEqual(str(OrderItem.objects.get().price), "2500.00")
        self.assertFalse(Order.objects.get().inventory_deducted)
        product.refresh_from_db()
        self.assertEqual(product.stock, 5)

    def test_product_without_a_price_cannot_be_ordered(self):
        product = self.create_product(price=None)
        payload = self.checkout_payload(product)

        response = self.post_order(payload)

        self.assertEqual(response.status_code, 400)
        self.assertIn("price", response.json()["message"].lower())
        self.assertEqual(Customer.objects.count(), 0)
        self.assertEqual(Order.objects.count(), 0)
        product.refresh_from_db()
        self.assertEqual(product.stock, 5)

    def test_non_object_json_payload_is_rejected(self):
        response = self.post_order([])

        self.assertEqual(response.status_code, 400)
        self.assertEqual(Customer.objects.count(), 0)
        self.assertEqual(Order.objects.count(), 0)

    def test_invalid_cart_entry_is_rejected_without_creating_order(self):
        product = self.create_product()
        payload = self.checkout_payload(product, items=[{"name": "Unlisted item"}])

        response = self.post_order(payload)

        self.assertEqual(response.status_code, 400)
        self.assertEqual(Customer.objects.count(), 0)
        self.assertEqual(Order.objects.count(), 0)
        product.refresh_from_db()
        self.assertEqual(product.stock, 5)

    def test_invalid_payment_method_is_rejected(self):
        product = self.create_product()
        payload = self.checkout_payload(product, paymentMethod="cash")

        response = self.post_order(payload)

        self.assertEqual(response.status_code, 400)
        self.assertEqual(Order.objects.count(), 0)

    def test_whatsapp_payment_method_creates_order(self):
        product = self.create_product()
        payload = self.checkout_payload(product, paymentMethod="whatsapp")

        response = self.post_order(payload)

        self.assertEqual(response.status_code, 201)
        self.assertTrue(response.json()["success"])
        self.assertEqual(response.json()["order"]["status"], "Pending confirmation")
        order = Order.objects.get()
        self.assertEqual(order.payment_method, "whatsapp")
        self.assertEqual(order.status, "pending")
        self.assertFalse(order.inventory_deducted)
        product.refresh_from_db()
        self.assertEqual(product.stock, 5)

    def test_confirming_whatsapp_order_deducts_stock_and_cancellation_restores_once(self):
        product = self.create_product()
        response = self.post_order(
            self.checkout_payload(product, paymentMethod="whatsapp")
        )
        order = Order.objects.get(order_number=response.json()["order_number"])

        order.transition_to("confirmed")
        product.refresh_from_db()
        order.refresh_from_db()
        self.assertEqual(product.stock, 3)
        self.assertTrue(order.inventory_deducted)

        order.transition_to("processing")
        product.refresh_from_db()
        self.assertEqual(product.stock, 3)

        order.transition_to("cancelled")
        product.refresh_from_db()
        order.refresh_from_db()
        self.assertEqual(product.stock, 5)
        self.assertFalse(order.inventory_deducted)

        order.transition_to("cancelled")
        product.refresh_from_db()
        self.assertEqual(product.stock, 5)

    def test_confirmation_fails_if_stock_was_taken_by_another_order(self):
        product = self.create_product()
        response = self.post_order(
            self.checkout_payload(product, paymentMethod="whatsapp")
        )
        order = Order.objects.get(order_number=response.json()["order_number"])
        product.stock = 1
        product.save(update_fields=["stock"])

        with self.assertRaises(ValidationError):
            order.transition_to("confirmed")

        order.refresh_from_db()
        product.refresh_from_db()
        self.assertEqual(order.status, "pending")
        self.assertFalse(order.inventory_deducted)
        self.assertEqual(product.stock, 1)

    def test_fractional_quantity_is_rejected(self):
        product = self.create_product()
        payload = self.checkout_payload(product)
        payload["items"][0]["quantity"] = 1.5

        response = self.post_order(payload)

        self.assertEqual(response.status_code, 400)
        self.assertEqual(Order.objects.count(), 0)

    def test_free_delivery_threshold_is_calculated_by_server(self):
        product = self.create_product(price="30000.00")
        payload = self.checkout_payload(product, delivery=6000)

        response = self.post_order(payload)

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["delivery"], "0.00")
        self.assertEqual(response.json()["total"], "60000.00")

    def test_order_uses_owner_configured_fee_and_free_delivery_minimum(self):
        product = self.create_product(price="30000.00")
        StoreContent.objects.filter(pk=1).update(free_delivery_threshold="70000.00")
        DeliveryZone.objects.filter(state="Lagos").update(fee="2000.00")

        response = self.post_order(self.checkout_payload(product))

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["delivery"], "2000.00")
        self.assertEqual(response.json()["total"], "62000.00")

        product.price = "70000.00"
        product.save(update_fields=["price"])
        response = self.post_order(self.checkout_payload(product))

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["delivery"], "0.00")

    def test_order_cannot_be_placed_to_disabled_delivery_zone(self):
        product = self.create_product()
        DeliveryZone.objects.filter(state="Lagos").update(is_enabled=False)

        response = self.post_order(self.checkout_payload(product))

        self.assertEqual(response.status_code, 400)
        self.assertIn("Delivery is not currently available", response.json()["message"])
        self.assertEqual(Order.objects.count(), 0)
        self.assertEqual(Customer.objects.count(), 0)
        product.refresh_from_db()
        self.assertEqual(product.stock, 5)

    def test_whatsapp_order_can_be_manually_marked_paid(self):
        order = self.create_payment_order("whatsapp")

        order.transition_payment_to("paid")

        order.refresh_from_db()
        self.assertEqual(order.payment_status, "paid")
        self.assertIsNotNone(order.paid_at)

    def test_online_order_cannot_be_marked_paid_without_verification(self):
        order = self.create_payment_order("online")

        with self.assertRaises(ValidationError):
            order.transition_payment_to("paid")

        order.refresh_from_db()
        self.assertEqual(order.payment_status, "pending")
        self.assertIsNone(order.paid_at)

    def test_verified_online_payment_can_be_marked_paid(self):
        order = self.create_payment_order("online")

        order.transition_payment_to(
            "paid",
            payment_verified=True,
        )

        order.refresh_from_db()
        self.assertEqual(order.payment_status, "paid")
        self.assertIsNotNone(order.paid_at)

    def test_paid_order_cannot_return_to_pending_or_failed(self):
        order = self.create_payment_order("whatsapp")
        order.transition_payment_to("paid")

        for status in ("pending", "failed"):
            with self.subTest(status=status):
                with self.assertRaises(ValidationError):
                    order.transition_payment_to(status)

        order.refresh_from_db()
        self.assertEqual(order.payment_status, "paid")

    def test_online_refund_requires_verification(self):
        order = self.create_payment_order("online")
        order.transition_payment_to(
            "paid",
            payment_verified=True,
        )

        with self.assertRaises(ValidationError):
            order.transition_payment_to("refunded")

        order.refresh_from_db()
        self.assertEqual(order.payment_status, "paid")
        self.assertIsNone(order.refunded_at)

    def test_verified_online_refund_can_be_recorded(self):
        order = self.create_payment_order("online")
        order.transition_payment_to(
            "paid",
            payment_verified=True,
        )

        order.transition_payment_to(
            "refunded",
            refund_verified=True,
        )

        order.refresh_from_db()
        self.assertEqual(order.payment_status, "refunded")
        self.assertIsNotNone(order.refunded_at)

    def test_refunded_order_cannot_be_marked_paid_again(self):
        order = self.create_payment_order("online")
        order.transition_payment_to(
            "paid",
            payment_verified=True,
        )
        order.transition_payment_to(
            "refunded",
            refund_verified=True,
        )

        with self.assertRaises(ValidationError):
            order.transition_payment_to(
                "paid",
                payment_verified=True,
            )

        order.refresh_from_db()
        self.assertEqual(order.payment_status, "refunded")

    def test_whatsapp_order_cannot_use_online_refund_workflow(self):
        order = self.create_payment_order("whatsapp")
        order.transition_payment_to("paid")

        with self.assertRaises(ValidationError):
            order.transition_payment_to(
                "refunded",
                refund_verified=True,
            )

        order.refresh_from_db()
        self.assertEqual(order.payment_status, "paid")

    @patch("orders.views.requests.get")
    def test_successful_paystack_callback_marks_order_paid(self, mock_get):
        order = self.prepare_paystack_order()
        product = Product.objects.get(name="Gold Ring")
        mock_get.return_value = self.mock_successful_paystack_response(order)

        response = self.client.get(
            reverse("paystack_callback"),
            {"reference": order.paystack_reference},
            HTTP_HOST="localhost",
        )

        order.refresh_from_db()
        product.refresh_from_db()

        self.assertEqual(response.status_code, 302)
        self.assertIn("payment=verified", response["Location"])
        self.assertEqual(order.payment_status, "paid")
        self.assertIsNotNone(order.paid_at)
        self.assertTrue(order.inventory_deducted)
        self.assertEqual(product.stock, 3)
        mock_get.assert_called_once()

    @patch("orders.views.requests.get")
    def test_invalid_paystack_amount_does_not_mark_order_paid(self, mock_get):
        order = self.prepare_paystack_order()
        product = Product.objects.get(name="Gold Ring")
        mock_response = self.mock_successful_paystack_response(order)
        mock_response.json.return_value["data"]["amount"] += 100
        mock_get.return_value = mock_response

        response = self.client.get(
            reverse("paystack_callback"),
            {"reference": order.paystack_reference},
            HTTP_HOST="localhost",
        )

        order.refresh_from_db()
        product.refresh_from_db()

        self.assertEqual(response.status_code, 302)
        self.assertIn("payment=unverified", response["Location"])
        self.assertEqual(order.payment_status, "pending")
        self.assertFalse(order.inventory_deducted)
        self.assertEqual(product.stock, 5)

    @patch("orders.views.requests.get")
    def test_duplicate_paystack_callback_does_not_deduct_stock_twice(self, mock_get):
        order = self.prepare_paystack_order()
        product = Product.objects.get(name="Gold Ring")
        mock_get.return_value = self.mock_successful_paystack_response(order)
        callback_url = reverse("paystack_callback")

        first_response = self.client.get(
            callback_url,
            {"reference": order.paystack_reference},
            HTTP_HOST="localhost",
        )
        second_response = self.client.get(
            callback_url,
            {"reference": order.paystack_reference},
            HTTP_HOST="localhost",
        )

        order.refresh_from_db()
        product.refresh_from_db()

        self.assertEqual(first_response.status_code, 302)
        self.assertEqual(second_response.status_code, 302)
        self.assertEqual(order.payment_status, "paid")
        self.assertTrue(order.inventory_deducted)
        self.assertEqual(product.stock, 3)
        self.assertEqual(mock_get.call_count, 2)

    @patch("orders.views.requests.get")
    def test_paystack_verification_failure_leaves_order_pending(self, mock_get):
        order = self.prepare_paystack_order()
        product = Product.objects.get(name="Gold Ring")
        mock_response = self.mock_successful_paystack_response(order)
        mock_response.json.return_value["data"]["status"] = "failed"
        mock_get.return_value = mock_response

        response = self.client.get(
            reverse("paystack_callback"),
            {"reference": order.paystack_reference},
            HTTP_HOST="localhost",
        )

        order.refresh_from_db()
        product.refresh_from_db()

        self.assertEqual(response.status_code, 302)
        self.assertIn("payment=unverified", response["Location"])
        self.assertEqual(order.payment_status, "pending")
        self.assertFalse(order.inventory_deducted)
        self.assertEqual(product.stock, 5)

    @patch("orders.views.requests.get")
    def test_successful_payment_with_insufficient_stock_requires_review(
        self, mock_get
    ):
        order = self.prepare_paystack_order()
        product = Product.objects.get(name="Gold Ring")

        product.stock = 1
        product.save(update_fields=["stock"])

        mock_get.return_value = self.mock_successful_paystack_response(order)

        response = self.client.get(
            reverse("paystack_callback"),
            {"reference": order.paystack_reference},
            HTTP_HOST="localhost",
        )

        order.refresh_from_db()
        product.refresh_from_db()

        self.assertEqual(response.status_code, 302)
        self.assertIn("payment=review", response["Location"])
        self.assertEqual(order.payment_status, "paid")
        self.assertIsNotNone(order.paid_at)
        self.assertFalse(order.inventory_deducted)
        self.assertEqual(product.stock, 1)

    @override_settings(PAYSTACK_SECRET_KEY="")
    @patch("orders.views.requests.get")
    def test_callback_does_not_verify_payment_without_secret_key(
        self, mock_get
    ):
        order = self.prepare_paystack_order()

        response = self.client.get(
            reverse("paystack_callback"),
            {"reference": order.paystack_reference},
        )

        self.assertEqual(response.status_code, 302)
        self.assertIn("payment=pending", response.url)

        mock_get.assert_not_called()

        order.refresh_from_db()
        self.assertEqual(order.payment_status, "pending")
        self.assertFalse(order.inventory_deducted)
