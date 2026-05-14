import logging
from decimal import Decimal, InvalidOperation
from html import escape

from aiogram import Router, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, FSInputFile, Message

from apps.chatbot.keyboards import (
    cart_kb,
    categories_kb,
    checkout_profile_kb,
    confirm_order_kb,
    consultant_cats_kb,
    main_kb,
    order_detail_kb,
    orders_list_kb,
    product_detail_kb,
    products_list_kb,
    profile_edit_field_kb,
    profile_kb,
)
from apps.chatbot.services import (
    add_to_cart,
    clear_cart,
    create_order,
    filter_products,
    get_cart_data,
    get_categories,
    get_order_with_items,
    get_product,
    get_products_by_category,
    get_profile,
    get_user_orders,
    log_message,
    remove_cart_item,
    update_profile_field,
    upsert_session,
)
from apps.chatbot.states import ConsultantFSM, OrderFSM, ProfileFSM

router = Router()
logger = logging.getLogger(__name__)

STATUS_EMOJI = {
    "new": "🆕",
    "confirmed": "✅",
    "shipped": "🚚",
    "delivered": "📦",
    "cancelled": "❌",
}



@router.message(Command("start"))
async def cmd_start(message: Message, state: FSMContext) -> None:
    await state.clear()
    await upsert_session(message.from_user)
    await message.answer(
        f"Привіт, <b>{message.from_user.full_name}</b>! 👋\n"
        "Ласкаво просимо до нашого магазину.\n\n"
        "Оберіть розділ у меню нижче:",
        parse_mode="HTML",
        reply_markup=main_kb(),
    )


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    await message.answer(
        "ℹ️ <b>Довідка</b>\n\n"
        "🗂 <b>Каталог</b> — переглянути товари за категоріями\n"
        "🛒 <b>Кошик</b> — ваші обрані товари\n"
        "👤 <b>Кабінет</b> — історія замовлень\n"
        "🤖 <b>Консультант</b> — підбір товару за бюджетом\n\n"
        "Команди:\n"
        "/start — головне меню\n"
        "/cancel — скасувати поточну дію\n"
        "/help — ця довідка",
        parse_mode="HTML",
        reply_markup=main_kb(),
    )


@router.message(Command("cancel"))
async def cmd_cancel(message: Message, state: FSMContext) -> None:
    current = await state.get_state()
    await state.clear()
    if current:
        await message.answer("Дію скасовано.", reply_markup=main_kb())
    else:
        await message.answer("Немає активної дії.", reply_markup=main_kb())



@router.message(F.text == "🗂 Каталог")
async def show_categories(message: Message) -> None:
    categories = await get_categories()
    if not categories:
        await message.answer("Категорії ще не додані.")
        return
    await message.answer("Оберіть категорію:", reply_markup=categories_kb(categories))


@router.callback_query(F.data == "back_to_cats")
async def back_to_categories(callback: CallbackQuery) -> None:
    await callback.answer()
    categories = await get_categories()
    try:
        await callback.message.edit_text(
            "Оберіть категорію:", reply_markup=categories_kb(categories)
        )
    except Exception:
        await callback.message.answer("Оберіть категорію:", reply_markup=categories_kb(categories))


@router.callback_query(F.data.startswith("cat:"))
async def show_products_in_category(callback: CallbackQuery) -> None:
    category_id = int(callback.data.split(":")[1])
    products = await get_products_by_category(category_id)
    if not products:
        await callback.answer("У цій категорії немає товарів.", show_alert=True)
        return
    await callback.answer()
    try:
        await callback.message.edit_text(
            f"Товарів: {len(products)}. Оберіть:",
            reply_markup=products_list_kb(products, category_id),
        )
    except Exception:
        await callback.message.answer(
            f"Товарів: {len(products)}. Оберіть:",
            reply_markup=products_list_kb(products, category_id),
        )


