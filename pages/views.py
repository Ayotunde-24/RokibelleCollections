import mimetypes
from pathlib import Path

from django.conf import settings
from django.http import FileResponse, Http404, JsonResponse
from django.views.decorators.http import require_GET
from django.views.decorators.csrf import ensure_csrf_cookie

from products.models import Category, Product
from products.utils import product_image_url, product_subcategory


def product_payload(product):
    return {
        "id": product.id,
        "name": product.name,
        "slug": product.slug,
        "description": product.description,
        "price": str(product.price) if product.price is not None else None,
        "category": product.category,
        "subcategory": product.subcategory or product_subcategory(product),
        "stock": product.stock,
        "image": product_image_url(product),
        "availability": product.availability,
    }


@ensure_csrf_cookie
def serve_frontend(request, page_name):
    file_path = Path(settings.BASE_DIR) / page_name

    if not file_path.exists() or not file_path.is_file():
        raise Http404(f"Page not found: {page_name}")

    return FileResponse(file_path.open("rb"), content_type="text/html")


def serve_asset(request, asset_type, path):
    file_path = Path(settings.BASE_DIR) / asset_type / path

    if not file_path.exists() or not file_path.is_file():
        raise Http404(f"Asset not found: {asset_type}/{path}")

    content_type, _ = mimetypes.guess_type(str(file_path))
    return FileResponse(
        file_path.open("rb"),
        content_type=content_type or "application/octet-stream",
    )


@require_GET
def product_api(request):
    published_categories = Category.objects.filter(is_published=True).values("slug")
    products = Product.objects.filter(
        is_published=True,
        category__in=published_categories,
    ).exclude(availability="unavailable").order_by("-created_at")

    payload = [product_payload(product) for product in products]

    return JsonResponse({"success": True, "products": payload})


@require_GET
def product_detail_api(request, product_slug):
    try:
        published_categories = Category.objects.filter(is_published=True).values("slug")
        product = Product.objects.filter(
            is_published=True,
            category__in=published_categories,
        ).exclude(availability="unavailable").get(slug=product_slug)
    except Product.DoesNotExist:
        return JsonResponse(
            {"success": False, "message": "Product not found."},
            status=404,
        )

    return JsonResponse({"success": True, "product": product_payload(product)})
