from django.contrib import admin
from django.utils.html import format_html

from .models import Cart, CartItem, Order, OrderItem


class CartItemInline(admin.TabularInline):
    model = CartItem
    extra = 0
    readonly_fields = ("product", "quantity", "subtotal")
    can_delete = False

    @admin.display(description="Сума")
    def subtotal(self, obj):
        if not obj.pk:
            return "—"
        return f"{obj.subtotal():,.2f} ₴".replace(",", " ")


@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
    list_display = ("telegram_user_id", "cart_total", "items_count", "updated_at")
    readonly_fields = ("created_at", "updated_at")
    inlines = [CartItemInline]

    @admin.display(description="Сума")
    def cart_total(self, obj):
        return f"{obj.total_price():,.2f} ₴".replace(",", " ")

    @admin.display(description="Товарів")
    def items_count(self, obj):
        return obj.items.count()


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ("product", "product_name", "price", "quantity", "subtotal")
    can_delete = False

    @admin.display(description="Сума")
    def subtotal(self, obj):
        if not obj.pk:
            return "—"
        return f"{obj.subtotal():,.2f} ₴".replace(",", " ")


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "name",
        "telegram_user_id",
        "phone",
        "status",
        "status_badge",
        "total_display",
        "created_at",
    )
    list_filter = ("status", "created_at")
    list_editable = ("status",)
    search_fields = ("name", "telegram_user_id", "phone", "address")
    readonly_fields = ("telegram_user_id", "total_price", "created_at", "updated_at")
    inlines = [OrderItemInline]
    fieldsets = (
        (
            "Покупець",
            {"fields": ("telegram_user_id", "name", "phone", "address")},
        ),
        (
            "Замовлення",
            {"fields": ("status", "total_price", "created_at", "updated_at")},
        ),
    )

    @admin.display(description="Статус", ordering="status")
    def status_badge(self, obj):
        colors = {
            "new": ("#ebf8ff", "#2b6cb0"),
            "confirmed": ("#fefcbf", "#744210"),
            "shipped": ("#e9d8fd", "#553c9a"),
            "delivered": ("#c6f6d5", "#276749"),
            "cancelled": ("#fed7d7", "#c53030"),
        }
        bg, fg = colors.get(obj.status, ("#f0f0f0", "#333"))
        return format_html(
            '<span style="background:{};color:{};padding:2px 10px;'
            'border-radius:12px;font-size:12px;font-weight:600">{}</span>',
            bg, fg, obj.get_status_display(),
        )

    @admin.display(description="Сума", ordering="total_price")
    def total_display(self, obj):
        return format_html(
            '<span style="font-weight:600">{} ₴</span>',
            f"{obj.total_price:,.2f}".replace(",", " "),
        )