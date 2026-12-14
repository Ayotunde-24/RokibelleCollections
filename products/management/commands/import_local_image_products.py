from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils.text import slugify

from products.models import Product


EXISTING_PRODUCTS = {
    "acrylic-bangles": "WhatsApp Image 2026-12-01 at 18.24.26.jpeg",
    "decorative-nail-collection": "WhatsApp Image 2026-12-07 at 12.46.09.jpeg",
    "fashion-wristwatch": "WhatsApp Image 2026-12-06 at 11.34.56.jpeg",
    "silver-pendant-necklace": "WhatsApp Image 2026-12-06 at 15.12.31.jpeg",
}

IMAGE_PRODUCTS = (
    ("WhatsApp Image 2026-11-21 at 07.47.26.jpeg", "Pink Body Mist Duo", "beauty"),
    ("WhatsApp Image 2026-11-21 at 07.47.27.jpeg", "Folding Laptop Desk", "other"),
    ("WhatsApp Image 2026-11-24 at 15.54.58.jpeg", "Silver Charm Bracelet", "jewelry"),
    ("WhatsApp Image 2026-11-24 at 15.55.00.jpeg", "Pink Body-Care Set", "beauty"),
    ("WhatsApp Image 2026-11-25 at 07.28.51.jpeg", "Striped Bath Towel Gift Set", "gifts"),
    ("WhatsApp Image 2026-11-25 at 07.30.16 (1).jpeg", "Blue-Dial Chronograph Watch", "watches"),
    ("WhatsApp Image 2026-11-25 at 07.30.16.jpeg", "Blue-Strap Sport Watch", "watches"),
    ("WhatsApp Image 2026-11-25 at 07.30.17.jpeg", "Silver-Tone Earring Set", "jewelry"),
    ("WhatsApp Image 2026-11-25 at 07.32.16.jpeg", "Star Nail Art Stickers", "beauty"),
    ("WhatsApp Image 2026-11-26 at 09.58.20.jpeg", "Mini Camera Keychain", "accessories"),
    ("WhatsApp Image 2026-11-26 at 16.58.18.jpeg", "Crystal Necklace and Earring Set", "jewelry"),
    ("WhatsApp Image 2026-11-26 at 16.58.21.jpeg", "Pearl Statement Jewelry Set", "jewelry"),
    ("WhatsApp Image 2026-11-28 at 14.07.09.jpeg", "Decorative Braces Set", "beauty"),
    ("WhatsApp Image 2026-11-28 at 14.10.33.jpeg", "Gold Geometric Jewelry Set", "jewelry"),
    ("WhatsApp Image 2026-11-28 at 14.12.36.jpeg", "Gold Chain Necklace", "jewelry"),
    ("WhatsApp Image 2026-11-28 at 14.33.45.jpeg", "Colorful Mini Desk Fan Set", "other"),
    ("WhatsApp Image 2026-11-28 at 14.33.49 (1).jpeg", "Colorful Hair Clip Set", "accessories"),
    ("WhatsApp Image 2026-11-28 at 14.33.49.jpeg", "Rechargeable Hand Fan", "other"),
    ("WhatsApp Image 2026-11-28 at 14.33.50.jpeg", "Soft Toilet Tissue Pack", "other"),
    ("WhatsApp Image 2026-11-28 at 14.33.51 (1).jpeg", "Front Hair and Scalp Treatment", "beauty"),
    ("WhatsApp Image 2026-11-28 at 14.33.51.jpeg", "Pink Styling Cream", "beauty"),
    ("WhatsApp Image 2026-11-28 at 14.35.15.jpeg", "Gold and Silver Watch Set", "watches"),
    ("WhatsApp Image 2026-11-29 at 17.44.00.jpeg", "Track Spotlight Trio", "other"),
    ("WhatsApp Image 2026-11-29 at 21.20.07.jpeg", "Bottle Umbrella", "accessories"),
    ("WhatsApp Image 2026-11-29 at 21.20.09 (1).jpeg", "Multifunctional Electric Shaver", "beauty"),
    ("WhatsApp Image 2026-11-29 at 21.20.09.jpeg", "Rechargeable AC/DC Fan", "other"),
    ("WhatsApp Image 2026-11-29 at 21.21.14.jpeg", "Folding Storage Rack", "other"),
    ("WhatsApp Image 2026-11-29 at 21.23.06.jpeg", "Pink Frame Eyeglasses", "accessories"),
    ("WhatsApp Image 2026-12-01 at 06.57.57.jpeg", "Pink Plush Bear", "gifts"),
    ("WhatsApp Image 2026-12-01 at 07.00.25.jpeg", "Gold Watch Gift Set", "watches"),
    ("WhatsApp Image 2026-12-01 at 07.06.33.jpeg", "Gold Bow Earrings", "jewelry"),
    ("WhatsApp Image 2026-12-01 at 07.06.41.jpeg", "Black Couple Bracelets", "jewelry"),
    ("WhatsApp Image 2026-12-01 at 07.06.42 (1).jpeg", "Silver Cross Pendant Set", "jewelry"),
    ("WhatsApp Image 2026-12-01 at 07.06.42.jpeg", "Gold Necklace and Bracelet Set", "jewelry"),
    ("WhatsApp Image 2026-12-01 at 07.06.43.jpeg", "Silver Cross Necklace Set", "jewelry"),
    ("WhatsApp Image 2026-12-01 at 07.06.44 (1).jpeg", "Men's Pendant Necklace", "jewelry"),
    ("WhatsApp Image 2026-12-01 at 07.06.44.jpeg", "Black Beaded Pendant Necklace", "jewelry"),
    ("WhatsApp Image 2026-12-01 at 07.06.45.jpeg", "Silver Jewelry Set", "jewelry"),
    ("WhatsApp Image 2026-12-01 at 11.42.43.jpeg", "Pink Fashion Braces", "beauty"),
    ("WhatsApp Image 2026-12-01 at 11.52.01.jpeg", "Gold Grillz Set", "beauty"),
    ("WhatsApp Image 2026-12-01 at 11.52.04.jpeg", "Silver and Gold Jewelry Set", "jewelry"),
    ("WhatsApp Image 2026-12-04 at 17.03.13.jpeg", "Gold Watch and Jewelry Set", "watches"),
    ("WhatsApp Image 2026-12-04 at 17.29.17.jpeg", "White Mini Desk Fan", "other"),
    ("WhatsApp Image 2026-12-04 at 17.29.19.jpeg", "Green Mini Desk Fan", "other"),
    ("WhatsApp Image 2026-12-04 at 17.29.21.jpeg", "Portable Rechargeable Fan", "other"),
    ("WhatsApp Image 2026-12-04 at 18.21.06 (1).jpeg", "Red Pattern Eyeglasses", "accessories"),
    ("WhatsApp Image 2026-12-04 at 18.21.06.jpeg", "Black Cat-Eye Sunglasses", "accessories"),
    ("WhatsApp Image 2026-12-04 at 18.21.07.jpeg", "Black Frame Sunglasses", "accessories"),
    ("WhatsApp Image 2026-12-04 at 18.21.08.jpeg", "Purple Pattern Eyeglasses", "accessories"),
    ("WhatsApp Image 2026-12-04 at 18.41.35.jpeg", "Large Pink Plush Bear", "gifts"),
    ("WhatsApp Image 2026-12-05 at 18.57.23.jpeg", "Mint Mouthwash", "beauty"),
    ("WhatsApp Image 2026-12-05 at 18.57.25.jpeg", "Lip Gloss and Eyeliner Set", "beauty"),
    ("WhatsApp Image 2026-12-05 at 18.57.26.jpeg", "Cat-Eye Press-On Nails", "beauty"),
    ("WhatsApp Image 2026-12-05 at 18.57.28.jpeg", "Silicone Cleansing Brush Duo", "beauty"),
    ("WhatsApp Image 2026-12-05 at 18.57.30.jpeg", "Purple Press-On Nails", "beauty"),
    ("IMG_2560.JPG", "Gift Package for Him", "gifts"),
    ("IMG_2578.JPG", "Gift Package for Her", "gifts"),
    ("WhatsApp Image 2026-12-06 at 11.14.26.jpeg", "Men's Eau de Parfum", "fragrance"),
    ("WhatsApp Image 2026-12-06 at 11.14.28.jpeg", "Press-On Nail Variety Kit", "beauty"),
    ("WhatsApp Image 2026-12-06 at 11.14.29.jpeg", "Story of Love Eau de Parfum", "fragrance"),
    ("WhatsApp Image 2026-12-06 at 11.14.30.jpeg", "Body Spray Collection", "fragrance"),
    ("WhatsApp Image 2026-12-06 at 11.15.49.jpeg", "Pink Glitter Tote Bag", "accessories"),
    ("WhatsApp Image 2026-12-06 at 11.15.51.jpeg", "Black Studded Tote Bag", "accessories"),
    ("WhatsApp Image 2026-12-06 at 11.15.53.jpeg", "Pink Studded Tote Bag", "accessories"),
    ("WhatsApp Image 2026-12-06 at 11.34.50.jpeg", "Colorful Beaded Necklace Set", "jewelry"),
    ("WhatsApp Image 2026-12-06 at 11.34.57.jpeg", "Gold-Tone Classic Wristwatch", "watches"),
    ("WhatsApp Image 2026-12-06 at 15.13.06.jpeg", "Gold and Silver Layered Necklaces", "jewelry"),
    ("WhatsApp Image 2026-12-07 at 12.45.54.jpeg", "Cat-Eye Nail Sticker Set", "beauty"),
    ("WhatsApp Image 2026-12-07 at 12.46.07.jpeg", "Pink Beauty Nail Set", "beauty"),
    ("WhatsApp Image 2026-12-07 at 12.46.08.jpeg", "French Tip Press-On Nails", "beauty"),
)


