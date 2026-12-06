from django.db import migrations


class Migration(migrations.Migration):
    """Renombra ComentarioPredefinido a ObservacionProducto (diagrama de clases)."""

    dependencies = [
        ("ventas", "0005_comentario_por_producto"),
    ]

    operations = [
        migrations.RenameModel(
            old_name="ComentarioPredefinido",
            new_name="ObservacionProducto",
        ),
        migrations.AlterModelOptions(
            name="observacionproducto",
            options={
                "ordering": ["producto__nombre", "texto"],
                "verbose_name": "observación de producto",
                "verbose_name_plural": "observaciones de producto",
            },
        ),
    ]