@router.callback_query(F.data.startswith("product:"))
async def show_product_detail(callback: CallbackQuery) -> None:
    product_id = int(callback.data.split(":")[1])
    product = await get_product(product_id)
    if not product:
        await callback.answer("Товар не знайдено.", show_alert=True)
        return

    await callback.answer()

    try:
        text = _product_card_from_dict(product)
        kb = product_detail_kb(product["id"], product["category_id"])

        if product["image_path"]:
            try:
                photo = FSInputFile(product["image_path"])
                await callback.message.delete()
                await callback.message.answer_photo(
                    photo=photo, caption=text, parse_mode="HTML", reply_markup=kb
                )
                return
            except Exception as exc:
                logger.warning("Помилка фото товару %s: %s", product_id, exc)

        try:
            await callback.message.edit_text(text, parse_mode="HTML", reply_markup=kb)
        except Exception:
            await callback.message.answer(text, parse_mode="HTML", reply_markup=kb)

    except Exception:
        logger.exception("Помилка відображення товару %s", product_id)
        await callback.message.answer("😔 Не вдалося завантажити товар. Спробуйте ще раз.")


def _product_card_from_dict(p: dict) -> str:
    """Картка товару з plain dict (get_product / filter_products)."""
    cat = f"  <i>({escape(p['category_name'])})</i>" if p.get("category_name") else ""
    desc = f"\n\n{escape(p['description'])}" if p.get("description") else ""
    material = f"\n🧵 {escape(p['material'])}" if p.get("material") else ""
    gender = f"\n👥 {escape(p['gender'])}" if p.get("gender") else ""
    stock_val = p.get("stock") or 0
    if stock_val == 0:
        stock = "❌ Немає в наявності"
    elif stock_val <= 5:
        stock = f"⚠️ Залишок: {stock_val} шт."
    else:
        stock = f"✅ В наявності: {stock_val} шт."
    price_val = p.get("price") or 0
    price_line = f"💰 <b>{_fmt(price_val)} ₴</b>" if price_val else "💰 <b>Ціна уточнюється</b>"
    return f"<b>{escape(p['name'])}</b>{cat}{material}{gender}{desc}\n\n{price_line}\n{stock}"



@router.message(F.text == "🛒 Кошик")
async def show_cart(message: Message) -> None:
    data = await get_cart_data(message.from_user.id)
    if not data["items"]:
        await message.answer("🛒 Ваш кошик порожній.")
        return
    await message.answer(
        _cart_text(data), parse_mode="HTML", reply_markup=cart_kb(data["items"])
    )


@router.callback_query(F.data.startswith("add:"))
async def handle_add_to_cart(callback: CallbackQuery) -> None:
    product_id = int(callback.data.split(":")[1])
    qty, ok = await add_to_cart(callback.from_user.id, product_id)
    if ok:
        await callback.answer(f"✅ Додано! У кошику: {qty} шт.")
    else:
        await callback.answer("❌ Товар відсутній або досягнуто максимум.", show_alert=True)


@router.callback_query(F.data.startswith("cart_del:"))
async def handle_remove_item(callback: CallbackQuery) -> None:
    await callback.answer("Видалено.")
    item_id = int(callback.data.split(":")[1])
    await remove_cart_item(item_id)
    data = await get_cart_data(callback.from_user.id)
    if not data["items"]:
        await callback.message.edit_text("🛒 Кошик порожній.")
    else:
        await callback.message.edit_text(
            _cart_text(data), parse_mode="HTML", reply_markup=cart_kb(data["items"])
        )


@router.callback_query(F.data == "cart_clear")
async def handle_clear_cart(callback: CallbackQuery) -> None:
    await callback.answer()
    await clear_cart(callback.from_user.id)
    await callback.message.edit_text("🛒 Кошик очищено.")


def _cart_text(data: dict) -> str:
    lines = ["🛒 <b>Ваш кошик:</b>\n"]
    for item in data["items"]:
        sub = _fmt(item["subtotal"])
        lines.append(f"• {item['name']} × {item['qty']} = <b>{sub} ₴</b>")
    total = _fmt(data["total"])
    lines.append(f"\n💰 <b>Разом: {total} ₴</b>")
    lines.append("\nНатисніть ❌ на товар, щоб видалити його.")
    return "\n".join(lines)



@router.callback_query(F.data == "checkout")
async def checkout_start(callback: CallbackQuery, state: FSMContext) -> None:
    data = await get_cart_data(callback.from_user.id)
    if not data["items"]:
        await callback.answer("Кошик порожній.", show_alert=True)
        return
    await callback.answer()
    await state.set_state(OrderFSM.waiting_name)
    profile = await get_profile(callback.from_user.id)
    if profile["is_complete"]:
        name = escape(profile["name"])
        phone = escape(profile["phone"])
        address = escape(profile["address"])
        await callback.message.answer(
            f"📦 <b>Оформлення замовлення</b>\n\n"
            f"Використати збережені дані?\n\n"
            f"👤 {name}\n📞 {phone}\n📍 {address}",
            parse_mode="HTML",
            reply_markup=checkout_profile_kb(),
        )
    else:
        await callback.message.answer(
            "📦 <b>Оформлення замовлення</b>\n\nКрок 1/3 — Введіть ваше ім'я:",
            parse_mode="HTML",
        )


