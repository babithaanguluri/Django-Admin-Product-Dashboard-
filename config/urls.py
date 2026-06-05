from django.contrib import admin
from django.urls import path
from inventory.models import Product

def dashboard_wrapper(request):
    product_admin = admin.site._registry[Product]
    return product_admin.dashboard_view(request)

urlpatterns = [
    path('admin/inventory/dashboard/', admin.site.admin_view(dashboard_wrapper), name='admin_inventory_dashboard'),
    path('admin/', admin.site.urls),
]
