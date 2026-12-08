from .models import Caja
<<<<<<< HEAD
=======
from .models import HistorialAccion
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
from .models import Jornada


def estado_operativo(request):
    """Datos de jornada y caja disponibles en todas las plantillas."""
    if not request.user.is_authenticated:
        return {}

    jornada = Jornada.activa()
<<<<<<< HEAD
    caja = Caja.activa_de(request.user)
=======
    # Si al usuario le quedó abierta la caja de un día anterior, esa es la
    # que debe cerrar primero.
    caja = Caja.pendiente_de(request.user) or Caja.activa_de(request.user)
    jornada_pendiente = Jornada.pendiente_anterior()
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a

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

<<<<<<< HEAD
    return {
        "rol_nombre": rol_nombre,
        "jornada_activa": jornada,
        "caja_activa": caja,
=======
    avisos = []
    mi_aviso = None
    if jornada_pendiente:
        detalle = f"Jornada {jornada_pendiente.fecha:%d-%m-%Y}"
        recibidos = (
            HistorialAccion.objects.filter(
                accion="Aviso de jornada sin cerrar", detalle=detalle
            )
            .select_related("usuario")
            .order_by("-fecha")
        )
        avisos = list(recibidos[:5])
        mi_aviso = next((a for a in avisos if a.usuario_id == request.user.id), None)

    return {
        "rol_nombre": rol_nombre,
        "avisos_jornada": avisos,
        "mi_aviso_jornada": mi_aviso,
        "jornada_activa": jornada,
        "caja_activa": caja,
        "jornada_pendiente": jornada_pendiente,
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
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