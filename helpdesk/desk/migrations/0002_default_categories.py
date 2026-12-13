from django.db import migrations

DEFAULT_CATEGORIES = (
    "Техническая проблема",
    "Проблема с аккаунтом",
    "Ошибка программы",
    "Консультация",
    "Другое",
)


def create_categories(apps, schema_editor):
    category = apps.get_model("desk", "Category")
    for name in DEFAULT_CATEGORIES:
        category.objects.using(schema_editor.connection.alias).get_or_create(name=name)


class Migration(migrations.Migration):
    dependencies = [("desk", "0001_initial")]
    operations = [migrations.RunPython(create_categories, migrations.RunPython.noop)]
