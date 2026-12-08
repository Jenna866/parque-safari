"""Genera un respaldo JSON verificado de los datos del sistema (HU-30).

Uso:
    python manage.py respaldar_bd
    python manage.py respaldar_bd --salida backups/mi_respaldo.json
"""

import json
from io import StringIO
from pathlib import Path

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.utils import timezone


class Command(BaseCommand):
    help = "Exporta un respaldo JSON verificado de usuarios, roles y ventas."

    def add_arguments(self, parser):
        parser.add_argument(
            "--salida",
            type=str,
            default="",
            help="Ruta del archivo JSON de salida (por defecto backups/).",
        )

    def handle(self, *args, **options):
        marca = timezone.localtime().strftime("%Y%m%d_%H%M%S")
        ruta_texto = options.get("salida", "").strip()

        if ruta_texto:
            destino = Path(ruta_texto)
        else:
            destino = (
                Path(settings.BASE_DIR)
                / "backups"
                / f"respaldo_parque_safari_{marca}.json"
            )

        destino.parent.mkdir(parents=True, exist_ok=True)

        buffer = StringIO()
        call_command(
            "dumpdata",
            "auth.group",
            "auth.user",
            "ventas",
            indent=2,
            stdout=buffer,
        )
        contenido = buffer.getvalue()

        # Verifica integridad sintáctica del JSON antes de confirmar éxito.
        registros = json.loads(contenido)
        destino.write_text(contenido, encoding="utf-8")

        self.stdout.write(
            self.style.SUCCESS(
                f"Respaldo generado en {destino} "
                f"({len(registros)} registros verificados)."
            )
        )
