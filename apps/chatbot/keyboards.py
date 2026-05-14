from aiogram.types import (
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)
from aiogram.utils.keyboard import InlineKeyboardBuilder


def main_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🗂 Каталог"), KeyboardButton(text="🛒 Кошик")],
            [KeyboardButton(text="👤 Кабінет"), KeyboardButton(text="🤖 Консультант")],
        ],
        resize_keyboard=True,
    )


def categories_kb(categories) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for cat in categories:
        builder.button(text=cat.name, callback_data=f"cat:{cat.id}")
    builder.adjust(2)
    return builder.as_markup()


def products_list_kb(products, category_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for p in products:
        stock = getattr(p, "total_stock", None)
        available = stock > 0 if stock is not None else True
        label = p.name if available else f"{p.name} (немає)"
        builder.button(text=label, callback_data=f"product:{p.id}")
    builder.button(text="◀️ До категорій", callback_data="back_to_cats")
    builder.adjust(1)
    return builder.as_markup()


def product_detail_kb(product_id: int, category_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="🛒 Додати в кошик", callback_data=f"add:{product_id}")
    builder.button(text="◀️ До товарів", callback_data=f"cat:{category_id}")
    builder.adjust(1)
    return builder.as_markup()


def cart_kb(items: list) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for item in items:
        builder.button(
            text=f"❌ {item['name']} ×{item['qty']}",
            callback_data=f"cart_del:{item['id']}",
        )
    builder.button(text="🛍 Оформити замовлення", callback_data="checkout")
    builder.button(text="🗑 Очистити кошик", callback_data="cart_clear")
    builder.adjust(1)
    return builder.as_markup()


def confirm_order_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Підтвердити", callback_data="order_confirm")
    builder.button(text="✏️ Змінити дані", callback_data="order_edit")
    builder.adjust(2)
    return builder.as_markup()


def orders_list_kb(orders) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for o in orders:
        date = o.created_at.strftime("%d.%m.%y")
        total = f"{o.total_price:,.0f}".replace(",", "\u00a0")
        builder.button(
            text=f"#{o.id} | {date} | {total} ₴ | {o.get_status_display()}",
            callback_data=f"order_detail:{o.id}",
        )
    builder.adjust(1)
    return builder.as_markup()


def order_detail_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="◀️ До списку замовлень", callback_data="my_orders")
    return builder.as_markup()


def profile_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="✏️ Редагувати профіль", callback_data="profile_edit")
    builder.button(text="📋 Мої замовлення", callback_data="my_orders")
    builder.adjust(1)
    return builder.as_markup()


def profile_edit_field_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="👤 Ім'я", callback_data="profile_set:name")
    builder.button(text="📞 Телефон", callback_data="profile_set:phone")
    builder.button(text="📍 Адреса", callback_data="profile_set:address")
    builder.button(text="📧 Email", callback_data="profile_set:email")
    builder.button(text="◀️ Назад", callback_data="profile_back")
    builder.adjust(2, 2, 1)
    return builder.as_markup()


def checkout_profile_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Використати мої дані", callback_data="checkout_use_profile")
    builder.button(text="✏️ Ввести вручну", callback_data="checkout_manual")
    builder.adjust(1)
    return builder.as_markup()


def consultant_cats_kb(categories) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="🔀 Будь-яка категорія", callback_data="consult_cat:0")
    for cat in categories:
        builder.button(text=cat.name, callback_data=f"consult_cat:{cat.id}")
    builder.adjust(1)
    return builder.as_markup()