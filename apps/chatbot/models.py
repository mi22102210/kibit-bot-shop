from django.db import models


class ChatSession(models.Model):
    telegram_user_id = models.BigIntegerField("Telegram ID", unique=True)
    username = models.CharField("Username", max_length=150, blank=True)
    first_name = models.CharField("Ім'я", max_length=150, blank=True)
    last_name = models.CharField("Прізвище", max_length=150, blank=True)
    is_active = models.BooleanField("Активний", default=True)
    created_at = models.DateTimeField("Початок сесії", auto_now_add=True)
    updated_at = models.DateTimeField("Остання активність", auto_now=True)

    class Meta:
        verbose_name = "Сесія чату"
        verbose_name_plural = "Сесії чату"
        ordering = ["-updated_at"]

    def __str__(self):
        return f"@{self.username or self.telegram_user_id}"


class Message(models.Model):
    class Direction(models.TextChoices):
        INCOMING = "in", "Вхідне"
        OUTGOING = "out", "Вихідне"

    session = models.ForeignKey(
        ChatSession,
        on_delete=models.CASCADE,
        related_name="messages",
        verbose_name="Сесія",
    )
    direction = models.CharField(
        "Напрямок", max_length=3, choices=Direction.choices
    )
    text = models.TextField("Текст повідомлення")
    created_at = models.DateTimeField("Надіслано", auto_now_add=True)

    class Meta:
        verbose_name = "Повідомлення"
        verbose_name_plural = "Повідомлення"
        ordering = ["created_at"]

    def __str__(self):
        return f"[{self.get_direction_display()}] {self.text[:60]}"


class UserProfile(models.Model):
    """Профіль користувача бота: контактні дані та адреса доставки."""

    telegram_user_id = models.BigIntegerField("Telegram ID", unique=True)
    name = models.CharField("Ім'я", max_length=200, blank=True)
    phone = models.CharField("Телефон", max_length=30, blank=True)
    address = models.TextField("Адреса доставки", blank=True)
    email = models.EmailField("Email", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Профіль користувача"
        verbose_name_plural = "Профілі користувачів"

    def __str__(self):
        return f"{self.name or 'Без імені'} (tg:{self.telegram_user_id})"

    @property
    def is_complete(self) -> bool:
        return bool(self.name and self.phone and self.address)