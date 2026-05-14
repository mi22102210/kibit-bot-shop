import json

from django import forms
from django.contrib import admin
from django.utils.html import format_html

from .models import Category, Product, ProductVariant


def _variant_form_for(size_choices):
    class _VariantForm(forms.ModelForm):
        size = forms.ChoiceField(
            label="Розмір",
            choices=size_choices,
            widget=forms.Select(attrs={"class": "variant-size-select"}),
        )

        class Meta:
            model = ProductVariant
            fields = "__all__"

    return _VariantForm


class ProductVariantInline(admin.TabularInline):
    model = ProductVariant
    extra = 1
    fields = ("size", "color", "price", "discount", "quantity", "final_price_display")
    readonly_fields = ("final_price_display",)

    @admin.display(description="Ціна зі знижкою")
    def final_price_display(self, obj):
        if not obj.pk:
            return "—"
        if obj.discount:
            return format_html(
                '<span style="color:#276749;font-weight:600">{} ₴</span>'
                ' <small style="color:#718096">(−{}%)</small>',
                obj.final_price,
                obj.discount,
            )
        return format_html('<span style="color:#2d3748">{} ₴</span>', obj.price)

    def get_formset(self, request, obj=None, **kwargs):
        if obj and obj.category and obj.category.is_shoes:
            choices = ProductVariant.SHOE_SIZES
        elif obj and obj.category:
            choices = ProductVariant.CLOTHES_SIZES
        else:
            choices = ProductVariant.ALL_SIZES

        kwargs["form"] = _variant_form_for(choices)
        return super().get_formset(request, obj, **kwargs)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "type_badge", "product_count", "slug")
    list_filter = ("category_type",)
    search_fields = ("name",)
    prepopulated_fields = {"slug": ("name",)}
    readonly_fields = ("created_at", "updated_at")
    fieldsets = (
        (
            "Основне",
            {"fields": ("name", "slug", "category_type", "description")},
        ),
        (
            "Службове",
            {"fields": ("created_at", "updated_at"), "classes": ("collapse",)},
        ),
    )

    @admin.display(description="Тип")
    def type_badge(self, obj):
        colors = {
            Category.TYPE_SHOES: ("#ebf8ff", "#2b6cb0", "👟"),
            Category.TYPE_CLOTHING: ("#f0fff4", "#276749", "👕"),
            Category.TYPE_ACCESSORIES: ("#fefcbf", "#744210", "🎒"),
        }
        bg, fg, icon = colors.get(obj.category_type, ("#f7f7f7", "#555", "•"))
        return format_html(
            '<span style="background:{};color:{};padding:2px 10px;'
            'border-radius:12px;font-size:12px;font-weight:600">{} {}</span>',
            bg, fg, icon, obj.get_category_type_display(),
        )

    @admin.display(description="Товарів")
    def product_count(self, obj):
        count = obj.products.filter(is_active=True).count()
        return format_html('<b>{}</b>', count)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        "image_preview",
        "title",
        "category",
        "gender_badge",
        "material_short",
        "variants_summary",
        "status_badge",
        "created_at",
    )
    list_display_links = ("image_preview", "title")
    list_filter = ("is_active", "category", "gender", "created_at")
    prepopulated_fields = {"slug": ("title",)}
    search_fields = ("title", "description", "material")
    readonly_fields = ("created_at", "updated_at", "image_preview_large")
    inlines = [ProductVariantInline]
    change_form_template = "admin/catalog/product/change_form.html"

    fieldsets = (
        (
            "Основна інформація",
            {"fields": ("title", "slug", "category", "gender", "is_active")},
        ),
        (
            "Деталі товару",
            {"fields": ("description", "material"), "classes": ("wide",)},
        ),
        (
            "Зображення",
            {"fields": ("image", "image_preview_large")},
        ),
        (
            "Службове",
            {"fields": ("created_at", "updated_at"), "classes": ("collapse",)},
        ),
    )

    def changeform_view(self, request, object_id=None, form_url="", extra_context=None):
        extra_context = extra_context or {}
        categories = Category.objects.values("id", "category_type")
        extra_context["category_types_json"] = json.dumps(
            {str(c["id"]): c["category_type"] for c in categories}
        )
        extra_context["shoe_sizes_json"] = json.dumps(
            [s[0] for s in ProductVariant.SHOE_SIZES]
        )
        extra_context["clothes_sizes_json"] = json.dumps(
            [s[0] for s in ProductVariant.CLOTHES_SIZES]
        )
        return super().changeform_view(request, object_id, form_url, extra_context)

    @admin.display(description="Фото")
    def image_preview(self, obj):
        if obj.image:
            return format_html(
                '<img src="{}" style="width:48px;height:48px;'
                'object-fit:cover;border-radius:6px;" />',
                obj.image.url,
            )
        return format_html(
            '<div style="width:48px;height:48px;border-radius:6px;'
            'background:#e9ecef;display:flex;align-items:center;'
            'justify-content:center;color:#adb5bd;font-size:18px;">'
            '<i class="fas fa-image"></i></div>'
        )

    @admin.display(description="Перегляд")
    def image_preview_large(self, obj):
        if obj.image:
            return format_html(
                '<img src="{}" style="max-width:300px;max-height:300px;'
                'object-fit:contain;border-radius:8px;border:1px solid #dee2e6;" />',
                obj.image.url,
            )
        return "—"

    @admin.display(description="Стать")
    def gender_badge(self, obj):
        icons = {
            Product.GENDER_MALE: ("👨", "#ebf8ff", "#2b6cb0"),
            Product.GENDER_FEMALE: ("👩", "#fff5f7", "#97266d"),
            Product.GENDER_UNISEX: ("🧑", "#f0fff4", "#276749"),
            Product.GENDER_KIDS: ("🧒", "#fefcbf", "#744210"),
        }
        icon, bg, fg = icons.get(obj.gender, ("•", "#f7f7f7", "#555"))
        return format_html(
            '<span style="background:{};color:{};padding:2px 8px;'
            'border-radius:12px;font-size:12px">{} {}</span>',
            bg, fg, icon, obj.get_gender_display(),
        )

    @admin.display(description="Матеріал")
    def material_short(self, obj):
        if obj.material:
            text = obj.material[:25] + "…" if len(obj.material) > 25 else obj.material
            return format_html('<span style="color:#4a5568">{}</span>', text)
        return format_html('<span style="color:#a0aec0">—</span>')

    @admin.display(description="Варіанти / залишок")
    def variants_summary(self, obj):
        variants = obj.variants.all()
        count = variants.count()
        if count == 0:
            return format_html(
                '<span style="color:#e53e3e;font-size:12px">Немає варіантів</span>'
            )
        total_qty = sum(v.quantity for v in variants)
        in_stock = variants.filter(quantity__gt=0).count()
        prices = sorted({v.final_price for v in variants})
        price_str = (
            f"{prices[0]} – {prices[-1]}" if len(prices) > 1 else str(prices[0])
        ) if prices else "—"
        color = "#276749" if total_qty > 0 else "#e53e3e"
        return format_html(
            '<span style="color:{};font-size:12px">'
            '{} варіантів ({} в наявн.)<br>'
            '<b>{} ₴</b></span>',
            color, count, in_stock, price_str,
        )

    @admin.display(description="Статус")
    def status_badge(self, obj):
        if obj.is_active:
            return format_html(
                '<span style="background:#c6f6d5;color:#276749;padding:2px 10px;'
                'border-radius:12px;font-size:12px;font-weight:600">Активний</span>'
            )
        return format_html(
            '<span style="background:#fed7d7;color:#c53030;padding:2px 10px;'
            'border-radius:12px;font-size:12px;font-weight:600">Прихований</span>'
        )