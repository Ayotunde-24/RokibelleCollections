from pathlib import PurePosixPath
from urllib.parse import quote, unquote, urlsplit

LOCAL_PRODUCT_IMAGES = {
    "pant-chain": "/images/Pant%20chain/IMG_2563.JPG",
    "gold-anchor-pendant-necklace": "/images/Necklaces/IMG_2584.PNG",
    "gold-silver-bracelet": "/images/Bracelet/IMG_2566.JPG",
    "gold-chain-bracelet": "/images/Bracelet/IMG_2589.PNG",
    "earring-collection": "/images/Earring/Cute%20earring%20board.JPG",
    "minimalist-jewelry-set": "/images/Minimalist%20Jewelry.JPG",
    "decorative-nail-collection": "/images/Nails/WhatsApp%20Image%202026-12-07%20at%2012.46.09.jpeg",
    "fashion-wristwatch": "/images/Watches/WhatsApp%20Image%202026-12-06%20at%2011.34.56.jpeg",
    "red-strap-wristwatch": "/images/Watches/IMG_2591.PNG",
    "black-strap-wristwatch": "/images/Watches/IMG_2592.PNG",
    "gold-floral-leg-chain": "/images/Leg%20chains/IMG_2586.PNG",
    "silver-pendant-necklace": "/images/Necklaces/WhatsApp%20Image%202026-12-06%20at%2015.12.31.jpeg",
    "acrylic-bangles": "/images/Bracelet/WhatsApp%20Image%202026-12-01%20at%2018.24.26.jpeg",
}


def product_image_url(product):
    if product.image and product.image.storage.exists(product.image.name):
        return product.image.url
    if product.local_image_path:
        return f"/images/{quote(product.local_image_path, safe='/')}"
    return LOCAL_PRODUCT_IMAGES.get(product.slug, "")


def product_subcategory(product):
    if product.subcategory:
        return product.subcategory
    if product.local_image_path:
        image_parts = PurePosixPath(product.local_image_path).parts
    else:
        image_url = product_image_url(product)
        url_parts = PurePosixPath(unquote(urlsplit(image_url).path)).parts
        if "images" not in url_parts:
            return ""
        image_parts = url_parts[url_parts.index("images") + 1 :]

    if len(image_parts) < 2:
        return ""

    subcategory = image_parts[-2]
    return "" if subcategory.lower() == product.category.lower() else subcategory
