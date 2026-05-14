from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("chatbot", "0002_alter_chatsession_options_alter_message_options_and_more"),
    ]

    operations = [
        migrations.CreateModel(
            name="UserProfile",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("telegram_user_id", models.BigIntegerField(unique=True, verbose_name="Telegram ID")),
                ("name", models.CharField(blank=True, max_length=200, verbose_name="Ім'я")),
                ("phone", models.CharField(blank=True, max_length=30, verbose_name="Телефон")),
                ("address", models.TextField(blank=True, verbose_name="Адреса доставки")),
                ("email", models.EmailField(blank=True, verbose_name="Email")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={
                "verbose_name": "Профіль користувача",
                "verbose_name_plural": "Профілі користувачів",
            },
        ),
    ]