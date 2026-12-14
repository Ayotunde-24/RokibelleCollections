import requests
from unittest.mock import Mock, patch

from django.contrib.auth import get_user_model
from django.test import TestCase

from orders.models import Customer, Order
from products.models import Category, Product

from .models import DeliveryZone, StoreContent


class OwnerDashboardTests(TestCase):
    def setUp(self):
        self.staff = get_user_model().objects.create_user(
            username="manager",
            password="Strong-Password-123",
            is_staff=True,
        )
        self.category, _ = Category.objects.get_or_create(
            slug="jewelry",
            defaults={"name": "Jewelry"},
        )
        self.product = Product.objects.create(
            name="Gold Ring",
            slug="gold-ring",
            price="2500.00",
            category="jewelry",
            stock=5,
            availability="ready_stock",
        )
        self.customer = Customer.objects.create(
            full_name="Ada Johnson",
            phone="08012345678",
            email="ada@example.com",
            state="Lagos",
            city="Ikeja",
            address="12 Marina Road",
        )
        self.order = Order.objects.create(
            order_number="RB-TEST01",
            customer=self.customer,
            status="pending",
            payment_method="whatsapp",
            inventory_deducted=False,
            subtotal="2500.00",
            delivery="2500.00",
            total="5000.00",
        )

    def login(self):
        self.client.force_login(self.staff)

    def create_cancelled_paid_online_order(self):
        order = Order.objects.create(
            order_number="RB-REFUND-TEST",
            customer=self.customer,
            status="pending",
            payment_method="online",
            paystack_reference="RB-ORIGINAL-TRANSACTION",
            inventory_deducted=False,
            subtotal="2500.00",
            delivery="2500.00",
            total="5000.00",
        )

        order.transition_payment_to(
            "paid",
            payment_verified=True,
        )

        order.transition_to(
            "cancelled",
            cancellation_reason="Customer requested cancellation",
        )

        return order

    def mock_refund_responses(
        self,
        order,
        *,
        refund_status="processed",
        refund_amount=500000,
        refund_transaction=123456,
    ):
        transaction_response = Mock()
        transaction_response.raise_for_status.return_value = None
        transaction_response.json.return_value = {
            "status": True,
            "data": {
                "id": 123456,
                "status": "success",
                "reference": order.paystack_reference,
                "amount": 500000,
                "currency": "NGN",
                "domain": "test",
            },
        }

        refund_response = Mock()
        refund_response.raise_for_status.return_value = None
        refund_response.json.return_value = {
            "status": True,
            "data": [
                {
                    "reference": "RF-TEST-001",
                    "transaction": refund_transaction,
                    "status": refund_status,
                    "currency": "NGN",
                    "amount": refund_amount,
                    "fully_deducted": True,
                    "domain": "test",
                }
            ],
        }

        return [transaction_response, refund_response]

    def test_anonymous_user_cannot_open_dashboard(self):
        response = self.client.get("/dashboard/")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/dashboard/login/", response["Location"])

    def test_non_staff_user_cannot_open_dashboard(self):
        user = get_user_model().objects.create_user(
            username="customer",
            password="Strong-Password-123",
        )
        self.client.force_login(user)
        response = self.client.get("/dashboard/")
        self.assertEqual(response.status_code, 403)

    def test_staff_can_view_overview_and_manage_product(self):
        self.login()

        response = self.client.get("/dashboard/")
        self.assertEqual(response.status_code, 200)

        response = self.client.post(
            "/dashboard/products/add/",
            {
                "name": "Silver Necklace",
                "slug": "silver-necklace",
                "description": "A test necklace",
                "category": "jewelry",
                "subcategory": "Necklaces",
                "price": "5000.00",
                "stock": "8",
                "availability": "ready_stock",
                "image": "",
                "is_published": "on",
            },
        )
        self.assertRedirects(response, "/dashboard/products/")
        self.assertTrue(Product.objects.filter(slug="silver-necklace").exists())

    def test_staff_can_confirm_and_cancel_whatsapp_order(self):
        self.login()

        from orders.models import OrderItem

        OrderItem.objects.create(
            order=self.order,
            product=self.product,
            product_name=self.product.name,
            category=self.product.category,
            price="2500.00",
            quantity=2,
        )

        response = self.client.post(
            f"/dashboard/orders/{self.order.pk}/",
            {"update_status": "1", "status": "confirmed"},
        )
        self.assertRedirects(
            response,
            f"/dashboard/orders/{self.order.pk}/",
        )
        self.product.refresh_from_db()
        self.order.refresh_from_db()
        self.assertEqual(self.product.stock, 3)
        self.assertEqual(self.order.status, "confirmed")
        self.assertTrue(self.order.inventory_deducted)

        response = self.client.post(
            f"/dashboard/orders/{self.order.pk}/",
            {"update_status": "1", "status": "cancelled"},
        )
        self.assertRedirects(
            response,
            f"/dashboard/orders/{self.order.pk}/",
        )
        self.product.refresh_from_db()
        self.order.refresh_from_db()
        self.assertEqual(self.product.stock, 5)
        self.assertFalse(self.order.inventory_deducted)

    def test_store_content_is_available_publicly(self):
        response = self.client.get("/api/store-content/")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(StoreContent.objects.filter(pk=1).exists())
        self.assertIn("whatsapp_number", response.json())
        self.assertIn("no-store", response["Cache-Control"])

    def test_owner_can_update_announcement_and_delivery_settings(self):
        self.login()
        content = StoreContent.objects.get(pk=1)
        self.assertEqual(self.client.get("/dashboard/settings/").status_code, 200)
        self.assertEqual(self.client.get("/dashboard/delivery/").status_code, 200)
        response = self.client.post(
            "/dashboard/settings/",
            {
                "hero_title": content.hero_title,
                "hero_subtitle": content.hero_subtitle,
                "hero_caption": content.hero_caption,
                "announcement": "FREE DELIVERY ON ORDERS ABOVE ₦70,000",
                "promotional_message": "New collection is here",
                "availability_notice": "Open for orders",
                "contact_phone": "08012345678",
                "whatsapp_number": "2349160215618",
                "contact_email": "hello@example.com",
                "instagram_url": "https://instagram.com/rokibelle",
                "delivery_information": "Delivery across Nigeria",
                "free_delivery_threshold": "70000.00",
                "low_stock_threshold": "5",
                "featured_products": [],
            },
        )
        self.assertRedirects(response, "/dashboard/settings/")
        content.refresh_from_db()
        self.assertEqual(content.announcement, "FREE DELIVERY ON ORDERS ABOVE ₦70,000")
        self.assertEqual(content.free_delivery_threshold, 70000)

        zone = DeliveryZone.objects.get(state="Lagos")
        response = self.client.post(
            f"/dashboard/delivery/{zone.pk}/edit/",
            {"state": "Lagos", "fee": "2000.00", "is_enabled": "on"},
        )
        self.assertRedirects(response, "/dashboard/delivery/")
        zone.refresh_from_db()
        self.assertEqual(zone.fee, 2000)

        response = self.client.get("/api/store-content/")
        self.assertEqual(response.json()["announcement"], content.announcement)
        self.assertEqual(response.json()["free_delivery_threshold"], "70000.00")

    def test_owner_can_add_disable_and_remove_delivery_area(self):
        self.login()
        response = self.client.post(
            "/dashboard/delivery/",
            {"state": "Kano", "fee": "4200.00", "is_enabled": "on"},
        )
        self.assertRedirects(response, "/dashboard/delivery/")
        zone = DeliveryZone.objects.get(state="Kano")
        self.assertEqual(zone.fee, 4200)

        response = self.client.post(
            f"/dashboard/delivery/{zone.pk}/edit/",
            {"state": "Kano", "fee": "4200.00"},
        )
        self.assertRedirects(response, "/dashboard/delivery/")
        zone.refresh_from_db()
        self.assertFalse(zone.is_enabled)
        offered_zones = self.client.get("/api/delivery-zones/").json()["zones"]
        self.assertNotIn("Kano", {entry["state"] for entry in offered_zones})

        response = self.client.post(
            f"/dashboard/delivery/{zone.pk}/delete/",
        )
        self.assertRedirects(response, "/dashboard/delivery/")
        self.assertFalse(DeliveryZone.objects.filter(pk=zone.pk).exists())

    def test_disabled_delivery_zone_is_not_publicly_offered(self):
        zone = DeliveryZone.objects.get(state="Lagos")
        zone.is_enabled = False
        zone.save(update_fields=["is_enabled"])
        response = self.client.get("/api/delivery-zones/")
        self.assertIn("no-store", response["Cache-Control"])
        self.assertNotIn(
            "Lagos",
            {entry["state"] for entry in response.json()["zones"]},
        )

    def test_public_categories_only_include_published_categories(self):
        hidden = Category.objects.create(
            name="Hidden",
            slug="hidden",
            is_published=False,
        )
        response = self.client.get("/api/categories/")
        slugs = {category["slug"] for category in response.json()["categories"]}
        self.assertIn("jewelry", slugs)
        self.assertNotIn(hidden.slug, slugs)

    @patch("dashboard.views.requests.get")
    def test_owner_can_verify_completed_full_refund(self, mock_get):
        self.login()
        order = self.create_cancelled_paid_online_order()

        mock_get.side_effect = self.mock_refund_responses(order)

        response = self.client.post(
            f"/dashboard/orders/{order.pk}/",
            {
                "verify_refund": "1",
                "refund_reference": "RF-TEST-001",
            },
        )

        order.refresh_from_db()

        self.assertRedirects(
            response,
            f"/dashboard/orders/{order.pk}/",
        )
        self.assertEqual(order.payment_status, "refunded")
        self.assertEqual(
            order.paystack_refund_reference,
            "RF-TEST-001",
        )
        self.assertIsNotNone(order.refunded_at)
        self.assertEqual(mock_get.call_count, 2)

    @patch("dashboard.views.requests.get")
    def test_owner_cannot_verify_unprocessed_refund(self, mock_get):
        self.login()
        order = self.create_cancelled_paid_online_order()

        mock_get.side_effect = self.mock_refund_responses(
            order,
            refund_status="pending",
        )

        response = self.client.post(
            f"/dashboard/orders/{order.pk}/",
            {
                "verify_refund": "1",
                "refund_reference": "RF-TEST-001",
            },
        )

        order.refresh_from_db()

        self.assertRedirects(
            response,
            f"/dashboard/orders/{order.pk}/",
        )
        self.assertEqual(order.payment_status, "paid")
        self.assertEqual(order.paystack_refund_reference, "")
        self.assertIsNone(order.refunded_at)

    @patch("dashboard.views.requests.get")
    def test_owner_cannot_verify_partial_refund(self, mock_get):
        self.login()
        order = self.create_cancelled_paid_online_order()

        mock_get.side_effect = self.mock_refund_responses(
            order,
            refund_amount=250000,
        )

        response = self.client.post(
            f"/dashboard/orders/{order.pk}/",
            {
                "verify_refund": "1",
                "refund_reference": "RF-TEST-001",
            },
        )

        order.refresh_from_db()

        self.assertRedirects(
            response,
            f"/dashboard/orders/{order.pk}/",
        )
        self.assertEqual(order.payment_status, "paid")
        self.assertEqual(order.paystack_refund_reference, "")
        self.assertIsNone(order.refunded_at)

    @patch("dashboard.views.requests.get")
    def test_owner_cannot_verify_refund_from_another_transaction(
        self,
        mock_get,
    ):
        self.login()
        order = self.create_cancelled_paid_online_order()

        mock_get.side_effect = self.mock_refund_responses(
            order,
            refund_transaction=999999,
        )

        response = self.client.post(
            f"/dashboard/orders/{order.pk}/",
            {
                "verify_refund": "1",
                "refund_reference": "RF-TEST-001",
            },
        )

        order.refresh_from_db()

        self.assertRedirects(
            response,
            f"/dashboard/orders/{order.pk}/",
        )
        self.assertEqual(order.payment_status, "paid")
        self.assertEqual(order.paystack_refund_reference, "")
        self.assertIsNone(order.refunded_at)

    @patch("dashboard.views.requests.get")
    def test_owner_cannot_verify_refund_when_original_transaction_failed(
        self,
        mock_get,
    ):
        self.login()
        order = self.create_cancelled_paid_online_order()
        responses = self.mock_refund_responses(order)
        responses[0].json.return_value["data"]["status"] = "failed"
        mock_get.side_effect = responses

        response = self.client.post(
            f"/dashboard/orders/{order.pk}/",
            {
                "verify_refund": "1",
                "refund_reference": "RF-TEST-001",
            },
        )

        order.refresh_from_db()

        self.assertRedirects(
            response,
            f"/dashboard/orders/{order.pk}/",
        )
        self.assertEqual(order.payment_status, "paid")
        self.assertEqual(order.paystack_refund_reference, "")
        self.assertIsNone(order.refunded_at)
        self.assertEqual(mock_get.call_count, 1)

    @patch("dashboard.views.requests.get")
    def test_owner_cannot_verify_refund_in_wrong_currency(
        self,
        mock_get,
    ):
        self.login()
        order = self.create_cancelled_paid_online_order()

        responses = self.mock_refund_responses(order)
        refund_payload = responses[1].json.return_value
        refund_payload["data"][0]["currency"] = "USD"

        mock_get.side_effect = responses

        response = self.client.post(
            f"/dashboard/orders/{order.pk}/",
            {
                "verify_refund": "1",
                "refund_reference": "RF-TEST-001",
            },
        )

        order.refresh_from_db()

        self.assertRedirects(
            response,
            f"/dashboard/orders/{order.pk}/",
        )
        self.assertEqual(order.payment_status, "paid")
        self.assertEqual(order.paystack_refund_reference, "")
        self.assertIsNone(order.refunded_at)
        self.assertEqual(mock_get.call_count, 2)

    @patch("dashboard.views.requests.get")
    def test_owner_cannot_verify_refund_from_wrong_domain(
        self,
        mock_get,
    ):
        self.login()
        order = self.create_cancelled_paid_online_order()

        responses = self.mock_refund_responses(order)
        refund_payload = responses[1].json.return_value
        refund_payload["data"][0]["domain"] = "live"

        mock_get.side_effect = responses

        response = self.client.post(
            f"/dashboard/orders/{order.pk}/",
            {
                "verify_refund": "1",
                "refund_reference": "RF-TEST-001",
            },
        )

        order.refresh_from_db()

        self.assertRedirects(
            response,
            f"/dashboard/orders/{order.pk}/",
        )
        self.assertEqual(order.payment_status, "paid")
        self.assertEqual(order.paystack_refund_reference, "")
        self.assertIsNone(order.refunded_at)
        self.assertEqual(mock_get.call_count, 2)

    @patch("dashboard.views.requests.get")
    def test_paystack_api_failure_does_not_record_refund(
        self,
        mock_get,
    ):
        self.login()
        order = self.create_cancelled_paid_online_order()

        mock_get.side_effect = requests.Timeout(
            "Paystack request timed out"
        )

        response = self.client.post(
            f"/dashboard/orders/{order.pk}/",
            {
                "verify_refund": "1",
                "refund_reference": "RF-TEST-001",
            },
        )

        order.refresh_from_db()

        self.assertRedirects(
            response,
            f"/dashboard/orders/{order.pk}/",
        )
        self.assertEqual(order.payment_status, "paid")
        self.assertEqual(order.paystack_refund_reference, "")
        self.assertIsNone(order.refunded_at)
        self.assertEqual(mock_get.call_count, 1)
