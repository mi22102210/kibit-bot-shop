from decimal import Decimal, ROUND_HALF_UP

from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator
from django.db import models
from django.utils.text import slugify


class TimestampMixin(models.Model):
    created_at = models.DateTimeField("Створено", auto_now_add=True)
    updated_at = models.DateTimeField("Оновлено", auto_now=True)

    class Meta:
        abstract = True


class SlugMixin(models.Model):
    slug = models.SlugField("Slug", unique=True, blank=True)

    def _slug_source(self) -> str:
        raise NotImplementedError

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self._slug_source(), allow_unicode=True)
        super().save(*args, **kwargs)

    class Meta:
        abstract = True


class Category(SlugMixin, TimestampMixin):
    TYPE_SHOES = "shoes"
    TYPE_CLOTHING = "clothing"
    TYPE_ACCESSORIES = "accessories"

    TYPE_CHOICES = [
        (TYPE_SHOES, "Взуття"),
        (TYPE_CLOTHING, "Одяг"),
        (TYPE_ACCESSORIES, "Аксесуари"),
    ]

    name = models.CharField("Назва", max_length=200)
    category_type = models.CharField(
        "Тип категорії",
        max_length=20,
        choices=TYPE_CHOICES,
        default=TYPE_CLOTHING,
    )
    description = models.TextField("Опис", blank=True)

    @property
    def is_shoes(self) -> bool:
        return self.category_type == self.TYPE_SHOES

    def _slug_source(self) -> str:
        return self.name

    class Meta:
        verbose_name = "Категорія"
        verbose_name_plural = "Категорії"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Product(SlugMixin, TimestampMixin):
    GENDER_MALE = "male"
    GENDER_FEMALE = "female"
    GENDER_UNISEX = "unisex"
    GENDER_KIDS = "kids"

    GENDER_CHOICES = [
        (GENDER_MALE, "Чоловічий"),
        (GENDER_FEMALE, "Жіночий"),
        (GENDER_UNISEX, "Унісекс"),
        (GENDER_KIDS, "Дитячий"),
    ]

    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="products",
        verbose_name="Категорія",
    )
    title = models.CharField("Назва", max_length=300)
    description = models.TextField("Опис", blank=True)
    material = models.CharField("Матеріал", max_length=200, blank=True)
    gender = models.CharField(
        "Стать",
        max_length=10,
        choices=GENDER_CHOICES,
        default=GENDER_UNISEX,
    )
    image = models.ImageField("Фото", upload_to="products/", blank=True, null=True)
    is_active = models.BooleanField("Активний", default=True)

    @property
    def name(self) -> str:
        return self.title

    def get_min_price(self):
        from django.db.models import Min
        result = self.variants.filter(quantity__gt=0).aggregate(m=Min("price"))
        return result["m"]

    def get_total_stock(self) -> int:
        from django.db.models import Sum
        result = self.variants.aggregate(t=Sum("quantity"))
        return result["t"] or 0

    def _slug_source(self) -> str:
        return self.title

    class Meta:
        verbose_name = "Товар"
        verbose_name_plural = "Товари"
        ordering = ["-created_at"]

    def __str__(self):
        return self.title


class ProductVariant(TimestampMixin):
    SHOE_SIZES: list[tuple[str, str]] = [
        (s, s)
        for s in (
            "28", "29", "30", "31", "31.5", "32", "32.5", "33", "34", "34.5",
            "35", "35.5", "36", "37", "37.5", "38", "38.5", "39", "40", "40.5",
            "41", "42", "42.5", "43", "44", "44.5", "46", "47", "48", "48.5", "49.5",
        )
    ]
    CLOTHES_SIZES: list[tuple[str, str]] = [
        (s, s) for s in ("XS", "S", "M", "L", "XL", "XXL", "XXXL")
    ]
    ALL_SIZES: list[tuple[str, str]] = SHOE_SIZES + CLOTHES_SIZES

    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="variants",
        verbose_name="Товар",
    )
    size = models.CharField("Розмір", max_length=10, choices=ALL_SIZES)
    color = models.CharField("Колір", max_length=100)
    price = models.DecimalField("Ціна", max_digits=10, decimal_places=2)
    discount = models.PositiveSmallIntegerField(
        "Знижка (%)",
        default=0,
        validators=[MaxValueValidator(100)],
        help_text="Від 0 до 100 %",
    )
    quantity = models.PositiveIntegerField("Кількість", default=0)

    @property
    def final_price(self) -> Decimal:
        if self.discount:
            factor = Decimal(str(1 - self.discount / 100))
            return (self.price * factor).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )
        return self.price

    @property
    def is_in_stock(self) -> bool:
        return self.quantity > 0

    def clean(self):
        if not self.size or not self.product_id:
            return
        try:
            product = Product.objects.select_related("category").get(pk=self.product_id)
        except Product.DoesNotExist:
            return

        if product.category and product.category.is_shoes:
            valid = [s[0] for s in self.SHOE_SIZES]
        else:
            valid = [s[0] for s in self.CLOTHES_SIZES]

        if self.size not in valid:
            raise ValidationError({"size": f"Допустимі розміри: {', '.join(valid)}"})

    class Meta:
        verbose_name = "Варіант товару"
        verbose_name_plural = "Варіанти товарів"
        ordering = ["color", "size"]
        unique_together = [("product", "size", "color")]

    def __str__(self):
        disc = f" −{self.discount}%" if self.discount else ""
        return f"{self.product.title} | {self.size} / {self.color} | {self.final_price} ₴{disc}"