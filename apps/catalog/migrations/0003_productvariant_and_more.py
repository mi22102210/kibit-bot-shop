import django.core.validators
import django.db.models.deletion
import django.utils.timezone
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("catalog", "0002_alter_category_options_alter_product_options_and_more"),
    ]

    operations = [
        # ── Category: add type + timestamps ──────────────────────────────
        migrations.AddField(
            model_name="category",
            name="category_type",
            field=models.CharField(
                choices=[
                    ("shoes", "Взуття"),
                    ("clothing", "Одяг"),
                    ("accessories", "Аксесуари"),
                ],
                default="clothing",
                max_length=20,
                verbose_name="Тип категорії",
            ),
        ),
        migrations.AddField(
            model_name="category",
            name="created_at",
            field=models.DateTimeField(
                auto_now_add=True,
                default=django.utils.timezone.now,
                verbose_name="Створено",
            ),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name="category",
            name="updated_at",
            field=models.DateTimeField(auto_now=True, verbose_name="Оновлено"),
        ),
        # ── Product: rename name→title, add fields, remove price/stock ───
        migrations.RenameField(
            model_name="product",
            old_name="name",
            new_name="title",
        ),
        migrations.AddField(
            model_name="product",
            name="material",
            field=models.CharField(
                blank=True, max_length=200, verbose_name="Матеріал"
            ),
        ),
        migrations.AddField(
            model_name="product",
            name="gender",
            field=models.CharField(
                choices=[
                    ("male", "Чоловічий"),
                    ("female", "Жіночий"),
                    ("unisex", "Унісекс"),
                    ("kids", "Дитячий"),
                ],
                default="unisex",
                max_length=10,
                verbose_name="Стать",
            ),
        ),
        migrations.RemoveField(model_name="product", name="price"),
        migrations.RemoveField(model_name="product", name="stock"),
        # ── ProductVariant: new model ─────────────────────────────────────
        migrations.CreateModel(
            name="ProductVariant",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                (
                    "created_at",
                    models.DateTimeField(
                        auto_now_add=True, verbose_name="Створено"
                    ),
                ),
                (
                    "updated_at",
                    models.DateTimeField(auto_now=True, verbose_name="Оновлено"),
                ),
                (
                    "size",
                    models.CharField(
                        choices=[
                            ("28", "28"), ("29", "29"), ("30", "30"),
                            ("31", "31"), ("31.5", "31.5"), ("32", "32"),
                            ("32.5", "32.5"), ("33", "33"), ("34", "34"),
                            ("34.5", "34.5"), ("35", "35"), ("35.5", "35.5"),
                            ("36", "36"), ("37", "37"), ("37.5", "37.5"),
                            ("38", "38"), ("38.5", "38.5"), ("39", "39"),
                            ("40", "40"), ("40.5", "40.5"), ("41", "41"),
                            ("42", "42"), ("42.5", "42.5"), ("43", "43"),
                            ("44", "44"), ("44.5", "44.5"), ("46", "46"),
                            ("47", "47"), ("48", "48"), ("48.5", "48.5"),
                            ("49.5", "49.5"),
                            ("XS", "XS"), ("S", "S"), ("M", "M"), ("L", "L"),
                            ("XL", "XL"), ("XXL", "XXL"), ("XXXL", "XXXL"),
                        ],
                        max_length=10,
                        verbose_name="Розмір",
                    ),
                ),
                (
                    "color",
                    models.CharField(max_length=100, verbose_name="Колір"),
                ),
                (
                    "price",
                    models.DecimalField(
                        decimal_places=2,
                        max_digits=10,
                        verbose_name="Ціна",
                    ),
                ),
                (
                    "discount",
                    models.PositiveSmallIntegerField(
                        default=0,
                        help_text="Від 0 до 100 %",
                        validators=[
                            django.core.validators.MaxValueValidator(100)
                        ],
                        verbose_name="Знижка (%)",
                    ),
                ),
                (
                    "quantity",
                    models.PositiveIntegerField(
                        default=0, verbose_name="Кількість"
                    ),
                ),
                (
                    "product",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="variants",
                        to="catalog.product",
                        verbose_name="Товар",
                    ),
                ),
            ],
            options={
                "verbose_name": "Варіант товару",
                "verbose_name_plural": "Варіанти товарів",
                "ordering": ["color", "size"],
                "unique_together": {("product", "size", "color")},
            },
        ),
    ]