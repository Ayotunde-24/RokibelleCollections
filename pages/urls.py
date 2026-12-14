from django.urls import path
from django.views.generic import RedirectView

from .views import product_api, product_detail_api, serve_asset, serve_frontend

urlpatterns = [
    path("api/products/", product_api, name="product_api"),
    path("api/products/<slug:product_slug>/", product_detail_api, name="product_detail_api"),
    path("css/<path:path>", serve_asset, {"asset_type": "css"}, name="css_asset"),
    path("js/<path:path>", serve_asset, {"asset_type": "js"}, name="js_asset"),
    path("images/<path:path>", serve_asset, {"asset_type": "images"}, name="images_asset"),
    path(
        "collections.html",
        RedirectView.as_view(url="/shop.html", permanent=False),
        name="collections_to_shop",
    ),
    path("<str:page_name>", serve_frontend, name="frontend_page"),
    path("", serve_frontend, {"page_name": "index.html"}, name="home"),
]
