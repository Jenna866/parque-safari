from .models import Caja
from .models import Jornada


def estado_operativo(request):
    """Datos de jornada y caja disponibles en todas las plantillas."""
    if not request.user.is_authenticated:
        return {}

    jornada = Jornada.activa()
    caja = Caja.activa_de(request.user)

    grupos = set(
        request.user.groups.values_list("name", flat=True)
    )

    rol_nombre = next(
        (
            nombre
            for nombre in ["Administrador", "Cajero", "Mesero", "Cocina"]
            if nombre in grupos
        ),
        "Administrador" if request.user.is_superuser else "Sin rol",
    )

    return {
        "rol_nombre": rol_nombre,
        "jornada_activa": jornada,
        "caja_activa": caja,
        "es_admin": (
            request.user.is_superuser or "Administrador" in grupos
        ),
        "es_cajero": (
            request.user.is_superuser
            or "Cajero" in grupos
            or "Administrador" in grupos
        ),
        "es_mesero": (
            request.user.is_superuser
            or "Mesero" in grupos
            or "Administrador" in grupos
        ),
        "es_cocina": (
            request.user.is_superuser
            or "Cocina" in grupos
            or "Administrador" in grupos
        ),
    }