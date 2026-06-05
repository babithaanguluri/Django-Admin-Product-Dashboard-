from django.contrib import admin
from django.utils.html import format_html
from django.db import transaction
from django.core.exceptions import ValidationError
from django.contrib import messages
from django.urls import path
from django.shortcuts import render
from django.db.models import F, Sum
from decimal import Decimal
from .models import Product, StockAudit, Profile


class StockAuditInline(admin.TabularInline):
    model = StockAudit
    extra = 0
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def get_readonly_fields(self, request, obj=None):
        # Fallback to make all fields read-only
        return [f.name for f in self.model._meta.fields]


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'sku', 'price', 'stock', 'category', 'low_stock_warning')
    list_editable = ('stock',)
    list_filter = ('category',)
    search_fields = ('name', 'sku')
    inlines = [StockAuditInline]
    actions = ['mark_clearance']

    def low_stock_warning(self, obj):
        if obj.stock < 10:
            bg = 'hsl(0, 100%, 96%)'
            color = 'hsl(0, 75%, 45%)'
            border = 'hsl(0, 100%, 90%)'
            text = 'Low Stock'
        elif 10 <= obj.stock <= 50:
            bg = 'hsl(35, 100%, 95%)'
            color = 'hsl(35, 80%, 38%)'
            border = 'hsl(35, 100%, 88%)'
            text = 'Acceptable'
        else:
            bg = 'hsl(142, 70%, 95%)'
            color = 'hsl(142, 76%, 25%)'
            border = 'hsl(142, 70%, 88%)'
            text = 'Good'
        return format_html(
            '<span style="background: {}; color: {}; border: 1px solid {}; display: inline-block; padding: 4px 10px; border-radius: 20px; font-weight: 600; font-size: 0.75rem; text-transform: uppercase; letter-spacing: 0.5px; box-shadow: 0 1px 2px rgba(0,0,0,0.05);">{}</span>',
            bg, color, border, text
        )
    low_stock_warning.short_description = 'Stock Status'

    @admin.action(description='Mark selected products for clearance (50%% off)')
    def mark_clearance(self, request, queryset):
        try:
            with transaction.atomic():
                for product in queryset:
                    original_price = product.price
                    product.price *= Decimal('0.50')
                    product.save()

                    StockAudit.objects.create(
                        product=product,
                        delta=0,
                        reason=f'Price marked for clearance from {original_price}.',
                        performed_by=request.user
                    )
            self.message_user(request, f'{queryset.count()} products were successfully marked for clearance.', messages.SUCCESS)
        except Exception as e:
            self.message_user(request, f'An error occurred: {e}', messages.ERROR)

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path('dashboard/', self.admin_site.admin_view(self.dashboard_view), name='inventory-dashboard'),
        ]
        return custom_urls + urls

    def dashboard_view(self, request):
        queryset = self.get_queryset(request)

        # Aggregate metrics on the filtered queryset
        aggregates = queryset.aggregate(
            total_value=Sum(F('price') * F('stock')),
            total_stock=Sum('stock')
        )
        total_value = aggregates.get('total_value', 0) or Decimal('0.00')
        total_stock = aggregates.get('total_stock', 0) or 0

        total_products = queryset.count()
        low_stock_count = queryset.filter(stock__lt=10).count()

        # Get top 5 low-stock products from the permitted queryset
        low_stock_products = queryset.filter(stock__lt=10).order_by('stock')[:5]

        # Get category breakdown for SVG chart
        category_breakdown = list(queryset.values('category').annotate(
            value=Sum(F('price') * F('stock'))
        ).order_by('-value'))

        total_val_float = float(total_value)
        for item in category_breakdown:
            val_float = float(item['value'] or 0)
            item['value_float'] = val_float
            item['percentage'] = (val_float / total_val_float * 100) if total_val_float > 0 else 0

        context = dict(
           self.admin_site.each_context(request),
           total_value=total_value,
           total_stock=total_stock,
           total_products=total_products,
           low_stock_count=low_stock_count,
           low_stock_products=low_stock_products,
           category_breakdown=category_breakdown,
        )
        return render(request, "admin/inventory/dashboard.html", context)

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        try:
            profile = request.user.profile
            if profile.managed_category:
                return qs.filter(category=profile.managed_category)
        except Exception:
            pass
        return qs.none()

    def save_model(self, request, obj, form, change):
        if change:
            try:
                original = Product.objects.get(pk=obj.pk)
                old_stock = original.stock
                new_stock = obj.stock
                if old_stock != new_stock:
                    delta = new_stock - old_stock
                    super().save_model(request, obj, form, change)
                    StockAudit.objects.create(
                        product=obj,
                        delta=delta,
                        reason=f"Stock level adjusted from {old_stock} to {new_stock}.",
                        performed_by=request.user
                    )
                    return
            except Product.DoesNotExist:
                pass
        super().save_model(request, obj, form, change)

    def get_object(self, request, object_id, from_field=None):
        # Fetch object using unfiltered query to allow returning 403 on change page
        queryset = self.model.objects.all()
        model = queryset.model
        field = model._meta.pk if from_field is None else model._meta.get_field(from_field)
        try:
            object_id = field.to_python(object_id)
            return queryset.get(**{field.name: object_id})
        except (model.DoesNotExist, ValueError, TypeError):
            return None

    def has_change_permission(self, request, obj=None):
        # If obj is None, we are on the list view. Let all staff see the list.
        if obj is None:
            return True

        # Superusers can edit anything.
        if request.user.is_superuser:
            return True
        
        # Staff users can only edit products in their assigned category.
        # Assumes a related 'profile' model on the user.
        if hasattr(request.user, 'profile'):
            return obj.category == request.user.profile.managed_category
        
        return False

    def has_view_permission(self, request, obj=None):
        if obj is None:
            return True
        if request.user.is_superuser:
            return True
        if hasattr(request.user, 'profile'):
            return obj.category == request.user.profile.managed_category
        return False

    def has_module_permission(self, request):
        return request.user.is_staff or request.user.is_superuser


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'managed_category')
