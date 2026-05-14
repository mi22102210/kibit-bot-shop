import json
import logging
import urllib.request
from decimal import Decimal

from asgiref.sync import sync_to_async

logger = logging.getLogger(__name__)


@sync_to_async
def get_categories():
    from apps.catalog.models import Category
    return list(Category.objects.all().order_by("name"))


@sync_to_async
def get_products_by_category(category_id: int):
    from django.db.models import Sum
    from django.db.models.functions import Coalesce
    from apps.catalog.models import Product
    return list(
        Product.objects.filter(category_id=category_id, is_active=True)
        .select_related("category")
        .annotate(total_stock=Coalesce(Sum("variants__quantity"), 0))
        .order_by("title")
    )


@sync_to_async
def get_product(product_id: int):
    from django.db.models import DecimalField, ExpressionWrapper, F, Min, Sum, Value
    from django.db.models.functions import Coalesce
    from apps.catalog.models import Product
    _disc = ExpressionWrapper(
        F("variants__price") * (Value(100) - F("variants__discount")) / Value(100),
        output_field=DecimalField(max_digits=10, decimal_places=2),
    )
    try:
        p = (
            Product.objects.select_related("category")
            .annotate(
                min_price=Min(_disc),
                total_stock=Coalesce(Sum("variants__quantity"), 0),
            )
            .get(id=product_id, is_active=True)
        )
        return {
            "id": p.id,
            "name": p.title,
            "category_id": p.category_id or 0,
            "category_name": p.category.name if p.category else None,
            "description": p.description,
            "material": p.material,
            "gender": p.get_gender_display(),
            "price": p.min_price or Decimal("0"),
            "stock": p.total_stock,
            "image_path": str(p.image.path) if p.image else None,
        }
    except Product.DoesNotExist:
        return None


@sync_to_async
def filter_products(category_id: int, max_budget: Decimal) -> list:
    from django.db.models import DecimalField, ExpressionWrapper, F, Min, Sum, Value
    from django.db.models.functions import Coalesce
    from apps.catalog.models import Product, ProductVariant

    _fp = ExpressionWrapper(
        F("price") * (Value(100) - F("discount")) / Value(100),
        output_field=DecimalField(max_digits=10, decimal_places=2),
    )
    matching_ids = (
        ProductVariant.objects.annotate(final_p=_fp)
        .filter(final_p__lte=max_budget, quantity__gt=0)
        .values_list("product_id", flat=True)
        .distinct()
    )
    _disc = ExpressionWrapper(
        F("variants__price") * (Value(100) - F("variants__discount")) / Value(100),
        output_field=DecimalField(max_digits=10, decimal_places=2),
    )
    qs = (
        Product.objects.filter(is_active=True, id__in=matching_ids)
        .select_related("category")
        .annotate(
            min_price=Min(_disc),
            total_stock=Coalesce(Sum("variants__quantity"), 0),
        )
    )
    if category_id:
        qs = qs.filter(category_id=category_id)

    result = []
    for p in qs.order_by("min_price")[:10]:
        result.append({
            "id": p.id,
            "name": p.title,
            "category_name": p.category.name if p.category else None,
            "description": p.description,
            "material": p.material,
            "gender": p.get_gender_display(),
            "price": p.min_price or Decimal("0"),
            "stock": p.total_stock,
            "image_path": str(p.image.path) if p.image else None,
        })
    return result


@sync_to_async
def get_profile(user_id: int) -> dict:
    from apps.chatbot.models import UserProfile
    profile, _ = UserProfile.objects.get_or_create(telegram_user_id=user_id)
    return {
        "name": profile.name,
        "phone": profile.phone,
        "address": profile.address,
        "email": profile.email,
        "is_complete": bool(profile.name and profile.phone and profile.address),
    }


@sync_to_async
def update_profile_field(user_id: int, field: str, value: str) -> None:
    from apps.chatbot.models import UserProfile
    if field not in {"name", "phone", "address", "email"}:
        return
    UserProfile.objects.update_or_create(
        telegram_user_id=user_id,
        defaults={field: value},
    )


@sync_to_async
def upsert_session(user) -> None:
    from apps.chatbot.models import ChatSession
    ChatSession.objects.update_or_create(
        telegram_user_id=user.id,
        defaults={
            "username": user.username or "",
            "first_name": user.first_name or "",
            "last_name": user.last_name or "",
            "is_active": True,
        },
    )


@sync_to_async
def log_message(user_id: int, direction: str, text: str) -> None:
    from apps.chatbot.models import ChatSession, Message
    try:
        session = ChatSession.objects.get(telegram_user_id=user_id)
        Message.objects.create(session=session, direction=direction, text=text or "")
    except ChatSession.DoesNotExist:
        pass


