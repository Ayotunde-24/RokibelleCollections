from django.contrib.auth import views as auth_views
from django.urls import path

from . import views
from .forms import StaffAuthenticationForm

app_name = "dashboard"

urlpatterns = [
    path(
        "login/",
        auth_views.LoginView.as_view(
            template_name="dashboard/login.html",
            authentication_form=StaffAuthenticationForm,
        ),
        name="login",
    ),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path(
        "password/",
        auth_views.PasswordChangeView.as_view(
            template_name="dashboard/password_change.html",
            success_url="/dashboard/password/done/",
        ),
        name="password_change",
    ),
    path(
        "password/done/",
        auth_views.PasswordChangeDoneView.as_view(
            template_name="dashboard/password_change_done.html",
        ),
        name="password_change_done",
    ),
    path("", views.home, name="home"),
    path("products/", views.product_list, name="products"),
    path("products/add/", views.product_create, name="product-create"),
    path("products/<int:product_id>/edit/", views.product_edit, name="product-edit"),
    path("products/<int:product_id>/delete/", views.product_delete, name="product-delete"),
    path("categories/", views.category_list, name="categories"),
    path("categories/add/", views.category_create, name="category-create"),
    path("categories/<int:category_id>/edit/", views.category_edit, name="category-edit"),
    path("categories/<int:category_id>/delete/", views.category_delete, name="category-delete"),
    path("orders/", views.order_list, name="orders"),
    path("orders/<int:order_id>/", views.order_detail, name="order-detail"),
    path("customers/", views.customer_list, name="customers"),
    path("customers/<int:customer_id>/", views.customer_detail, name="customer-detail"),
    path("inventory/", views.inventory, name="inventory"),
    path("inventory/<int:product_id>/adjust/", views.inventory_adjust, name="inventory-adjust"),
    path("inventory/<int:product_id>/change/", views.inventory_change, name="inventory-change"),
    path("reports/", views.reports, name="reports"),
    path("settings/", views.store_settings, name="settings"),
    path("delivery/", views.delivery_settings, name="delivery-settings"),
    path(
        "delivery/<int:zone_id>/edit/",
        views.delivery_zone_edit,
        name="delivery-zone-edit",
    ),
    path(
        "delivery/<int:zone_id>/delete/",
        views.delivery_zone_delete,
        name="delivery-zone-delete",
    ),
    path("staff/", views.staff_list, name="staff"),
    path("staff/add/", views.staff_create, name="staff-create"),
    path("staff/<int:user_id>/toggle/", views.staff_toggle, name="staff-toggle"),
]
