from django.contrib import admin
from django.utils.html import format_html
from .models import Profile, Product, Wishlist, PurchaseRequest, Report

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('title', 'seller', 'category', 'status', 'approved')
    list_filter = ('approved', 'category', 'status')
    list_editable = ('approved',)
    readonly_fields = ('image_preview',)

    @admin.display(description='Product image')
    def image_preview(self, obj):
        if obj.pk and obj.image:
            return format_html('<img src="/api/products/{}/image/" width="240" alt="Product photo">', obj.pk)
        return 'No uploaded image'

admin.site.register([Profile, Wishlist, PurchaseRequest, Report])