class Command(BaseCommand):
    help = "Add catalog products for the organized local product photos"

    def handle(self, *args, **options):
        image_root = Path(settings.BASE_DIR) / "images"
        image_files = {
            path.name: path
            for path in image_root.rglob("WhatsApp Image *.jpeg")
        }
        additional_images = (
            image_root / "Gift combo" / "For men" / "IMG_2560.JPG",
            image_root / "Gift combo" / "For women" / "IMG_2578.JPG",
        )
        image_files.update(
            {path.name: path for path in additional_images if path.is_file()}
        )
        expected_names = {
            filename
            for filename, _, _ in IMAGE_PRODUCTS
        } | set(EXISTING_PRODUCTS.values())
        missing = expected_names - image_files.keys()
        if missing:
            raise CommandError(
                "Missing local product images: " + ", ".join(sorted(missing))
            )

        updated_existing = 0
        for slug, filename in EXISTING_PRODUCTS.items():
            product = Product.objects.filter(slug=slug).first()
            if product and product.local_image_path != image_files[filename].relative_to(image_root).as_posix():
                product.local_image_path = image_files[filename].relative_to(image_root).as_posix()
                product.save(update_fields=["local_image_path", "updated_at"])
                updated_existing += 1

        created = 0
        for filename, name, category in IMAGE_PRODUCTS:
            suffix = slugify(Path(filename).stem.replace("WhatsApp Image ", ""))
            slug_prefix = slugify(name)[: 49 - len(suffix)].rstrip("-")
            slug = f"{slug_prefix}-{suffix}"
            relative_image_path = image_files[filename].relative_to(image_root).as_posix()
            _, was_created = Product.objects.get_or_create(
                slug=slug,
                defaults={
                    "name": name,
                    "description": "",
                    "price": None,
                    "category": category,
                    "local_image_path": relative_image_path,
                    "stock": 0,
                    "availability":"ready_stock",
                },
            )
            created += int(was_created)

        self.stdout.write(
            self.style.SUCCESS(
                f"Created {created} products and linked {updated_existing} existing product images."
            )
        )
