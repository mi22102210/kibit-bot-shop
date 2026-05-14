import decimal

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("orders", "0003_order_name_alter_order_telegram_user_id_and_more"),
        ("catalog", "0003_productvariant_and_more"),
    ]

    operations = [
        migrations.AddField(
            model_name="cartitem",
            name="price_snapshot",
            field=models.DecimalField(
                decimal_places=2,
                default=decimal.Decimal("0"),
                max_digits=10,
                verbose_name="Ціна на момент додавання",
            ),
        ),
    ]