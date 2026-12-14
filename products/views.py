from django.http import JsonResponse
from django.db.models import Case, IntegerField, Value, When

from dashboard.models import StoreContent
from .models import Category, Product
from .utils import product_image_url, product_subcategory


def product_list(request):
    published_categories = Category.objects.filter(is_published=True).values("slug")
    products = Product.objects.filter(
        is_published=True,
        category__in=published_categories,
    ).exclude(availability="unavailable")
    if request.GET.get("featured_first") == "1":
        content = StoreContent.objects.filter(pk=1).first()
        featured_ids = (
            list(content.featured_products.values_list("pk", flat=True))
            if content
            else []
        )
        if featured_ids:
            products = products.order_by(
                Case(
                    *[
                        When(pk=product_id, then=Value(position))
                        for position, product_id in enumerate(featured_ids)
                    ],
                    default=Value(len(featured_ids)),
                    output_field=IntegerField(),
                ),
                "-created_at",
            )
        else:
            products = products.order_by("-created_at")
    else:
        products = products.order_by("-created_at")

    product_data = []

    for product in products:
        product_data.append({
            "id": product.id,
            "name": product.name,
            "slug": product.slug,
            "description": product.description,
            "price": str(product.price) if product.price is not None else None,
            "category": product.category,
            "subcategory": product_subcategory(product),
            "image": product_image_url(product),
            "stock": product.stock,
            "availability": product.availability,
        })

    return JsonResponse({
        "products": product_data
    })