from decimal import Decimal

from django.db import models

from apps.catalog.models import Product


class Cart(models.Model):
    telegram_user_id = models.BigIntegerField("Telegram ID користувача", unique=True)
    created_at = models.DateTimeField("Створено", auto_now_add=True)
    updated_at = models.DateTimeField("Оновлено", auto_now=True)

    class Meta:
        verbose_name = "Кошик"
        verbose_name_plural = "Кошики"

    def __str__(self):
        return f"Кошик {self.telegram_user_id}"

    def total_price(self):
        return sum(item.subtotal() for item in self.items.all())


class CartItem(models.Model):
    cart = models.ForeignKey(
        Cart, on_delete=models.CASCADE, related_name="items", verbose_name="Кошик"
    )
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, verbose_name="Товар"
    )
    quantity = models.PositiveIntegerField("Кількість", default=1)
    price_snapshot = models.DecimalField(
        "Ціна на момент додавання",
        max_digits=10,
        decimal_places=2,
        default=Decimal("0"),
    )

    class Meta:
        verbose_name = "Позиція кошика"
        verbose_name_plural = "Позиції кошика"
        unique_together = ("cart", "product")

    def __str__(self):
        return f"{self.product.name} ×{self.quantity}"

    def subtotal(self) -> Decimal:
        return (self.price_snapshot or Decimal("0")) * (self.quantity or 0)


class Order(models.Model):
    class Status(models.TextChoices):
        NEW = "new", "Новий"
        CONFIRMED = "confirmed", "Підтверджено"
        SHIPPED = "shipped", "Відправлено"
        DELIVERED = "delivered", "Доставлено"
        CANCELLED = "cancelled", "Скасовано"

    telegram_user_id = models.BigIntegerField("Telegram ID")
    name = models.CharField("Ім'я покупця", max_length=150)
    phone = models.CharField("Телефон", max_length=20)
    address = models.TextField("Адреса доставки")
    status = models.CharField(
        "Статус", max_length=20, choices=Status.choices, default=Status.NEW
    )
    total_price = models.DecimalField("Сума", max_digits=10, decimal_places=2)
    created_at = models.DateTimeField("Створено", auto_now_add=True)
    updated_at = models.DateTimeField("Оновлено", auto_now=True)

    class Meta:
        verbose_name = "Замовлення"
        verbose_name_plural = "Замовлення"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Замовлення #{self.pk} — {self.name}"


class OrderItem(models.Model):
    order = models.ForeignKey(
        Order, on_delete=models.CASCADE, related_name="items", verbose_name="Замовлення"
    )
    product = models.ForeignKey(
        Product, on_delete=models.SET_NULL, null=True, verbose_name="Товар"
    )
    product_name = models.CharField("Назва товару", max_length=300)
    price = models.DecimalField("Ціна за од.", max_digits=10, decimal_places=2)
    quantity = models.PositiveIntegerField("Кількість")

    class Meta:
        verbose_name = "Позиція замовлення"
        verbose_name_plural = "Позиції замовлення"

    def __str__(self):
        return f"{self.product_name} ×{self.quantity}"

    def subtotal(self) -> Decimal:
        return (self.price or Decimal("0")) * (self.quantity or 0)