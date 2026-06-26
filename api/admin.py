from django.contrib import admin
from api.models import Product

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('id', 'product_name', 'category')
    search_fields = ('product_name', 'category')