"""Auditoría documental NoSQL opcional (MongoDB / JSON Lines).

Complementa la base de datos relacional (MySQL 8.4 / SQLite) almacenando
eventos de auditoría operativa y resúmenes de cierre de jornada en formato
documental JSON (Criterio 3.1.2 y 3.1.4 de la Unidad 3).

El módulo es tolerante a fallos: si MongoDB no está configurado o no responde,
la operación transaccional principal nunca se interrumpe.
"""

import json
import logging
from pathlib import Path

from django.conf import settings
from django.utils import timezone

logger = logging.getLogger("ventas")


def construir_documento_evento(usuario, accion, detalle="", metadata=None):
    """Construye un documento JSON normalizado para auditoría NoSQL."""
    return {
        "timestamp": timezone.now().isoformat(),
        "servicio": "parque_safari",
        "usuario": getattr(usuario, "username", str(usuario)),
        "usuario_id": getattr(usuario, "id", None),
        "accion": accion,
        "detalle": detalle,
        "metadata": metadata or {},
    }


def registrar_evento_nosql(usuario, accion, detalle="", metadata=None):
    """Persiste un evento en MongoDB y/o archivo JSON Lines si está activo."""
    mongo_uri = getattr(settings, "MONGO_URI", "")
    jsonl_path = getattr(settings, "AUDIT_JSONL_PATH", "")

    if not mongo_uri and not jsonl_path:
        return False

    documento = construir_documento_evento(
        usuario=usuario,
        accion=accion,
        detalle=detalle,
        metadata=metadata,
    )
    registrado = False

    if jsonl_path:
        try:
            ruta = Path(jsonl_path)
            ruta.parent.mkdir(parents=True, exist_ok=True)
            with ruta.open("a", encoding="utf-8") as archivo:
                archivo.write(
                    json.dumps(documento, ensure_ascii=False) + "\n"
                )
            registrado = True
        except OSError as exc:
            logger.warning("No se pudo escribir auditoría JSONL: %s", exc)

    if mongo_uri:
        try:
            from pymongo import MongoClient

            db_name = getattr(settings, "MONGO_DB", "parque_safari_audit")
            with MongoClient(
                mongo_uri, serverSelectionTimeoutMS=2000
            ) as cliente:
                cliente[db_name]["eventos_auditoria"].insert_one(
                    dict(documento)
                )
            registrado = True
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "No se pudo enviar evento de auditoría a MongoDB: %s",
                exc,
            )

    return registrado
