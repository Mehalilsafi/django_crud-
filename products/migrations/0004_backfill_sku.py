from django.db import migrations


def fill_sku(apps, schema_editor):
    Product = apps.get_model("products", "Product")
    for product in Product.objects.filter(sku__isnull=True):
        product.sku = f"SKU-{product.pk:05d}"
        product.save(update_fields=["sku"])


class Migration(migrations.Migration):

    dependencies = [
        ("products", "0003_product_sku_alter_product_stock"),
    ]

    operations = [
        migrations.RunPython(fill_sku, migrations.RunPython.noop),
    ]