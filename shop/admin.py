from django.contrib import admin
from .models import Product, Supplier, UserProfile, Supply, SupplyItem, Sale, SaleItem


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'barcode', 'category', 'supplier', 'purchase_price', 'selling_price', 'stock', 'min_stock')
    search_fields = ('name', 'barcode', 'category')


admin.site.register(Supplier)
admin.site.register(UserProfile)


class SupplyItemInline(admin.TabularInline):
    model = SupplyItem
    extra = 1


@admin.register(Supply)
class SupplyAdmin(admin.ModelAdmin):
    list_display = ('id', 'supplier', 'created_at', 'total_cost')
    inlines = [SupplyItemInline]


class SaleItemInline(admin.TabularInline):
    model = SaleItem
    extra = 0


@admin.register(Sale)
class SaleAdmin(admin.ModelAdmin):
    list_display = ('id', 'created_at', 'cashier', 'payment_method', 'total_amount')
    inlines = [SaleItemInline]