@sync_to_async
def add_to_cart(user_id: int, product_id: int) -> tuple[int, bool]:
    from apps.catalog.models import Product
    from apps.orders.models import Cart, CartItem
    try:
        product = Product.objects.get(id=product_id, is_active=True)
    except Product.DoesNotExist:
        return 0, False

    variants_in_stock = list(product.variants.filter(quantity__gt=0))
    if not variants_in_stock:
        return 0, False

    min_price = min(v.final_price for v in variants_in_stock)
    total_qty = sum(v.quantity for v in variants_in_stock)

    cart, _ = Cart.objects.get_or_create(telegram_user_id=user_id)
    item, created = CartItem.objects.get_or_create(
        cart=cart,
        product_id=product_id,
        defaults={"price_snapshot": min_price},
    )

    new_qty = item.quantity if created else item.quantity + 1
    if total_qty > 0 and new_qty > total_qty:
        return item.quantity, False

    if not created:
        item.quantity = new_qty
        item.save()
    return item.quantity, True


@sync_to_async
def get_cart_data(user_id: int) -> dict:
    from apps.orders.models import Cart, CartItem
    try:
        cart = Cart.objects.get(telegram_user_id=user_id)
        items = list(CartItem.objects.filter(cart=cart).select_related("product"))
        return {
            "items": [
                {
                    "id": i.id,
                    "name": i.product.title,
                    "price": i.price_snapshot,
                    "qty": i.quantity,
                    "subtotal": i.subtotal(),
                }
                for i in items
            ],
            "total": sum(i.subtotal() for i in items),
        }
    except Cart.DoesNotExist:
        return {"items": [], "total": Decimal("0")}


@sync_to_async
def remove_cart_item(item_id: int) -> None:
    from apps.orders.models import CartItem
    CartItem.objects.filter(id=item_id).delete()


@sync_to_async
def clear_cart(user_id: int) -> None:
    from apps.orders.models import Cart, CartItem
    try:
        cart = Cart.objects.get(telegram_user_id=user_id)
        CartItem.objects.filter(cart=cart).delete()
    except Cart.DoesNotExist:
        pass


@sync_to_async
def create_order(user_id: int, name: str, phone: str, address: str):
    from django.conf import settings
    from apps.orders.models import Cart, CartItem, Order, OrderItem
    try:
        cart = Cart.objects.get(telegram_user_id=user_id)
        items = list(CartItem.objects.filter(cart=cart).select_related("product"))
        if not items:
            return None
        total = sum(i.subtotal() for i in items)
        order = Order.objects.create(
            telegram_user_id=user_id,
            name=name,
            phone=phone,
            address=address,
            total_price=total,
        )
        for i in items:
            OrderItem.objects.create(
                order=order,
                product=i.product,
                product_name=i.product.title,
                price=i.price_snapshot,
                quantity=i.quantity,
            )
        CartItem.objects.filter(cart=cart).delete()

        admin_chat_id = getattr(settings, "ADMIN_TELEGRAM_CHAT_ID", 0)
        if admin_chat_id:
            total_str = f"{total:,.2f}".replace(",", " ")
            text = (
                f"🛒 <b>Нове замовлення #{order.id}</b>\n\n"
                f"👤 {name}\n📞 {phone}\n📍 {address}\n\n"
                f"💰 Сума: <b>{total_str} ₴</b>"
            )
            notify_telegram_sync(settings.TELEGRAM_BOT_TOKEN, admin_chat_id, text)

        return order.id
    except Cart.DoesNotExist:
        return None


@sync_to_async
def get_user_orders(user_id: int) -> list:
    from apps.orders.models import Order
    return list(
        Order.objects.filter(telegram_user_id=user_id)
        .prefetch_related("items")
        .order_by("-created_at")[:10]
    )


@sync_to_async
def get_order_with_items(order_id: int, user_id: int):
    from apps.orders.models import Order
    try:
        order = Order.objects.prefetch_related("items").get(
            id=order_id, telegram_user_id=user_id
        )
        return {
            "id": order.id,
            "name": order.name,
            "phone": order.phone,
            "address": order.address,
            "status": order.status,
            "status_display": order.get_status_display(),
            "total": order.total_price,
            "created_at": order.created_at,
            "items": [
                {
                    "name": i.product_name,
                    "price": i.price,
                    "qty": i.quantity,
                    "subtotal": i.subtotal(),
                }
                for i in order.items.all()
            ],
        }
    except Order.DoesNotExist:
        return None


def notify_telegram_sync(token: str, chat_id: int, text: str) -> None:
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    data = json.dumps(
        {"chat_id": chat_id, "text": text, "parse_mode": "HTML"}
    ).encode()
    req = urllib.request.Request(
        url, data=data, headers={"Content-Type": "application/json"}
    )
    try:
        urllib.request.urlopen(req, timeout=5)
    except Exception as exc:
        logger.warning("Не вдалося надіслати Telegram-повідомлення: %s", exc)