@router.callback_query(OrderFSM.waiting_name, F.data == "checkout_use_profile")
async def checkout_use_profile(callback: CallbackQuery, state: FSMContext) -> None:
    profile = await get_profile(callback.from_user.id)
    await state.update_data(
        name=profile["name"],
        phone=profile["phone"],
        address=profile["address"],
    )
    cart = await get_cart_data(callback.from_user.id)
    lines = [
        "📋 <b>Підтвердіть замовлення:</b>\n",
        f"👤 Ім'я: {escape(profile['name'])}",
        f"📞 Телефон: {escape(profile['phone'])}",
        f"📍 Адреса: {escape(profile['address'])}",
        "\n<b>Склад замовлення:</b>",
    ]
    for item in cart["items"]:
        sub = _fmt(item["subtotal"])
        lines.append(f"  • {escape(item['name'])} × {item['qty']} = {sub} ₴")
    total = _fmt(cart["total"])
    lines.append(f"\n💰 <b>Разом: {total} ₴</b>")
    await state.set_state(OrderFSM.confirming)
    await callback.answer()
    await callback.message.edit_text(
        "\n".join(lines), parse_mode="HTML", reply_markup=confirm_order_kb()
    )


@router.callback_query(OrderFSM.waiting_name, F.data == "checkout_manual")
async def checkout_manual(callback: CallbackQuery) -> None:
    await callback.answer()
    await callback.message.answer("Крок 1/3 — Введіть ваше ім'я:")


@router.message(OrderFSM.waiting_name)
async def order_get_name(message: Message, state: FSMContext) -> None:
    name = message.text.strip()
    if len(name) < 2:
        await message.answer("Будь ласка, введіть коректне ім'я (мінімум 2 символи).")
        return
    await state.update_data(name=name)
    await state.set_state(OrderFSM.waiting_phone)
    await message.answer(
        f"Дякую, <b>{name}</b>!\n\n"
        "Крок 2/3 — Введіть ваш номер телефону:",
        parse_mode="HTML",
    )


@router.message(OrderFSM.waiting_phone)
async def order_get_phone(message: Message, state: FSMContext) -> None:
    phone = message.text.strip()
    if len(phone) < 7:
        await message.answer("Будь ласка, введіть коректний номер телефону.")
        return
    await state.update_data(phone=phone)
    await state.set_state(OrderFSM.waiting_address)
    await message.answer("Крок 3/3 — Введіть адресу доставки\n(місто, вулиця, будинок, квартира):")


@router.message(OrderFSM.waiting_address)
async def order_get_address(message: Message, state: FSMContext) -> None:
    address = message.text.strip()
    if len(address) < 5:
        await message.answer("Будь ласка, введіть повну адресу доставки.")
        return
    await state.update_data(address=address)
    fsm_data = await state.get_data()
    cart = await get_cart_data(message.from_user.id)

    lines = [
        "📋 <b>Підтвердіть замовлення:</b>\n",
        f"👤 Ім'я: {fsm_data['name']}",
        f"📞 Телефон: {fsm_data['phone']}",
        f"📍 Адреса: {fsm_data['address']}",
        "\n<b>Склад замовлення:</b>",
    ]
    for item in cart["items"]:
        sub = _fmt(item["subtotal"])
        lines.append(f"  • {item['name']} × {item['qty']} = {sub} ₴")
    total = _fmt(cart["total"])
    lines.append(f"\n💰 <b>Разом: {total} ₴</b>")

    await state.set_state(OrderFSM.confirming)
    await message.answer(
        "\n".join(lines), parse_mode="HTML", reply_markup=confirm_order_kb()
    )


