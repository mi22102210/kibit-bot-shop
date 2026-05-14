# ShopBot

Інтернет-магазин одягу на базі Django + Telegram-бот на aiogram 3.

## Стек

| Компонент | Технологія |
|-----------|-----------|
| Backend | Django 5.0.4, PostgreSQL 16 |
| Telegram-бот | aiogram 3.4.1 |
| Адмін-панель | django-jazzmin |
| Зображення | Pillow |
| Оточення | Docker Compose |

## Вимоги

- Docker Desktop
- Docker Compose v2

## Запуск

### 1. Клонування репозиторію

```bash
git clone <repo-url>
cd project123
```

### 2. Налаштування змінних середовища

Скопіюйте приклад і заповніть значення:

```bash
cp .env.example .env
```

Відкрийте `.env` і заповніть:

```env
DEBUG=True
SECRET_KEY=your-secret-key-here

POSTGRES_DB=shopbot
POSTGRES_USER=shopbot_user
POSTGRES_PASSWORD=shopbot_pass
DATABASE_URL=postgresql://shopbot_user:shopbot_pass@db:5432/shopbot

ALLOWED_HOSTS=localhost,127.0.0.1

TELEGRAM_BOT_TOKEN=your-bot-token-from-botfather
ADMIN_TELEGRAM_CHAT_ID=your-telegram-id
```

- `TELEGRAM_BOT_TOKEN` — отримати у [@BotFather](https://t.me/BotFather)
- `ADMIN_TELEGRAM_CHAT_ID` — ваш Telegram ID (дізнатися через [@userinfobot](https://t.me/userinfobot)); адмін отримуватиме сповіщення про нові замовлення

### 3. Запуск контейнерів

```bash
docker compose up -d --build
```

### 4. Міграції та початкові дані

```bash
docker compose exec web python manage.py migrate
```

### 5. Створення адміністратора

```bash
docker compose exec web python manage.py createsuperuser
```

### 6. Статичні файли

```bash
docker compose exec web python manage.py collectstatic --noinput
```

## Доступ

| Ресурс | URL |
|--------|-----|
| Адмін-панель | http://localhost:8000/admin/ |
| Telegram-бот | знайти за іменем у Telegram |

## Зупинка

```bash
docker compose down
```

Для видалення бази даних разом із даними:

```bash
docker compose down -v
```

## Структура проекту

```
project123/
├── apps/
│   ├── catalog/        # Товари, категорії, варіанти
│   ├── orders/         # Кошик, замовлення
│   └── chatbot/        # Telegram-бот, профіль користувача
├── config/             # Налаштування Django
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
└── .env.example
```

## Функціонал бота

- **Каталог** — перегляд товарів за категоріями з фото, описом, ціною зі знижкою
- **Кошик** — додавання, видалення, оформлення замовлення
- **Особистий кабінет** — збереження імені, телефону, адреси доставки; при оформленні одна кнопка підтягує збережені дані
- **Консультант** — підбір товарів за категорією та бюджетом
- **Сповіщення адміна** — нове замовлення надходить у Telegram адміністратора

## Управління замовленнями

Адміністратор змінює статус замовлення в панелі — покупець автоматично отримує сповіщення в боті:

| Статус | Сповіщення |
|--------|-----------|
| Підтверджено | ✅ Замовлення підтверджено |
| Відправлено | 🚚 Замовлення відправлено |
| Доставлено | 📦 Замовлення доставлено |
| Скасовано | ❌ Замовлення скасовано |