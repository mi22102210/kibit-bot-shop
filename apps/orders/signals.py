from django.db.models.signals import pre_save
from django.dispatch import receiver


STATUS_MESSAGES = {
    "confirmed": "✅ Ваше замовлення <b>#{id}</b> підтверджено! Ми обробляємо його.",
    "shipped": "🚚 Ваше замовлення <b>#{id}</b> відправлено! Очікуйте на доставку.",
    "delivered": "📦 Ваше замовлення <b>#{id}</b> доставлено! Дякуємо за покупку 🎉",
    "cancelled": "❌ Ваше замовлення <b>#{id}</b> скасовано. Зв'яжіться з нами, якщо це помилка.",
}


@receiver(pre_save, sender="orders.Order")
def notify_user_on_status_change(sender, instance, **kwargs):
    if not instance.pk:
        return

    try:
        old = sender.objects.get(pk=instance.pk)
    except sender.DoesNotExist:
        return

    if old.status == instance.status:
        return

    template = STATUS_MESSAGES.get(instance.status)
    if not template or not instance.telegram_user_id:
        return

    from django.conf import settings
    from apps.chatbot.services import notify_telegram_sync

    token = getattr(settings, "TELEGRAM_BOT_TOKEN", None)
    if not token:
        return

    text = template.format(id=instance.id)
    notify_telegram_sync(token, instance.telegram_user_id, text)