@router.callback_query(OrderFSM.confirming, F.data == "order_confirm")
async def order_confirm(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    fsm_data = await state.get_data()
    order_id = await create_order(
        user_id=callback.from_user.id,
        name=fsm_data["name"],
        phone=fsm_data["phone"],
        address=fsm_data["address"],
    )
    await state.clear()
    if order_id:
        await callback.message.edit_text(
            f"✅ Замовлення <b>#{order_id}</b> оформлено!\n\n"
            f"👤 {fsm_data['name']}\n"
            f"📞 {fsm_data['phone']}\n"
            f"📍 {fsm_data['address']}\n\n"
            "Ми зв'яжемося з вами найближчим часом. Дякуємо! 🎉",
            parse_mode="HTML",
        )
    else:
        await callback.message.edit_text("❌ Помилка: кошик порожній.")


@router.callback_query(OrderFSM.confirming, F.data == "order_edit")
async def order_edit(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    await state.set_state(OrderFSM.waiting_name)
    await callback.message.answer("Введіть ім'я заново:", parse_mode="HTML")



def _profile_text(profile: dict) -> str:
    name = escape(profile["name"]) if profile["name"] else "—"
    phone = escape(profile["phone"]) if profile["phone"] else "—"
    address = escape(profile["address"]) if profile["address"] else "—"
    email = escape(profile["email"]) if profile["email"] else "—"
    return (
        "👤 <b>Особистий кабінет</b>\n\n"
        f"Ім'я: <b>{name}</b>\n"
        f"📞 Телефон: <b>{phone}</b>\n"
        f"📍 Адреса доставки: <b>{address}</b>\n"
        f"📧 Email: <b>{email}</b>"
    )


@router.message(F.text == "👤 Кабінет")
async def show_cabinet(message: Message) -> None:
    profile = await get_profile(message.from_user.id)
    await message.answer(
        _profile_text(profile),
        parse_mode="HTML",
        reply_markup=profile_kb(),
    )


@router.callback_query(F.data == "profile_edit")
async def profile_edit(callback: CallbackQuery) -> None:
    await callback.answer()
    await callback.message.edit_text(
        "Оберіть поле для редагування:",
        reply_markup=profile_edit_field_kb(),
    )


@router.callback_query(F.data.startswith("profile_set:"))
async def profile_set_field(callback: CallbackQuery, state: FSMContext) -> None:
    field = callback.data.split(":")[1]
    labels = {
        "name": "ваше ім'я та прізвище",
        "phone": "номер телефону",
        "address": "адресу доставки (місто, вулиця, будинок, квартира)",
        "email": "email-адресу",
    }
    await callback.answer()
    await state.update_data(profile_field=field)
    await state.set_state(ProfileFSM.editing_field)
    await callback.message.answer(f"Введіть {labels.get(field, field)}:")


@router.message(ProfileFSM.editing_field)
async def profile_save_field(message: Message, state: FSMContext) -> None:
    fsm_data = await state.get_data()
    field = fsm_data.get("profile_field", "")
    value = message.text.strip()
    if not value:
        await message.answer("Значення не може бути порожнім. Введіть ще раз:")
        return
    await update_profile_field(message.from_user.id, field, value)
    await state.clear()
    profile = await get_profile(message.from_user.id)
    await message.answer(
        f"✅ Збережено!\n\n{_profile_text(profile)}",
        parse_mode="HTML",
        reply_markup=profile_kb(),
    )


@router.callback_query(F.data == "profile_back")
async def profile_back(callback: CallbackQuery) -> None:
    await callback.answer()
    profile = await get_profile(callback.from_user.id)
    await callback.message.edit_text(
        _profile_text(profile),
        parse_mode="HTML",
        reply_markup=profile_kb(),
    )


@router.callback_query(F.data == "my_orders")
async def my_orders_callback(callback: CallbackQuery) -> None:
    await callback.answer()
    orders = await get_user_orders(callback.from_user.id)
    if not orders:
        try:
            await callback.message.edit_text(
                "📋 У вас ще немає замовлень.\nПерейдіть до каталогу і зробіть перше замовлення! 🛍",
            )
        except Exception:
            await callback.message.answer(
                "📋 У вас ще немає замовлень.\nПерейдіть до каталогу і зробіть перше замовлення! 🛍",
            )
        return
    try:
        await callback.message.edit_text(
            f"📋 <b>Ваші замовлення</b> ({len(orders)} шт.):",
            parse_mode="HTML",
            reply_markup=orders_list_kb(orders),
        )
    except Exception:
        await callback.message.answer(
            f"📋 <b>Ваші замовлення</b> ({len(orders)} шт.):",
            parse_mode="HTML",
            reply_markup=orders_list_kb(orders),
        )


@router.callback_query(F.data.startswith("order_detail:"))
async def show_order_detail(callback: CallbackQuery) -> None:
    order_id = int(callback.data.split(":")[1])
    order = await get_order_with_items(order_id, callback.from_user.id)
    if not order:
        await callback.answer("Замовлення не знайдено.", show_alert=True)
        return

    await callback.answer()

    emoji = STATUS_EMOJI.get(order["status"], "•")
    date = order["created_at"].strftime("%d.%m.%Y %H:%M")
    total = _fmt(order["total"])

    lines = [
        f"📋 <b>Замовлення #{order['id']}</b>\n",
        f"📅 Дата: {date}",
        f"👤 Ім'я: {order['name']}",
        f"📞 Телефон: {order['phone']}",
        f"📍 Адреса: {order['address']}",
        f"📊 Статус: {emoji} <b>{order['status_display']}</b>\n",
        "<b>Склад замовлення:</b>",
    ]
    for item in order["items"]:
        sub = _fmt(item["subtotal"])
        price = _fmt(item["price"])
        lines.append(f"  • {item['name']} × {item['qty']} ({price} ₴) = <b>{sub} ₴</b>")
    lines.append(f"\n💰 <b>Разом: {total} ₴</b>")

    await callback.message.edit_text(
        "\n".join(lines), parse_mode="HTML", reply_markup=order_detail_kb()
    )



@router.message(F.text == "🤖 Консультант")
async def consultant_start(message: Message, state: FSMContext) -> None:
    categories = await get_categories()
    await state.set_state(ConsultantFSM.waiting_category)
    await message.answer(
        "🤖 <b>Консультант</b>\n\n"
        "Я допоможу підібрати товар під ваші потреби!\n\n"
        "Крок 1/2 — Оберіть бажану категорію:",
        parse_mode="HTML",
        reply_markup=consultant_cats_kb(categories),
    )


@router.callback_query(ConsultantFSM.waiting_category, F.data.startswith("consult_cat:"))
async def consultant_got_category(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    category_id = int(callback.data.split(":")[1])
    await state.update_data(category_id=category_id)
    await state.set_state(ConsultantFSM.waiting_budget)
    await callback.message.edit_text(
        "Крок 2/2 — Введіть максимальний бюджет у гривнях\n"
        "(наприклад: <b>500</b>):",
        parse_mode="HTML",
    )


@router.message(ConsultantFSM.waiting_budget)
async def consultant_got_budget(message: Message, state: FSMContext) -> None:
    try:
        budget = Decimal(message.text.strip().replace(",", ".").replace(" ", ""))
        if budget <= 0:
            raise ValueError
    except (InvalidOperation, ValueError):
        await message.answer(
            "Введіть коректну суму, наприклад: <b>500</b>", parse_mode="HTML"
        )
        return

    fsm_data = await state.get_data()
    category_id = fsm_data.get("category_id", 0)
    budget_str = _fmt(budget, decimals=0)

    try:
        products = await filter_products(category_id, budget)

        if not products:
            await state.clear()
            await message.answer(
                f"😔 На жаль, за вашими параметрами (до {budget_str} ₴) товарів не знайдено.\n"
                "Спробуйте збільшити бюджет або оберіть іншу категорію.",
                reply_markup=main_kb(),
            )
            return

        await message.answer(f"🎯 Знайдено {len(products)} товарів до {budget_str} ₴:")

        for p in products:
            text = _product_card_from_dict(p)
            if p["image_path"]:
                try:
                    photo = FSInputFile(p["image_path"])
                    await message.answer_photo(photo=photo, caption=text, parse_mode="HTML")
                    continue
                except Exception as exc:
                    logger.warning("Помилка фото товару %s: %s", p["id"], exc)
            await message.answer(text, parse_mode="HTML")

        await state.clear()
        await message.answer(
            "Сподіваюся, щось підійшло! Звертайтеся ще 😊",
            reply_markup=main_kb(),
        )

    except Exception:
        logger.exception("Помилка в consultant_got_budget (budget=%s, cat=%s)", budget, category_id)
        await state.clear()
        await message.answer(
            "😔 Сталася внутрішня помилка. Спробуйте пізніше.",
            reply_markup=main_kb(),
        )



def _fmt(value, decimals: int = 2) -> str:
    return f"{value:,.{decimals}f}".replace(",", "\u00a0")