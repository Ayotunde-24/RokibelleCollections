import tempfile
from io import StringIO

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import resolve

from .models import Product


class ProductImageApiTests(TestCase):
    def setUp(self):
        self.media_directory = tempfile.TemporaryDirectory()
        self.media_settings = override_settings(MEDIA_ROOT=self.media_directory.name)
        self.media_settings.enable()

    def tearDown(self):
        self.media_settings.disable()
        self.media_directory.cleanup()

    def create_product(self, **overrides):
        product_data = {
            "name": "Uploaded bracelet",
            "slug": "uploaded-bracelet",
            "description": "A test product",
            "price": "1200.00",
            "category": "jewelry",
            "stock": 5,
            "availability": "ready_stock",
        }
        product_data.update(overrides)
        return Product.objects.create(**product_data)

    def test_api_returns_url_for_uploaded_image(self):
        product = self.create_product(
            image=SimpleUploadedFile(
                "bracelet.jpg",
                b"test image contents",
                content_type="image/jpeg",
            )
        )

        response = self.client.get("/api/products/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(resolve("/api/products/").func.__module__, "products.views")
        image_url = response.json()["products"][0]["image"]
        self.assertEqual(image_url, product.image.url)
        self.assertTrue(product.image.storage.exists(product.image.name))

    def test_api_falls_back_when_saved_image_file_is_missing(self):
        self.create_product(
            name="Pant chain",
            slug="pant-chain",
            image="products/missing.jpg",
        )

        response = self.client.get("/api/products/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json()["products"][0]["image"],
            "/images/Pant%20chain/IMG_2563.JPG",
        )

    def test_api_uses_and_serves_organized_product_images(self):
        image_urls = {
            "acrylic-bangles": "/images/Bracelet/WhatsApp%20Image%202026-12-01%20at%2018.24.26.jpeg",
            "decorative-nail-collection": "/images/Nails/WhatsApp%20Image%202026-12-07%20at%2012.46.09.jpeg",
            "fashion-wristwatch": "/images/Watches/WhatsApp%20Image%202026-12-06%20at%2011.34.56.jpeg",
            "silver-pendant-necklace": "/images/Necklaces/WhatsApp%20Image%202026-12-06%20at%2015.12.31.jpeg",
        }
        for slug in image_urls:
            self.create_product(slug=slug)

        response = self.client.get("/api/products/")

        self.assertEqual(response.status_code, 200)
        products = {product["slug"]: product for product in response.json()["products"]}
        for slug, image_url in image_urls.items():
            with self.subTest(slug=slug):
                self.assertEqual(products[slug]["image"], image_url)
                self.assertEqual(self.client.get(image_url).status_code, 200)

    def test_api_lists_unpriced_products_with_local_images(self):
        self.create_product(
            name="Pink Body Mist Duo",
            slug="pink-body-mist-duo",
            price=None,
            category="fragrance",
            stock=0,
            local_image_path=(
                "Fragrance/"
                "WhatsApp Image 2026-11-21 at 07.47.26.jpeg"
            ),
        )

        response = self.client.get("/api/products/")

        self.assertEqual(response.status_code, 200)
        product = response.json()["products"][0]
        self.assertIsNone(product["price"])
        self.assertEqual(
            product["image"],
            "/images/Fragrance/"
            "WhatsApp%20Image%202026-11-21%20at%2007.47.26.jpeg",
        )
        self.assertEqual(product["subcategory"], "")
        self.assertEqual(self.client.get(product["image"]).status_code, 200)


class SeedProductsCommandTests(TestCase):
    def test_seed_command_preserves_custom_products(self):
        custom_product = Product.objects.create(
            name="Custom product",
            slug="custom-product",
            description="Managed by the store",
            price="500.00",
            category="jewelry",
            stock=2,
            availability="ready_stock",
        )

        call_command("seed_products", stdout=StringIO())

        self.assertTrue(Product.objects.filter(pk=custom_product.pk).exists())

    def test_seeded_watches_use_the_watches_category(self):
        call_command("seed_products", stdout=StringIO())

        product = Product.objects.get(slug="fashion-wristwatch")

        self.assertEqual(product.category, "watches")


class LocalImageProductsCommandTests(TestCase):
    def test_import_creates_editable_unpriced_products_idempotently(self):
        call_command("import_local_image_products", stdout=StringIO())

        self.assertEqual(Product.objects.count(), 70)
        product = Product.objects.get(name="Pink Body Mist Duo")
        self.assertIsNone(product.price)
        self.assertEqual(product.stock, 0)
        self.assertEqual(
            product.local_image_path,
            "Fragrance/WhatsApp Image 2026-11-21 at 07.47.26.jpeg",
        )

        gift_for_him = Product.objects.get(name="Gift Package for Him")
        self.assertEqual(gift_for_him.category, "gifts")
        self.assertEqual(
            gift_for_him.local_image_path,
            "Gift combo/For men/IMG_2560.JPG",
        )
        gift_for_her = Product.objects.get(name="Gift Package for Her")
        self.assertEqual(gift_for_her.category, "gifts")
        self.assertEqual(
            gift_for_her.local_image_path,
            "Gift combo/For women/IMG_2578.JPG",
        )
        couple_bracelets = Product.objects.get(name="Black Couple Bracelets")
        self.assertEqual(
            couple_bracelets.local_image_path,
            "Couple bracelets/WhatsApp Image 2026-12-01 at 07.06.41.jpeg",
        )

        product.price = "5000.00"
        product.stock = 4
        product.save()
        call_command("import_local_image_products", stdout=StringIO())

        self.assertEqual(Product.objects.count(), 70)
        product.refresh_from_db()
        self.assertEqual(str(product.price), "5000.00")
        self.assertEqual(product.stock, 4)
