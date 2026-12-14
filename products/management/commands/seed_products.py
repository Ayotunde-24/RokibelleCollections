from django.core.management.base import BaseCommand

from products.models import Product


class Command(BaseCommand):
    help = "Seed sample products for the storefront"

    def handle(self, *args, **options):
        sample_products = [
            {
                "name": "Gold Anchor Pendant Necklace",
                "slug": "gold-anchor-pendant-necklace",
                "description": "A gold anchor pendant necklace for everyday and statement looks.",
                "price": 22000,
                "category": "jewelry",
                "stock": 12,
                "availability": "ready_stock",
            },
            {
                "name": "Gold and Silver Bracelet",
                "slug": "gold-silver-bracelet",
                "description": "A layered gold and silver bracelet set.",
                "price": 15000,
                "category": "jewelry",
                "stock": 15,
                "availability": "ready_stock",
            },
            {
                "name": "Gold Chain Bracelet",
                "slug": "gold-chain-bracelet",
                "description": "A polished gold chain bracelet for a refined finish.",
                "price": 28000,
                "category": "jewelry",
                "stock": 10,
                "availability": "ready_stock",
            },
            {
                "name": "Earring Collection",
                "slug": "earring-collection",
                "description": "A colorful assortment of statement earrings.",
                "price": 12000,
                "category": "beauty",
                "stock": 18,
                "availability": "ready_stock",
            },
            {
                "name": "Minimalist Jewelry Set",
                "slug": "minimalist-jewelry-set",
                "description": "A subtle minimalist jewelry set for everyday styling.",
                "price": 18000,
                "category": "jewelry",
                "stock": 9,
                "availability": "ready_stock",
            },
            {
                "name": "Decorative Nail Collection",
                "slug": "decorative-nail-collection",
                "description": "A decorative nail collection for polished styling.",
                "price": 30000,
                "category": "beauty",
                "stock": 8,
                "availability": "ready_stock",
            },
            {
                "name": "Fashion Wristwatch",
                "slug": "fashion-wristwatch",
                "description": "A fashion wristwatch for casual and elegant looks.",
                "price": 25000,
                "category": "watches",
                "stock": 11,
                "availability": "ready_stock",
            },
            {
                "name": "Red Strap Wristwatch",
                "slug": "red-strap-wristwatch",
                "description": "A red strap wristwatch with a bold finish.",
                "price": 8500,
                "category": "watches",
                "stock": 20,
                "availability": "ready_stock",  
            },
            {
                "name": "Black Strap Wristwatch",
                "slug": "black-strap-wristwatch",
                "description": "A black strap wristwatch for everyday wear.",
                "price": 20000,
                "category": "watches",
                "stock": 7,
                "availability": "ready_stock",
            },
            {
                "name": "Gold Floral Leg Chain",
                "slug": "gold-floral-leg-chain",
                "description": "A gold floral leg chain with delicate detailing.",
                "price": 18000,
                "category": "jewelry",
                "stock": 13,
                "availability": "ready_stock",
            },
            {
                "name": "Silver Pendant Necklace",
                "slug": "silver-pendant-necklace",
                "description": "A silver pendant necklace with a clean statement finish.",
                "price": 10000,
                "category": "jewelry",
                "stock": 17,
                "availability": "ready_stock",
            },
            {
                "name": "Acrylic Bangles",
                "slug": "acrylic-bangles",
                "description": "A colorful set of acrylic bangles.",
                "price": 14000,
                "category": "jewelry",
                "stock": 6,
                "availability": "ready_stock",
            },
        ]

        for item in sample_products:
            Product.objects.update_or_create(
                slug=item["slug"],
                defaults=item,
            )

        self.stdout.write(self.style.SUCCESS(f"Created {len(sample_products)} products."))
