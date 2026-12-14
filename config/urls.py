"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import include, path
from django.conf import settings
from django.conf.urls.static import static
from dashboard.views import (
    public_categories,
    public_delivery_zones,
    public_store_content,
)

admin.site.site_header = "Rokibelle Collections owner admin"
admin.site.site_title = "Rokibelle Collections Admin"
admin.site.index_title = "Manage your store"

urlpatterns = [
    path('admin/', admin.site.urls),
    path('dashboard/', include('dashboard.urls')),
    path('api/products/', include('products.urls')),
    path('api/categories/', public_categories, name='public_categories'),
    path('api/store-content/', public_store_content, name='public_store_content'),
    path('api/delivery-zones/', public_delivery_zones, name='public_delivery_zones'),
    path('', include('pages.urls')),
    path('orders/', include('orders.urls')),
]
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)