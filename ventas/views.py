<<<<<<< HEAD
import csv
import json
import logging
import re
=======
import json
import logging
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
from datetime import date
from datetime import timedelta

from django.contrib import messages
<<<<<<< HEAD
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import Group
from django.contrib.auth.models import User
from django.db import connection
from django.db import transaction
from django.db.models import Count
from django.db.models import ExpressionWrapper
from django.db.models import F
from django.db.models import IntegerField
from django.db.models import Q
from django.db.models import Sum
from django.http import HttpResponse
from django.http import JsonResponse
=======
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.views import PasswordChangeView
from django.urls import reverse_lazy
from django.contrib.auth.models import Group
from django.contrib.auth.models import User
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count
from django.db.models import F
from django.db.models import Q
from django.db.models import Sum
from django.db.models.functions import TruncDate
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
from django.shortcuts import get_object_or_404
from django.shortcuts import redirect
from django.shortcuts import render
from django.utils import timezone

from .decorators import requiere_cualquier_grupo
from .decorators import requiere_grupo
<<<<<<< HEAD
from .forms import CambioContrasenaSeguroForm
=======
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
from .forms import CategoriaForm
from .forms import CierreCajaForm
from .forms import ClienteInternoForm
from .forms import ObservacionProductoForm
from .forms import ConvenioForm
from .forms import MenuProductoForm
from .forms import MesaForm
from .forms import MovimientoCajaForm
from .forms import ProductoForm
from .forms import PuntoImpresionForm
from .forms import PuntoVentaForm
from .forms import UsuarioEditarForm
from .forms import UsuarioForm
from .models import Caja
from .templatetags.formato import pesos
from .models import Categoria
from .models import CierreCaja
from .models import ClienteInterno
from .models import ObservacionProducto
from .models import Convenio
from .models import DetalleVenta
from .models import HistorialAccion
from .models import Jornada
from .models import MenuProducto
from .models import Mesa
<<<<<<< HEAD
=======
from .models import OcupacionMesa
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
from .models import MovimientoCaja
from .models import Pago
from .models import PerfilUsuario
from .models import Producto
from .models import PuntoImpresion
from .models import PuntoVenta
from .models import Ticket
from .models import Venta
<<<<<<< HEAD
from .nosql_audit import registrar_evento_nosql
=======
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a

registro = logging.getLogger("ventas")


# ===================================================================
# UTILIDADES INTERNAS
# ===================================================================


def _es_admin(usuario):
    return usuario.is_superuser or usuario.groups.filter(
        name="Administrador"
    ).exists()


def _solo_mesero(usuario):
    """True si el usuario es mesero y no tiene un rol que maneje caja."""
    if usuario.is_superuser:
        return False
    grupos = set(usuario.groups.values_list("name", flat=True))
    return "Mesero" in grupos and not grupos & {"Administrador", "Cajero"}


<<<<<<< HEAD
def _historial(usuario, accion, detalle="", metadata=None):
    HistorialAccion.registrar(usuario, accion, detalle)
    registrar_evento_nosql(usuario, accion, detalle, metadata=metadata)


def _mismo_dia_anio_anterior(fecha):
    """Devuelve la misma fecha del año anterior manejando años bisiestos."""
    try:
        return fecha.replace(year=fecha.year - 1)
    except ValueError:
        return fecha.replace(year=fecha.year - 1, day=28)


def _parsear_fecha(texto, defecto):
    if not texto:
        return defecto
    try:
        return date.fromisoformat(texto.strip())
    except ValueError:
        return defecto


def _sanitizar_csv(valor):
    """Previene CSV Formula Injection en planillas de cálculo."""
    texto = "" if valor is None else str(valor)
    if texto and texto[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + texto
    return texto
=======
def _historial(usuario, accion, detalle=""):
    HistorialAccion.registrar(usuario, accion, detalle)


def _es_de_jornada_anterior(venta):
    return venta.jornada.fecha < timezone.localdate()


def _aviso_pedido_anterior(venta):
    return (
        f"El pedido {venta.codigo} es de la jornada del "
        f"{venta.jornada.fecha:%d-%m-%Y}, que no se cerró. Un pedido de un día "
        "anterior no se cobra en la caja de hoy: el administrador lo anula al "
        "cerrar esa jornada."
    )
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a


def _contexto_caja(request):
    """Devuelve (jornada, caja) o mensajes de error si falta algo."""
    jornada = Jornada.activa()
    if jornada is None:
        messages.warning(
            request,
            "No hay una jornada de ventas abierta. "
            "El primer cajero debe abrir la jornada y su caja.",
        )
        return None, None

    caja = Caja.activa_de(request.user)
    if caja is None:
        messages.warning(
            request,
            "Debes abrir tu caja antes de continuar.",
        )
        return jornada, None

    return jornada, caja


def _ticket_para(tipo, punto_venta):
    """Busca la impresora configurada para un tipo de ticket."""
    return (
        PuntoImpresion.objects.filter(tipo=tipo, activo=True)
        .filter(Q(punto_venta=punto_venta) | Q(punto_venta__isnull=True))
        .order_by("id")
        .first()
    )


<<<<<<< HEAD
def _generar_tickets(venta):
    """Genera tickets de cocina, barra y comprobante de cliente."""
    tipos = []
    if venta.requiere_cocina:
        tipos.append("cocina")
    if venta.requiere_barra:
        tipos.append("barra")
    tipos.append("cliente")

    creados = []
    for tipo in tipos:
        creados.append(
            Ticket.objects.create(
                venta=venta,
                tipo=tipo,
                punto_impresion=_ticket_para(
                    tipo,
                    venta.punto_venta,
                ),
=======
def _generar_tickets(venta, detalles=None, con_cliente=True):
    """Genera tickets de cocina, barra y comprobante de cliente.

    Con «detalles» solo se consideran esas líneas (productos agregados a
    un pedido abierto): así cocina recibe solo lo nuevo.
    """
    if detalles is None:
        detalles = list(venta.detalles.select_related("producto"))
    cocina = [d for d in detalles if d.producto.tipo == "elaboracion"]
    barra = [d for d in detalles if d.producto.tipo == "terminado"]

    creados = []
    for tipo, lineas in (("cocina", cocina), ("barra", barra)):
        if not lineas:
            continue
        ticket = Ticket.objects.create(
            venta=venta,
            tipo=tipo,
            punto_impresion=_ticket_para(tipo, venta.punto_venta),
        )
        DetalleVenta.objects.filter(
            id__in=[d.id for d in lineas]
        ).update(ticket=ticket)
        creados.append(ticket)
    if con_cliente:
        creados.append(
            Ticket.objects.create(
                venta=venta,
                tipo="cliente",
                punto_impresion=_ticket_para("cliente", venta.punto_venta),
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
            )
        )
    return creados


# ===================================================================
# INICIO
# ===================================================================


<<<<<<< HEAD
def health_check(request):
    """Endpoint de monitoreo y salud del servicio (Criterio 3.1.4)."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
        return JsonResponse(
            {
                "status": "ok",
                "service": "parque-safari",
                "database": "ok",
                "timestamp": timezone.now().isoformat(),
            },
            status=200,
        )
    except Exception:  # noqa: BLE001
        registro.exception("Falla en chequeo de salud de base de datos")
        return JsonResponse(
            {
                "status": "error",
                "service": "parque-safari",
                "database": "error",
                "timestamp": timezone.now().isoformat(),
            },
            status=503,
        )


@login_required
def mi_perfil(request):
    """Perfil del usuario autenticado (HU-02)."""
    perfil, _ = PerfilUsuario.objects.get_or_create(usuario=request.user)
    ultimas_acciones = HistorialAccion.objects.filter(
        usuario=request.user
    ).order_by("-fecha")[:10]
    return render(
        request,
        "ventas/perfil.html",
        {
            "perfil": perfil,
            "ultimas_acciones": ultimas_acciones,
        },
    )


@login_required
def cambiar_contrasena(request):
    """Cambio seguro de contraseña del usuario autenticado (HU-02)."""
    if request.method == "POST":
        form = CambioContrasenaSeguroForm(request.user, request.POST)
        if form.is_valid():
            usuario = form.save()
            update_session_auth_hash(request, usuario)
            _historial(
                request.user,
                "Cambio de contraseña",
                f"Contraseña actualizada por {usuario.username}",
            )
            registro.info(
                "Usuario %s actualizó su contraseña", usuario.username
            )
            messages.success(
                request,
                "Tu contraseña se actualizó correctamente.",
            )
            return redirect("mi_perfil")
    else:
        form = CambioContrasenaSeguroForm(request.user)

    return render(
        request,
        "ventas/formulario.html",
        {
            "form": form,
            "titulo": "Cambiar contraseña",
            "subtitulo": "Mínimo 8 caracteres, sin contraseñas comunes ni solo números",
            "volver_url": "mi_perfil",
            "boton": "Actualizar contraseña",
        },
    )


=======
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
@login_required
def inicio(request):
    jornada = Jornada.activa()
    caja = Caja.activa_de(request.user)

    ventas_hoy = Venta.objects.none()
    resumen = {"cantidad": 0, "total": 0}

    if jornada:
        ventas_hoy = Venta.objects.filter(
            jornada=jornada,
            estado="pagada",
        )
        resumen = ventas_hoy.aggregate(
            total=Sum("total"),
            cantidad=Count("id"),
        )
        resumen["total"] = resumen["total"] or 0

    mesas_ocupadas = Mesa.objects.filter(estado="ocupada").count()
    mesas_disponibles = Mesa.objects.filter(
        estado="disponible",
        habilitada=True,
    ).count()

    tickets_pendientes = Ticket.objects.filter(
        atendido=False,
        venta__jornada=jornada,
    ).exclude(tipo="cliente").count() if jornada else 0

    return render(
        request,
        "ventas/inicio.html",
        {
            "jornada": jornada,
            "caja": caja,
            "resumen": resumen,
            "mesas_ocupadas": mesas_ocupadas,
            "mesas_disponibles": mesas_disponibles,
            "tickets_pendientes": tickets_pendientes,
        },
    )


# ===================================================================
<<<<<<< HEAD
=======
# CUENTA DE USUARIO (REQ-02)
# ===================================================================


class CambioContrasenaForm(PasswordChangeForm):
    """Formulario de Django con el estilo de los demás formularios."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["old_password"].label = "Contraseña actual"
        self.fields["new_password1"].label = "Contraseña nueva"
        self.fields["new_password2"].label = "Repite la contraseña nueva"
        for campo in self.fields.values():
            campo.widget.attrs["class"] = "form-control form-control-lg"


class CambiarContrasenaView(PasswordChangeView):
    """Cada usuario cambia su propia contraseña y queda en el historial."""

    form_class = CambioContrasenaForm
    template_name = "ventas/formulario.html"
    success_url = reverse_lazy("inicio")
    extra_context = {
        "titulo": "Cambiar mi contraseña",
        "boton": "Cambiar contraseña",
        "volver_url": "inicio",
    }

    def form_valid(self, form):
        respuesta = super().form_valid(form)
        _historial(self.request.user, "Cambio de contraseña")
        messages.success(self.request, "Tu contraseña se cambió correctamente.")
        return respuesta


# ===================================================================
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
# JORNADA Y CAJA
# ===================================================================


@requiere_cualquier_grupo("Administrador", "Cajero")
def abrir_caja(request):
    jornada = Jornada.activa()
    caja = Caja.activa_de(request.user)

    if caja:
        messages.info(request, "Tu caja ya está abierta.")
        return redirect("inicio")

<<<<<<< HEAD
=======
    # No se abre un día nuevo mientras el anterior siga abierto: primero se
    # resuelven sus pedidos y cajas, y el administrador cierra esa jornada.
    pendiente = Jornada.pendiente_anterior()
    if pendiente:
        messages.error(
            request,
            f"La jornada del {pendiente.fecha:%d-%m-%Y} no se cerró. Avisa al "
            "administrador con el botón «Avisar al administrador»; cuando él la "
            "cierre, podrás abrir tu caja.",
        )
        return redirect("inicio")

    # La jornada de hoy ya fue cerrada por el administrador: no se abren cajas.
    if Jornada.objects.filter(
        fecha=timezone.localdate(), abierta=False
    ).exists():
        messages.error(
            request,
            "La jornada de hoy ya fue cerrada por el administrador. "
            "No se pueden abrir cajas hasta mañana.",
        )
        return redirect("inicio")

    # Una caja por persona al día: si ya la cerró hoy, no abre otra.
    if jornada and Caja.objects.filter(
        usuario=request.user, jornada=jornada, abierta=False
    ).exists():
        messages.error(
            request,
            "Ya cerraste tu caja hoy. Solo se abre una caja por persona al "
            "día; si hace falta seguir vendiendo, habla con el administrador.",
        )
        return redirect("inicio")

>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
    if request.method == "POST":
        monto_texto = request.POST.get("monto_inicial", "").strip()

        try:
            monto_inicial = int(monto_texto)
        except ValueError:
            messages.error(
                request,
                "El monto inicial debe ser un número entero.",
            )
            return render(
                request,
                "ventas/caja_abrir.html",
                {"jornada": jornada},
            )

        if monto_inicial < 0:
            messages.error(
                request,
                "El monto inicial no puede ser negativo.",
            )
            return render(
                request,
                "ventas/caja_abrir.html",
                {"jornada": jornada},
            )

        if monto_inicial > 5000000:
            messages.error(
                request,
                "El monto inicial supera el máximo permitido.",
            )
            return render(
                request,
                "ventas/caja_abrir.html",
                {"jornada": jornada},
            )

        with transaction.atomic():
            if jornada is None:
<<<<<<< HEAD
                if Jornada.objects.filter(
                    fecha=timezone.localdate(),
                    abierta=False,
                ).exists():
                    messages.error(
                        request,
                        "La jornada de hoy ya fue cerrada. No es posible "
                        "abrir una nueva caja en la misma fecha.",
                    )
                    return redirect("inicio")
=======
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
                jornada = Jornada.objects.create(
                    fecha=timezone.localdate(),
                    usuario_apertura=request.user,
                )
                _historial(
                    request.user,
                    "Apertura de jornada",
                    f"Jornada {jornada.fecha}",
                )

            Caja.objects.create(
                usuario=request.user,
                jornada=jornada,
                monto_inicial=monto_inicial,
            )
            _historial(
                request.user,
                "Apertura de caja",
                f"Monto inicial ${monto_inicial}",
            )

        messages.success(
            request,
            "Caja abierta correctamente. "
            f"Efectivo inicial: ${monto_inicial}.",
        )
        return redirect("nueva_venta")

    return render(
        request,
        "ventas/caja_abrir.html",
        {"jornada": jornada},
    )


@requiere_cualquier_grupo("Administrador", "Cajero")
def cerrar_caja(request):
<<<<<<< HEAD
    jornada, caja = _contexto_caja(request)

    if caja is None:
        return redirect("abrir_caja")
=======
    # Primero la caja que quedó abierta en un día anterior, si existe.
    caja = Caja.pendiente_de(request.user) or Caja.activa_de(request.user)
    if caja is None:
        _contexto_caja(request)
        return redirect("abrir_caja")
    jornada = caja.jornada
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a

    esperado = caja.efectivo_esperado()

    # Pedidos de mesa sin cobrar: no bloquean el cierre de la caja,
    # pero se avisa que quedan pendientes para el siguiente cajero.
    pendientes = list(
        Venta.objects.filter(jornada=jornada, estado="abierta")
        .select_related("mesa")
        .order_by("fecha")
    )
    mesas_pendientes = ", ".join(
        v.mesa.codigo if v.mesa else v.codigo for v in pendientes
    )

    if request.method == "POST":
        form = CierreCajaForm(request.POST)

        if form.is_valid():
            cierre = form.save(commit=False)
            cierre.caja = caja
            cierre.monto_contado = cierre.calcular_monto_contado()
            cierre.monto_esperado = esperado
            cierre.diferencia = cierre.monto_contado - esperado

            with transaction.atomic():
                cierre.save()
                caja.abierta = False
                caja.fecha_cierre = timezone.now()
                caja.save(update_fields=["abierta", "fecha_cierre"])

                _historial(
                    request.user,
                    "Cierre de caja",
                    (
                        f"Esperado ${esperado} / "
                        f"contado ${cierre.monto_contado} / "
                        f"diferencia ${cierre.diferencia}"
                    ),
                )

<<<<<<< HEAD
            if _es_admin(request.user):
                messages.success(
                    request,
                    "Caja cerrada. Diferencia de cuadratura: "
                    f"{pesos(cierre.diferencia)}.",
                )
            else:
                messages.success(
                    request,
                    "Caja cerrada correctamente. "
                    f"Monto contado registrado: {pesos(cierre.monto_contado)}.",
                )
=======
            messages.success(
                request,
                "Caja cerrada. Diferencia de cuadratura: "
                f"{pesos(cierre.diferencia)}.",
            )
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
            if pendientes:
                messages.warning(
                    request,
                    f"Quedan {len(pendientes)} pedido(s) de mesa sin cobrar "
                    f"({mesas_pendientes}). Quedarán pendientes para el "
                    "siguiente cajero.",
                )
            return redirect("comprobante_cierre", cierre_id=cierre.id)
    else:
        form = CierreCajaForm()

    movimientos = caja.movimientos.all()

    return render(
        request,
        "ventas/caja_cerrar.html",
        {
            "form": form,
            "caja": caja,
            # Cierre ciego: el cajero cuenta sin ver el monto esperado, para
            # que no pueda ajustar el conteo. Solo el administrador lo ve.
            "cierre_ciego": not _es_admin(request.user),
            "pendientes": pendientes,
            "mesas_pendientes": mesas_pendientes,
            "esperado": esperado,
            "movimientos": movimientos,
            "total_ventas": caja.total_ventas(),
            "total_efectivo": caja.total_efectivo(),
        },
    )


@requiere_cualquier_grupo("Administrador", "Cajero")
def comprobante_cierre(request, cierre_id):
<<<<<<< HEAD
    cierre = get_object_or_404(
        CierreCaja.objects.select_related(
            "caja",
            "caja__usuario",
            "caja__jornada",
        ),
        id=cierre_id,
    )
    if (
        not _es_admin(request.user)
        and cierre.caja.usuario_id != request.user.id
    ):
        messages.error(
            request,
            "No tienes permisos para consultar el cierre de caja de otro usuario.",
        )
        return redirect("inicio")
    return render(
        request,
        "ventas/caja_comprobante.html",
        {
            "cierre": cierre,
            "cierre_ciego": not _es_admin(request.user),
        },
=======
    cierre = get_object_or_404(CierreCaja, id=cierre_id)
    return render(
        request,
        "ventas/caja_comprobante.html",
        {"cierre": cierre},
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
    )


@requiere_cualquier_grupo("Administrador", "Cajero")
def movimiento_caja(request):
    jornada, caja = _contexto_caja(request)

    if caja is None:
        return redirect("abrir_caja")

    if request.method == "POST":
        form = MovimientoCajaForm(request.POST)

        if form.is_valid():
            movimiento = form.save(commit=False)
            movimiento.caja = caja
            movimiento.save()

            _historial(
                request.user,
                "Movimiento de caja",
                (
                    f"{movimiento.get_tipo_display()} "
                    f"${movimiento.monto}: {movimiento.motivo}"
                ),
            )
            messages.success(
                request,
                "Movimiento registrado correctamente.",
            )
            return redirect("cerrar_caja")
    else:
        form = MovimientoCajaForm()

    return render(
        request,
        "ventas/formulario.html",
        {
            "form": form,
            "titulo": "Movimiento de caja",
            "subtitulo": "Ingresos y retiros de efectivo",
            "volver_url": "cerrar_caja",
            "boton": "Registrar movimiento",
        },
    )


<<<<<<< HEAD
@requiere_grupo("Administrador")
def cerrar_jornada(request):
    jornada = Jornada.activa()
=======
AVISO_JORNADA = "Aviso de jornada sin cerrar"


@login_required
def avisar_jornada_pendiente(request):
    """Cualquier usuario avisa al administrador que una jornada quedó abierta."""
    if request.method != "POST":
        return redirect("inicio")
    pendiente = Jornada.pendiente_anterior()
    if pendiente:
        _historial(request.user, AVISO_JORNADA, f"Jornada {pendiente.fecha:%d-%m-%Y}")
        messages.success(
            request,
            "Aviso enviado. El administrador lo verá al ingresar y cerrará la jornada.",
        )
    return redirect("inicio")


def _parsear_monto(texto):
    texto = (texto or "").replace(".", "").replace("$", "").strip()
    if not texto.isdigit() or len(texto) > 9:
        return None
    return int(texto)


@requiere_grupo("Administrador")
def cerrar_jornada(request):
    # Si quedó una jornada de un día anterior abierta, se cierra esa primero.
    jornada = Jornada.pendiente_anterior() or Jornada.activa()
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a

    if jornada is None:
        messages.info(request, "No hay una jornada abierta.")
        return redirect("inicio")

<<<<<<< HEAD
=======
    es_anterior = jornada.fecha < timezone.localdate()
    # Cajas que cierra el administrador con el efectivo que él cuenta:
    # en una jornada anterior, todas las que quedaron abiertas; en la de hoy,
    # solo las de usuarios desactivados (ellos ya no pueden entrar a cerrarla).
    cajas_abiertas_qs = jornada.cajas.filter(abierta=True).select_related("usuario")
    if not es_anterior:
        cajas_abiertas_qs = cajas_abiertas_qs.filter(usuario__is_active=False)
    cajas_pendientes = list(cajas_abiertas_qs)
    # Datos para que el administrador sepa cuánto debería haber en cada caja.
    for caja in cajas_pendientes:
        caja.efectivo_ventas = caja.total_efectivo()
        caja.ventas_efectivo = caja.ventas.filter(
            estado="pagada", medio_pago="efectivo"
        ).count()
        caja.otros_medios = caja.total_ventas() - caja.efectivo_ventas
        caja.movimientos_neto = caja.total_ingresos() - caja.total_retiros()
        caja.esperado = (
            caja.monto_inicial + caja.efectivo_ventas + caja.movimientos_neto
        )
    pedidos_pendientes = (
        list(jornada.ventas.filter(estado="abierta").select_related("mesa"))
        if es_anterior else []
    )

    if request.method == "POST" and (es_anterior or cajas_pendientes):
        # El administrador cierra lo pendiente: anula los pedidos de una
        # jornada anterior con un motivo y cierra las cajas indicadas.
        errores = []
        motivo = request.POST.get("motivo", "").strip()
        if pedidos_pendientes and len(motivo) < 5:
            errores.append(
                "Indica el motivo para anular los pedidos pendientes "
                "(mínimo 5 caracteres)."
            )
        contados = {}
        for caja in cajas_pendientes:
            monto = _parsear_monto(request.POST.get(f"contado_{caja.id}"))
            if monto is None:
                errores.append(
                    f"Ingresa el efectivo contado de la caja de "
                    f"{caja.usuario.get_full_name() or caja.usuario.username}."
                )
            contados[caja.id] = monto
        if errores:
            for e in errores:
                messages.error(request, e)
            return render(
                request,
                "ventas/jornada_cerrada.html",
                {"jornada": jornada, "es_anterior": es_anterior, "motivo": motivo,
                 "cajas_pendientes": cajas_pendientes,
                 "pedidos_pendientes": pedidos_pendientes},
            )

        with transaction.atomic():
            for venta in pedidos_pendientes:
                venta.estado = "anulada"
                venta.anulada = True
                venta.motivo_anulacion = motivo
                venta.save(update_fields=["estado", "anulada", "motivo_anulacion"])
                _historial(request.user, "Anulación de venta",
                           f"{venta.codigo}: {motivo} (cierre de jornada anterior)")
            for caja in cajas_pendientes:
                esperado = caja.efectivo_esperado()
                contado = contados[caja.id]
                CierreCaja.objects.create(
                    caja=caja,
                    monto_contado=contado,
                    monto_esperado=esperado,
                    diferencia=contado - esperado,
                    observacion=(
                        f"Cierre administrativo: la caja no se cerró el "
                        f"{jornada.fecha:%d-%m-%Y}."
                        if es_anterior else
                        "Cierre administrativo: la cuenta del cajero fue "
                        "desactivada con la caja abierta."
                    ),
                )
                caja.abierta = False
                caja.fecha_cierre = timezone.now()
                caja.save(update_fields=["abierta", "fecha_cierre"])
                _historial(
                    request.user, "Cierre de caja",
                    f"Cierre administrativo de la caja de {caja.usuario.username}: "
                    f"esperado ${esperado} / contado ${contado} / "
                    f"diferencia ${contado - esperado}",
                )

>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
    if request.method == "POST":
        cajas_abiertas = jornada.cajas.filter(abierta=True)
        ventas_abiertas = jornada.ventas.filter(estado="abierta")

        if cajas_abiertas.exists():
            messages.error(
                request,
                "No se puede cerrar la jornada: existen cajas "
                "abiertas. Cada cajero debe cerrar la suya.",
            )
            return redirect("inicio")

        if ventas_abiertas.exists():
<<<<<<< HEAD
            messages.error(
                request,
                "No se puede cerrar la jornada: hay pedidos de mesa "
                "sin cobrar.",
            )
=======
            if jornada.fecha < timezone.localdate():
                texto = (
                    "No se puede cerrar la jornada: tiene pedidos de mesa "
                    "pendientes. Anúlalos en «Mesas» indicando el motivo."
                )
            else:
                texto = (
                    "No se puede cerrar la jornada: hay pedidos de mesa "
                    "sin cobrar."
                )
            messages.error(request, texto)
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
            return redirect("inicio")

        with transaction.atomic():
            # Fin del día: se liberan las mesas y se cierran los tickets
            # pendientes, para que la jornada siguiente parta de cero.
<<<<<<< HEAD
            mesas_liberadas = Mesa.objects.filter(estado="ocupada").update(
                estado="disponible",
                fecha_ocupacion=None,
            )
            Ticket.objects.filter(
                venta__jornada=jornada,
                atendido=False,
            ).update(atendido=True, fecha_atencion=timezone.now())
=======
            # Solo se liberan las mesas sin pedidos pendientes: si se cierra
            # una jornada anterior, las mesas en uso hoy no se tocan.
            ahora = timezone.now()
            mesas_libres = Mesa.objects.filter(estado="ocupada").exclude(
                ventas__estado="abierta"
            )
            OcupacionMesa.objects.filter(
                fin__isnull=True, mesa__in=mesas_libres
            ).update(fin=ahora)
            mesas_liberadas = Mesa.objects.filter(
                id__in=list(mesas_libres.values_list("id", flat=True))
            ).update(estado="disponible", fecha_ocupacion=None)
            Ticket.objects.filter(
                venta__jornada=jornada,
                listo=False,
            ).exclude(tipo="cliente").update(listo=True, fecha_listo=ahora)
            Ticket.objects.filter(
                venta__jornada=jornada,
                atendido=False,
            ).update(atendido=True, fecha_atencion=ahora)
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a

            jornada.abierta = False
            jornada.fecha_cierre = timezone.now()
            jornada.usuario_cierre = request.user
            jornada.save(
                update_fields=[
                    "abierta",
                    "fecha_cierre",
                    "usuario_cierre",
                ]
            )
            _historial(
                request.user,
                "Cierre de jornada",
                f"Jornada {jornada.fecha} · mesas liberadas: {mesas_liberadas}",
            )

<<<<<<< HEAD
        messages.success(request, "Jornada cerrada correctamente.")
=======
        messages.success(
            request,
            f"Jornada del {jornada.fecha:%d-%m-%Y} cerrada correctamente.",
        )
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
        return redirect("inicio")

    return render(
        request,
        "ventas/jornada_cerrada.html",
<<<<<<< HEAD
        {"jornada": jornada},
=======
        {"jornada": jornada, "es_anterior": es_anterior,
         "cajas_pendientes": cajas_pendientes,
         "pedidos_pendientes": pedidos_pendientes,
         "motivo": "Cliente se retiró sin pagar"},
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
    )


# ===================================================================
# PUNTO DE VENTA (PANTALLA TÁCTIL)
# ===================================================================


@requiere_cualquier_grupo("Administrador", "Cajero", "Mesero")
def nueva_venta(request):
    # El mesero toma pedidos en mesa sin caja: no recibe dinero.
    # El cobro lo hace después un cajero desde Mesas.
    solo_mesero = _solo_mesero(request.user)

    if solo_mesero:
        jornada = Jornada.activa()
        caja = None
        if jornada is None:
            messages.warning(
                request,
                "Un cajero debe abrir la jornada para tomar pedidos.",
            )
            return redirect("inicio")
    else:
        jornada, caja = _contexto_caja(request)
        if caja is None:
            return redirect("abrir_caja")

    puntos = PuntoVenta.objects.filter(activo=True).order_by("nombre")
    if solo_mesero:
        puntos = puntos.filter(usa_mesas=True)

    punto_id = request.POST.get("punto_venta") or request.GET.get(
        "punto"
    )
    punto = None
    if punto_id:
        punto = PuntoVenta.objects.filter(
            id=punto_id,
            activo=True,
        ).first()

    if punto is None:
        punto = puntos.first()

<<<<<<< HEAD
=======
    # Agregar productos a un pedido de mesa que sigue abierto.
    pedido_base = None
    agregar_id = request.POST.get("agregar_a") or request.GET.get("agregar")
    if agregar_id:
        pedido_base = (
            Venta.objects.filter(id=agregar_id)
            .select_related("mesa", "punto_venta", "jornada", "convenio")
            .first()
        )
        if (
            pedido_base is None
            or pedido_base.estado != "abierta"
            or pedido_base.mesa is None
        ):
            messages.error(
                request,
                "Solo se pueden agregar productos a un pedido de mesa sin cobrar.",
            )
            return redirect("mesas")
        if _es_de_jornada_anterior(pedido_base):
            messages.error(request, _aviso_pedido_anterior(pedido_base))
            return redirect("mesas")
        if pedido_base.punto_venta:
            punto = pedido_base.punto_venta

>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
    items_menu = MenuProducto.objects.none()
    if punto:
        items_menu = (
            MenuProducto.objects.filter(
                punto_venta=punto,
                producto__activo=True,
            )
            .select_related("producto", "producto__categoria")
<<<<<<< HEAD
            .order_by("posicion", "producto__nombre")
=======
            # Agrupado por categoría (cada filtro aparece una sola vez) y,
            # dentro de cada una, según la posición definida en el menú.
            .order_by("producto__categoria__nombre", "posicion", "producto__nombre")
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
        )

    mesas = Mesa.objects.filter(
        estado="disponible",
        habilitada=True,
    ).order_by("codigo")

    clientes = ClienteInterno.objects.filter(
        activo=True,
    ).order_by("nombre")

    convenios = Convenio.objects.filter(activo=True).order_by("nombre")

    comentarios = ObservacionProducto.objects.filter(
        activo=True,
        producto__isnull=False,
    ).order_by("texto")

    # Comentarios rápidos de cada producto, para mostrarlos en el carrito.
    comentarios_por_producto = {}
    for comentario in comentarios:
        comentarios_por_producto.setdefault(
            str(comentario.producto_id), []
        ).append(comentario.texto)

    contexto = {
        "puntos": puntos,
        "punto": punto,
        "items_menu": items_menu,
        "mesas": mesas,
        "clientes": clientes,
        "convenios": convenios,
        "comentarios": comentarios,
        "comentarios_por_producto": comentarios_por_producto,
        "puede_cambiar_precio": _es_admin(request.user),
        "solo_mesero": solo_mesero,
        "caja": caja,
        "jornada": jornada,
<<<<<<< HEAD
=======
        "pedido_base": pedido_base,
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
    }

    if request.method != "POST":
        return render(request, "ventas/pos.html", contexto)

    # ------------------- Validación del carrito -------------------
    tipo = request.POST.get("tipo", "rapida")
    medio_pago = request.POST.get("medio_pago", "efectivo")
    mesa_id = request.POST.get("mesa", "")
    cliente_id = request.POST.get("cliente_interno", "")
    convenio_id = request.POST.get("convenio", "")

    if solo_mesero:
        # El mesero solo registra pedidos en mesa, sin cobro ni convenio.
        tipo = "mesa"
        medio_pago = "efectivo"
        cliente_id = ""
        convenio_id = ""
<<<<<<< HEAD
=======
    if pedido_base:
        # Lo agregado se suma a la cuenta de la mesa: se cobra al final.
        tipo = "mesa"
        medio_pago = "efectivo"
        mesa_id = ""
        cliente_id = ""
        convenio_id = ""
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
    observacion = request.POST.get("observacion", "").strip()[:255]
    recibido_texto = request.POST.get("monto_recibido", "0")
    carrito_texto = request.POST.get("carrito", "[]")

    errores = []

    if tipo not in ["rapida", "mesa"]:
        errores.append("Debes indicar el tipo de venta.")

    if tipo == "rapida" and mesa_id:
        errores.append(
            "Para asignar una mesa, elige el tipo de venta «En mesa»."
        )

    if tipo == "mesa" and punto and not punto.usa_mesas:
        errores.append(
            "El punto de venta seleccionado no trabaja con mesas."
        )

    if medio_pago not in ["efectivo", "tarjeta", "interno"]:
        errores.append("Debes seleccionar un medio de pago.")

    try:
        carrito = json.loads(carrito_texto)
    except (ValueError, TypeError):
        carrito = []

    if not isinstance(carrito, list) or not carrito:
        errores.append("El carrito está vacío.")

    if len(carrito) > 60:
        errores.append("El carrito supera el máximo de líneas.")

    lineas = []
    subtotal = 0

    ids_menu = {
        item.producto_id: item.producto
        for item in items_menu
    }

    for linea in carrito if isinstance(carrito, list) else []:
        try:
            producto_id = int(linea.get("id"))
            cantidad_texto = str(linea.get("cantidad", "1")).strip()
            precio_texto = str(linea.get("precio", "0")).strip()
            if len(cantidad_texto) > 3 or len(precio_texto) > 9:
                raise ValueError
            cantidad = int(cantidad_texto)
            precio = int(precio_texto)
        except (TypeError, ValueError, OverflowError):
            errores.append("Hay una línea del carrito inválida.")
            continue

        producto = ids_menu.get(producto_id)
        if producto is None:
            errores.append(
                "Un producto del carrito no pertenece al menú "
                "del punto de venta."
            )
            continue

        MAX_SUBTOTAL = 100_000_000

        if cantidad < 1 or cantidad > 99:
            errores.append(f"Cantidad inválida para {producto.nombre}.")
            continue

        if precio <= 0 or precio > 1_000_000:
            errores.append(f"Precio inválido para {producto.nombre}.")
            continue

        if subtotal + (precio * cantidad) > MAX_SUBTOTAL:
            errores.append("El total de la venta supera el máximo permitido.")
            continue

        if precio != producto.precio and not _es_admin(request.user):
            errores.append(
                "Solo un administrador puede modificar el precio "
                f"de {producto.nombre}."
            )
            continue

        comentario = str(linea.get("comentario", ""))[:255]
        if comentario and producto.tipo != "elaboracion":
            comentario = ""

        lineas.append(
            {
                "producto": producto,
                "cantidad": cantidad,
                "precio": precio,
                "comentario": comentario,
            }
        )
        subtotal += precio * cantidad

    if not lineas:
        errores.append("Debes agregar al menos un producto.")

    mesa = None
<<<<<<< HEAD
    if tipo == "mesa":
        if not mesa_id:
            errores.append("Debes seleccionar una mesa.")
        else:
            mesa = Mesa.objects.filter(
                id=mesa_id,
                estado="disponible",
                habilitada=True,
            ).first()
            if mesa is None:
                errores.append(
                    "La mesa seleccionada ya no está disponible."
                )
=======
    if tipo == "mesa" and pedido_base is None:
        if not mesa_id:
            errores.append("Debes elegir o escribir una mesa.")
        else:
            mesa, error_mesa = _buscar_mesa_libre(mesa_id)
            if error_mesa:
                errores.append(error_mesa)
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a

    cliente = None
    if medio_pago == "interno":
        if not cliente_id:
            errores.append(
                "El consumo interno requiere seleccionar un "
                "trabajador."
            )
        else:
            cliente = ClienteInterno.objects.filter(
                id=cliente_id,
                activo=True,
            ).first()
            if cliente is None:
                errores.append("El cliente interno no es válido.")

    convenio = None
    descuento = 0
    if convenio_id:
        convenio = Convenio.objects.filter(
            id=convenio_id,
            activo=True,
        ).first()
        if convenio:
            descuento = subtotal * convenio.descuento // 100

    total = subtotal - descuento

    recibido = 0
    vuelto = 0
    if medio_pago == "efectivo" and tipo == "rapida":
        try:
            recibido_texto = str(recibido_texto or "0").strip()
            if len(recibido_texto) > 10:
                raise ValueError
            recibido = int(recibido_texto)
        except (TypeError, ValueError, OverflowError):
            errores.append("El monto recibido no es válido.")
            recibido = None

        if recibido is None:
            recibido = 0
        elif recibido < total:
            errores.append(
                "El efectivo recibido es menor que el total a pagar."
            )
        else:
            vuelto = recibido - total

    if errores:
        for error in errores:
            messages.error(request, error)
        contexto["carrito_inicial"] = carrito_texto
<<<<<<< HEAD
        return render(request, "ventas/pos.html", contexto)

    # ------------------- Registro de la venta -------------------
    with transaction.atomic():
=======
        # Se mantiene «En mesa» para que no se cobre como venta rápida
        # por error; la mesa rechazada no se vuelve a proponer.
        contexto["tipo_inicial"] = tipo
        contexto["mesa_inicial"] = "" if mesa is None else mesa.codigo
        return render(request, "ventas/pos.html", contexto)

    if pedido_base:
        return _agregar_a_pedido(request, pedido_base, lineas, observacion)

    # ------------------- Registro de la venta -------------------
    with transaction.atomic():
        if mesa is not None:
            # Se vuelve a revisar con la mesa bloqueada: si otro usuario la
            # ocupó o el administrador la deshabilitó en este instante, no
            # se registra nada.
            mesa = Mesa.objects.select_for_update().get(id=mesa.id)
            if mesa.estado != "disponible" or not mesa.habilitada:
                transaction.set_rollback(True)
                messages.error(
                    request,
                    f"La mesa {mesa.codigo} dejó de estar disponible. "
                    "Elige otra mesa; el pedido no se registró.",
                )
                contexto["carrito_inicial"] = carrito_texto
                contexto["tipo_inicial"] = "mesa"
                contexto["mesa_inicial"] = ""
                return render(request, "ventas/pos.html", contexto)

>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
        venta = Venta.objects.create(
            usuario=request.user,
            jornada=jornada,
            caja=caja,
            punto_venta=punto,
            mesa=mesa,
            cliente_interno=cliente,
            convenio=convenio,
            tipo=tipo,
            medio_pago=(
                medio_pago if tipo == "rapida" else "pendiente"
            ),
            subtotal=subtotal,
            descuento=descuento,
            total=total,
            observacion=observacion,
            estado="pagada" if tipo == "rapida" else "abierta",
        )

        for linea in lineas:
            # Las entradas a juegos se entregan al momento de la venta.
            es_juego = linea["producto"].tipo == "juego"
            DetalleVenta.objects.create(
                venta=venta,
                producto=linea["producto"],
                cantidad=linea["cantidad"],
                precio=linea["precio"],
                precio_original=linea["producto"].precio,
                comentario=linea["comentario"],
                entregado=es_juego,
                fecha_entrega=timezone.now() if es_juego else None,
            )
<<<<<<< HEAD
            if linea["precio"] != linea["producto"].precio:
                _historial(
                    request.user,
                    "Cambio de precio en venta",
                    (
                        f"{venta.codigo} · {linea['producto'].nombre}: "
                        f"{pesos(linea['producto'].precio)} -> "
                        f"{pesos(linea['precio'])}"
                    ),
                )
=======
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a

        if tipo == "rapida":
            Pago.objects.create(
                venta=venta,
                medio=medio_pago,
                monto_recibido=(
                    recibido if medio_pago == "efectivo" else total
                ),
                vuelto=vuelto,
            )

        if mesa is not None:
<<<<<<< HEAD
            mesa.estado = "ocupada"
            mesa.fecha_ocupacion = timezone.now()
            mesa.save(update_fields=["estado", "fecha_ocupacion"])
=======
            mesa.ocupar()
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a

        _generar_tickets(venta)

        _historial(
            request.user,
            "Registro de venta",
            (
                f"{venta.codigo} - {punto} - ${total} "
                f"({venta.get_tipo_display()})"
            ),
        )

    registro.info("Venta registrada %s por %s", venta.codigo, total)

    if tipo == "mesa":
        messages.success(
            request,
            f"Pedido {venta.codigo} enviado a cocina y barra. "
            "El cobro se realiza al finalizar el consumo.",
        )
        return redirect("tickets")

    messages.success(
        request,
        f"Venta {venta.codigo} registrada. Vuelto: {pesos(vuelto)}.",
    )
    return redirect("comprobante", venta_id=venta.id)


<<<<<<< HEAD
=======
def _agregar_a_pedido(request, pedido, lineas, observacion):
    """Suma productos a un pedido de mesa abierto, con tickets solo de lo nuevo."""
    with transaction.atomic():
        pedido = Venta.objects.select_for_update().get(id=pedido.id)
        if pedido.estado != "abierta":
            messages.error(
                request,
                f"El pedido {pedido.codigo} ya fue cobrado o anulado; "
                "no se agregó nada.",
            )
            return redirect("mesas")

        nuevos = []
        for linea in lineas:
            es_juego = linea["producto"].tipo == "juego"
            nuevos.append(
                DetalleVenta.objects.create(
                    venta=pedido,
                    producto=linea["producto"],
                    cantidad=linea["cantidad"],
                    precio=linea["precio"],
                    precio_original=linea["producto"].precio,
                    comentario=linea["comentario"],
                    entregado=es_juego,
                    fecha_entrega=timezone.now() if es_juego else None,
                )
            )

        subtotal = sum(d.subtotal() for d in pedido.detalles.all())
        descuento = 0
        if pedido.convenio:
            descuento = subtotal * pedido.convenio.descuento // 100
        pedido.subtotal = subtotal
        pedido.descuento = descuento
        pedido.total = subtotal - descuento
        if observacion:
            pedido.observacion = (
                f"{pedido.observacion} · {observacion}"
                if pedido.observacion else observacion
            )[:255]
        pedido.save(
            update_fields=["subtotal", "descuento", "total", "observacion"]
        )

        _generar_tickets(pedido, detalles=nuevos, con_cliente=False)

        agregado = ", ".join(
            f"{d.cantidad} × {d.producto.nombre}" for d in nuevos
        )
        _historial(
            request.user,
            "Productos agregados a pedido",
            f"{pedido.codigo} - Mesa {pedido.mesa.codigo}: {agregado}",
        )

    messages.success(
        request,
        f"Se agregó al pedido {pedido.codigo} (mesa {pedido.mesa.codigo}): "
        f"{agregado}. Nuevo total: {pesos(pedido.total)}.",
    )
    return redirect("mesas")


OPCIONES_POR_PAGINA = (5, 10, 20, 50)


def _paginar(request, lista):
    """Divide una lista de mantenedor en páginas (5, 10, 20 o 50 filas).

    La cantidad elegida se recuerda en la sesión, así se mantiene al
    pasar de un mantenedor a otro.
    """
    try:
        por_pagina = int(request.GET.get("por_pagina", ""))
    except ValueError:
        por_pagina = request.session.get("por_pagina", 10)
    if por_pagina not in OPCIONES_POR_PAGINA:
        por_pagina = 10
    request.session["por_pagina"] = por_pagina
    pagina = Paginator(lista, por_pagina).get_page(request.GET.get("pagina"))
    pagina.opciones = OPCIONES_POR_PAGINA
    # Con muchas páginas se muestran solo las cercanas: 1 … 4 5 6 … 40
    pagina.rango = list(
        pagina.paginator.get_elided_page_range(
            pagina.number, on_each_side=2, on_ends=1
        )
    )
    pagina.puntos = pagina.paginator.ELLIPSIS
    return pagina


def _buscar_mesa_libre(texto):
    """Busca la mesa por su código escrito (A5, a5, «Mesa A5») o por su id.

    Devuelve (mesa, None) si está libre, o (None, mensaje) explicando por qué
    no se puede usar.
    """
    texto = str(texto).strip()
    codigo = texto.upper().replace("MESA", "").strip()
    mesa = Mesa.objects.filter(codigo=codigo).first()
    if mesa is None and texto.isdigit():
        mesa = Mesa.objects.filter(id=int(texto)).first()
    if mesa is None:
        return None, f"La mesa «{texto}» no existe."
    if not mesa.habilitada or mesa.estado == "deshabilitada":
        return None, (
            f"La mesa {mesa.codigo} está deshabilitada. Elige otra mesa; "
            "el pedido no se registró."
        )
    if mesa.estado != "disponible":
        return None, (
            f"La mesa {mesa.codigo} está ocupada. Elige otra mesa; "
            "el pedido no se registró."
        )
    return mesa, None


>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
@requiere_cualquier_grupo("Administrador", "Cajero", "Mesero")
def comprobante(request, venta_id):
    venta = get_object_or_404(
        Venta.objects.select_related(
            "usuario",
            "mesa",
            "punto_venta",
            "cliente_interno",
        ).prefetch_related("detalles__producto"),
        id=venta_id,
    )
    return render(
        request,
        "ventas/comprobante.html",
        {"venta": venta},
    )


@requiere_cualquier_grupo("Administrador", "Cajero", "Mesero")
def ventas_jornada(request):
    jornada = Jornada.activa()
<<<<<<< HEAD
=======
    # Filtros por estado y por folio (aporte de Wayans Crespo).
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
    estado_filtro = request.GET.get("estado", "").strip()
    folio_filtro = request.GET.get("q", "").strip()

    ventas = Venta.objects.none()
<<<<<<< HEAD
=======
    por_estado = {}
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
    if jornada:
        ventas = (
            Venta.objects.filter(jornada=jornada)
            .select_related("usuario", "mesa", "punto_venta")
            .prefetch_related("detalles__producto")
            .order_by("-fecha")
        )
<<<<<<< HEAD
=======
        # Cantidad por estado para los botones de filtro (un toque filtra).
        por_estado = dict(
            Venta.objects.filter(jornada=jornada)
            .order_by().values_list("estado").annotate(n=Count("id"))
        )
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
        if estado_filtro in ("pagada", "abierta", "anulada"):
            ventas = ventas.filter(estado=estado_filtro)
        if folio_filtro:
            ventas = ventas.filter(codigo__icontains=folio_filtro)

    return render(
        request,
        "ventas/ventas_jornada.html",
        {
            "ventas": ventas,
            "jornada": jornada,
            "estado_filtro": estado_filtro,
            "folio_filtro": folio_filtro,
<<<<<<< HEAD
=======
            "botones_estado": [
                ("", "Todas", sum(por_estado.values())),
                ("pagada", "Pagadas", por_estado.get("pagada", 0)),
                ("abierta", "Por cobrar", por_estado.get("abierta", 0)),
                ("anulada", "Anuladas", por_estado.get("anulada", 0)),
            ],
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
        },
    )


@requiere_cualquier_grupo("Administrador", "Cajero")
def cobrar_venta(request, venta_id):
    venta = get_object_or_404(
        Venta.objects.prefetch_related("detalles__producto"),
        id=venta_id,
    )

    if venta.estado != "abierta":
        messages.info(request, "Esta venta ya está cerrada.")
        return redirect("ventas_jornada")

<<<<<<< HEAD
=======
    # Un pedido de un día anterior no se cobra en la caja de hoy: cada día
    # cuadra con su propio dinero. El administrador lo anula con su motivo.
    if _es_de_jornada_anterior(venta):
        messages.error(request, _aviso_pedido_anterior(venta))
        return redirect("mesas")

>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
    # El dinero entra en la caja de quien cobra, para que la
    # cuadratura de esa caja incluya este pago.
    caja_cobro = Caja.activa_de(request.user)
    if caja_cobro is None:
        messages.warning(
            request,
            "Debes abrir tu caja antes de cobrar un pedido.",
        )
        return redirect("abrir_caja")

    if request.method == "POST":
        medio_pago = request.POST.get("medio_pago", "efectivo")
        cliente_id = request.POST.get("cliente_interno", "")
<<<<<<< HEAD
        convenio_id = request.POST.get("convenio", "")
=======
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
        recibido_texto = request.POST.get("monto_recibido", "0")

        errores = []
        if medio_pago not in ["efectivo", "tarjeta", "interno"]:
            errores.append("Debes seleccionar un medio de pago.")

        cliente = None
        if medio_pago == "interno":
            cliente = ClienteInterno.objects.filter(
                id=cliente_id,
                activo=True,
            ).first()
            if cliente is None:
                errores.append(
                    "Selecciona el trabajador para el consumo interno."
                )

<<<<<<< HEAD
        convenio_aplicado = venta.convenio
        descuento_final = venta.descuento
        total_final = venta.total
        if convenio_id and venta.convenio is None:
            convenio_aplicado = Convenio.objects.filter(
                id=convenio_id,
                activo=True,
            ).first()
            if convenio_aplicado is None:
                errores.append("El convenio seleccionado no es válido.")
            else:
                descuento_final = (
                    venta.subtotal * convenio_aplicado.descuento // 100
                )
                total_final = venta.subtotal - descuento_final

        recibido = total_final
=======
        recibido = venta.total
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
        vuelto = 0
        if medio_pago == "efectivo":
            try:
                recibido_texto = str(recibido_texto or "0").strip()
                if len(recibido_texto) > 10:
                    raise ValueError
                recibido = int(recibido_texto)
            except (TypeError, ValueError, OverflowError):
                errores.append("El monto recibido no es válido.")
                recibido = None
            if recibido is None:
                recibido = 0
<<<<<<< HEAD
            elif recibido < total_final:
=======
            elif recibido < venta.total:
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
                errores.append(
                    "El efectivo recibido es menor que el total."
                )
            else:
<<<<<<< HEAD
                vuelto = recibido - total_final
=======
                vuelto = recibido - venta.total
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a

        if errores:
            for error in errores:
                messages.error(request, error)
            return redirect("cobrar_venta", venta_id=venta.id)

        with transaction.atomic():
            Pago.objects.create(
                venta=venta,
                medio=medio_pago,
                monto_recibido=recibido,
                vuelto=vuelto,
            )
            venta.medio_pago = medio_pago
            venta.cliente_interno = cliente
<<<<<<< HEAD
            venta.convenio = convenio_aplicado
            venta.descuento = descuento_final
            venta.total = total_final
=======
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
            venta.estado = "pagada"
            venta.caja = caja_cobro
            venta.save(
                update_fields=[
                    "medio_pago",
                    "cliente_interno",
<<<<<<< HEAD
                    "convenio",
                    "descuento",
                    "total",
=======
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
                    "estado",
                    "caja",
                ]
            )
            _historial(
                request.user,
                "Cobro de venta",
                f"{venta.codigo} - ${venta.total} ({medio_pago})",
            )

            # Opción "Liberar la mesa al cobrar" (por defecto, sí).
            mesa_liberada = None
            mesa = venta.mesa
            if (
                mesa is not None
                and request.POST.get("liberar_mesa", "si") == "si"
                and not Venta.objects.filter(
                    mesa=mesa, estado="abierta"
                ).exists()
            ):
<<<<<<< HEAD
                minutos = mesa.minutos_ocupada
                mesa.estado = "disponible"
                mesa.fecha_ocupacion = None
                mesa.save(update_fields=["estado", "fecha_ocupacion"])
=======
                minutos = mesa.liberar()
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
                _historial(
                    request.user,
                    "Liberación de mesa",
                    f"Mesa {mesa.codigo} ocupada {minutos} minutos "
                    "(al cobrar)",
                )
                mesa_liberada = mesa.codigo

        texto = f"Venta {venta.codigo} cobrada. Vuelto: {pesos(vuelto)}."
        if mesa_liberada:
            texto += f" Mesa {mesa_liberada} liberada."
        messages.success(request, texto)
        return redirect("comprobante", venta_id=venta.id)

<<<<<<< HEAD
=======
    # Aviso: se puede cobrar antes de entregar (el cliente quiere pagar
    # altiro), pero el cajero debe saber qué falta y la mesa no se libera
    # por defecto, porque la gente sigue esperando su pedido.
    sin_entregar = [d for d in venta.detalles.all() if not d.entregado]
    tickets_pendientes = list(
        venta.tickets.filter(tipo__in=["cocina", "barra"], atendido=False)
    )
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
    return render(
        request,
        "ventas/cobrar.html",
        {
            "venta": venta,
            "clientes": ClienteInterno.objects.filter(activo=True),
<<<<<<< HEAD
            "convenios": Convenio.objects.filter(activo=True).order_by(
                "nombre"
            ),
=======
            "sin_entregar": sin_entregar,
            "tickets_pendientes": tickets_pendientes,
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
        },
    )


@requiere_grupo("Administrador")
def anular_venta(request, venta_id):
    venta = get_object_or_404(Venta, id=venta_id)

    if request.method != "POST":
        return render(
            request,
            "ventas/anular.html",
            {"venta": venta},
        )

    motivo = request.POST.get("motivo", "").strip()

    if len(motivo) < 5:
        messages.error(
            request,
            "Debes indicar el motivo de la anulación "
            "(mínimo 5 caracteres).",
        )
        return redirect("anular_venta", venta_id=venta.id)

    if venta.estado == "anulada":
        messages.info(request, "La venta ya estaba anulada.")
        return redirect("ventas_jornada")

    with transaction.atomic():
        venta.estado = "anulada"
        venta.anulada = True
        venta.motivo_anulacion = motivo
        venta.save(
            update_fields=["estado", "anulada", "motivo_anulacion"]
        )

        if venta.mesa and not Venta.objects.filter(
            mesa=venta.mesa,
            estado="abierta",
        ).exists():
<<<<<<< HEAD
            venta.mesa.estado = "disponible"
            venta.mesa.fecha_ocupacion = None
            venta.mesa.save(
                update_fields=["estado", "fecha_ocupacion"]
            )
=======
            venta.mesa.liberar()
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a

        _historial(
            request.user,
            "Anulación de venta",
            f"{venta.codigo}: {motivo}",
        )

    messages.success(request, "Venta anulada correctamente.")
<<<<<<< HEAD
=======
    if venta.mesa_id:
        return redirect("mesas")
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
    return redirect("ventas_jornada")


# ===================================================================
# TICKETS
# ===================================================================


@requiere_cualquier_grupo("Administrador", "Cajero", "Mesero", "Cocina")
def tickets(request):
    # Solo se muestran los tickets de la jornada en curso.
    jornada = Jornada.activa()
    base = Ticket.objects.exclude(tipo="cliente").filter(
        venta__jornada=jornada
    )
    if jornada is None:
        base = Ticket.objects.none()

    pendientes = (
        base.filter(atendido=False)
        .select_related("venta", "venta__mesa", "venta__punto_venta")
        .prefetch_related("venta__detalles__producto")
        .order_by("generado_en")
    )

    atendidos = (
        base.filter(atendido=True)
        .select_related("venta")
        .order_by("-fecha_atencion")[:15]
    )

<<<<<<< HEAD
    return render(
        request,
        "ventas/tickets.html",
        {"pendientes": pendientes, "atendidos": atendidos},
    )


@requiere_cualquier_grupo("Administrador", "Cajero", "Mesero", "Cocina")
def entregar_ticket(request, ticket_id):
    ticket = get_object_or_404(Ticket, id=ticket_id)

=======
    # Cada perfil ve solo el botón del paso que le corresponde.
    pendientes = list(pendientes)
    for ticket in pendientes:
        ticket.boton_listo = ticket.puede_marcar_listo(request.user)
        ticket.boton_entregar = ticket.puede_entregar(request.user)

    return render(
        request,
        "ventas/tickets.html",
        {
            "pendientes": pendientes,
            "en_preparacion": sum(1 for t in pendientes if not t.listo),
            "listos": sum(1 for t in pendientes if t.listo),
            "atendidos": atendidos,
        },
    )


@requiere_cualquier_grupo("Administrador", "Cocina")
def marcar_listo(request, ticket_id):
    """Paso 1: cocina o barra deja el pedido listo para entregar."""
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
    if request.method != "POST":
        return redirect("tickets")

    with transaction.atomic():
<<<<<<< HEAD
        ticket.atendido = True
        ticket.fecha_atencion = timezone.now()
        ticket.save(update_fields=["atendido", "fecha_atencion"])

        detalles = ticket.venta.detalles.all()
        if ticket.tipo == "cocina":
            detalles = detalles.filter(
                producto__tipo="elaboracion"
            )
        elif ticket.tipo == "barra":
            detalles = detalles.filter(
                producto__tipo="terminado"
            )

        for detalle in detalles:
            detalle.entregado = True
            detalle.fecha_entrega = timezone.now()
            detalle.save(
                update_fields=["entregado", "fecha_entrega"]
            )
=======
        # select_for_update evita que dos personas marquen a la vez.
        ticket = get_object_or_404(
            Ticket.objects.select_for_update().select_related("venta"),
            id=ticket_id,
        )
        if ticket.listo or ticket.atendido:
            messages.info(request, "Este pedido ya estaba marcado como listo.")
            return redirect("tickets")
        if not ticket.puede_marcar_listo(request.user):
            messages.error(request, "No puedes marcar este pedido como listo.")
            return redirect("tickets")

        ticket.listo = True
        ticket.fecha_listo = timezone.now()
        ticket.save(update_fields=["listo", "fecha_listo"])
        _historial(
            request.user,
            "Pedido listo",
            f"Ticket {ticket.id} ({ticket.get_tipo_display()}) - "
            f"Venta {ticket.venta.codigo}",
        )

    messages.success(
        request,
        f"Pedido {ticket.venta.codigo} listo para entregar.",
    )
    return redirect("tickets")


@requiere_cualquier_grupo("Administrador", "Cajero", "Mesero")
def entregar_ticket(request, ticket_id):
    """Paso 2: el mesero (mesa) o el cajero (venta rápida) lo entrega."""
    if request.method != "POST":
        return redirect("tickets")

    with transaction.atomic():
        ticket = get_object_or_404(
            Ticket.objects.select_for_update().select_related(
                "venta", "venta__mesa"
            ),
            id=ticket_id,
        )
        if ticket.atendido:
            messages.info(request, "Este pedido ya estaba entregado.")
            return redirect("tickets")
        if not ticket.listo:
            messages.error(
                request,
                "El pedido todavía está en preparación. "
                "Cocina o barra debe marcarlo como listo primero.",
            )
            return redirect("tickets")
        if not ticket.puede_entregar(request.user):
            if ticket.venta.mesa_id:
                texto = "Los pedidos en mesa los entrega el mesero."
            else:
                texto = "Las ventas rápidas las entrega el cajero en la barra."
            messages.error(request, texto)
            return redirect("tickets")

        ahora = timezone.now()
        ticket.atendido = True
        ticket.fecha_atencion = ahora
        ticket.save(update_fields=["atendido", "fecha_atencion"])

        DetalleVenta.objects.filter(
            id__in=[d.id for d in ticket.productos()],
            fecha_entrega__isnull=True,
        ).update(entregado=True, fecha_entrega=ahora)
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a

        _historial(
            request.user,
            "Entrega de productos",
            f"Ticket {ticket.id} - Venta {ticket.venta.codigo}",
        )

    messages.success(
        request,
        f"Ticket de {ticket.get_tipo_display()} marcado como entregado.",
    )
    return redirect("tickets")


# ===================================================================
# MESAS
# ===================================================================


@requiere_cualquier_grupo("Administrador", "Cajero", "Mesero")
def mesas(request):
<<<<<<< HEAD
=======
    # Se muestran TODOS los pedidos sin cobrar, también los de una jornada
    # anterior que no se cerró: si no, quedan ocultos y bloquean su mesa.
    jornada = Jornada.activa()
    ventas_abiertas = list(
        Venta.objects.filter(estado="abierta")
        .select_related("mesa", "usuario", "jornada")
        .prefetch_related("detalles__producto")
        .order_by("fecha")
    )
    for v in ventas_abiertas:
        v.de_jornada_anterior = jornada is None or v.jornada_id != jornada.id
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
    filas = []
    for letra in "ABCDEFGH":
        mesas_fila = Mesa.objects.filter(
            codigo__startswith=letra
        ).order_by("codigo")
        filas.append((letra, mesas_fila))

    return render(
        request,
        "ventas/mesas_mapa.html",
        {
            "filas": filas,
            "mesas_libres": Mesa.objects.filter(
                estado="disponible",
                habilitada=True,
            ).count(),
            "mesas_ocupadas": Mesa.objects.filter(
                estado="ocupada"
            ).count(),
<<<<<<< HEAD
            "ventas_abiertas": (
                Venta.objects.filter(
                    estado="abierta",
                    jornada=Jornada.activa(),
                )
                .select_related("mesa", "usuario")
                .prefetch_related("detalles__producto")
                .order_by("fecha")
            ),
=======
            "ventas_abiertas": ventas_abiertas,
            "hay_anteriores": any(v.de_jornada_anterior for v in ventas_abiertas),
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
        },
    )


@requiere_cualquier_grupo("Administrador", "Cajero", "Mesero")
def liberar_mesa(request, mesa_id):
    mesa = get_object_or_404(Mesa, id=mesa_id)

    if request.method != "POST":
        return redirect("mesas")

<<<<<<< HEAD
    if Venta.objects.filter(mesa=mesa, estado="abierta").exists():
        messages.error(
            request,
            "La mesa tiene un pedido sin cobrar. "
            "Cobra la venta antes de liberarla.",
        )
        return redirect("mesas")

    minutos = mesa.minutos_ocupada

    mesa.estado = "disponible"
    mesa.fecha_ocupacion = None
    mesa.save(update_fields=["estado", "fecha_ocupacion"])
=======
    pendiente = (
        Venta.objects.filter(mesa=mesa, estado="abierta")
        .select_related("jornada")
        .order_by("fecha")
        .first()
    )
    if pendiente:
        if _es_de_jornada_anterior(pendiente):
            texto = _aviso_pedido_anterior(pendiente)
        else:
            texto = (
                f"La mesa {mesa.codigo} tiene el pedido {pendiente.codigo} sin "
                "cobrar. Cóbralo antes de liberarla."
            )
        messages.error(request, texto)
        return redirect("mesas")

    minutos = mesa.liberar()
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a

    _historial(
        request.user,
        "Liberación de mesa",
        f"Mesa {mesa.codigo} ocupada {minutos} minutos",
    )

    messages.success(
        request,
        f"Mesa {mesa.codigo} liberada. "
        f"Tiempo de ocupación: {minutos} minutos.",
    )
    return redirect("mesas")


@requiere_cualquier_grupo("Administrador", "Cajero", "Mesero")
def trasladar_venta(request, venta_id):
    venta = get_object_or_404(Venta, id=venta_id)

    if venta.estado != "abierta" or venta.mesa is None:
        messages.error(
            request,
            "Solo se pueden trasladar pedidos de mesa sin cobrar.",
        )
        return redirect("mesas")

<<<<<<< HEAD
=======
    if _es_de_jornada_anterior(venta):
        messages.error(request, _aviso_pedido_anterior(venta))
        return redirect("mesas")

>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
    mesas_libres = Mesa.objects.filter(
        estado="disponible",
        habilitada=True,
    ).order_by("codigo")

    if request.method == "POST":
        destino = Mesa.objects.filter(
            id=request.POST.get("mesa_destino"),
            estado="disponible",
            habilitada=True,
        ).first()

        if destino is None:
            messages.error(
                request,
                "Debes seleccionar una mesa disponible.",
            )
            return redirect("trasladar_venta", venta_id=venta.id)

        origen = venta.mesa

        with transaction.atomic():
            venta.mesa = destino
            venta.save(update_fields=["mesa"])

<<<<<<< HEAD
            origen.estado = "disponible"
            origen.fecha_ocupacion = None
            origen.save(update_fields=["estado", "fecha_ocupacion"])

            destino.estado = "ocupada"
            destino.fecha_ocupacion = timezone.now()
            destino.save(update_fields=["estado", "fecha_ocupacion"])
=======
            origen.liberar()
            destino.ocupar()
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a

            _historial(
                request.user,
                "Traslado de pedido",
                (
                    f"{venta.codigo}: mesa {origen.codigo} "
                    f"a mesa {destino.codigo}"
                ),
            )

        messages.success(
            request,
            f"Pedido trasladado de la mesa {origen.codigo} "
            f"a la mesa {destino.codigo}.",
        )
        return redirect("mesas")

    return render(
        request,
        "ventas/trasladar.html",
        {"venta": venta, "mesas_libres": mesas_libres},
    )


# ===================================================================
# REPORTES
# ===================================================================


@requiere_grupo("Administrador")
def reportes(request):
    hoy = timezone.localdate()
<<<<<<< HEAD
    jornada = Jornada.activa()
    fecha_desde = _parsear_fecha(request.GET.get("desde"), hoy)
    fecha_hasta = _parsear_fecha(request.GET.get("hasta"), hoy)
    if fecha_desde > fecha_hasta:
        fecha_desde, fecha_hasta = fecha_hasta, fecha_desde

    base = Venta.objects.filter(
        estado="pagada",
        fecha__date__range=(fecha_desde, fecha_hasta),
    )

    resumen = base.aggregate(
        total=Sum("total"),
        cantidad=Count("id"),
    )
    resumen["total"] = resumen["total"] or 0
=======
    desde, hasta, error = _rango_de_fechas(request, hoy)
    if error:
        messages.error(request, error)
    modo = request.GET.get("comparar", "fecha")
    if modo not in ("fecha", "semana"):
        modo = "fecha"

    base = Venta.objects.filter(
        estado="pagada",
        fecha__date__gte=desde,
        fecha__date__lte=hasta,
    )

    resumen = base.aggregate(total=Sum("total"), cantidad=Count("id"))
    resumen["total"] = resumen["total"] or 0
    resumen["promedio"] = (
        round(resumen["total"] / resumen["cantidad"])
        if resumen["cantidad"] else 0
    )
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a

    por_medio = base.values("medio_pago").annotate(
        total=Sum("total"),
        cantidad=Count("id"),
    ).order_by("-total")
<<<<<<< HEAD
=======
    nombres_medio = dict(Venta.MEDIOS_PAGO)
    por_medio = [
        {**fila, "nombre": nombres_medio.get(fila["medio_pago"], fila["medio_pago"])}
        for fila in por_medio
    ]
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a

    por_punto = base.values("punto_venta__nombre").annotate(
        total=Sum("total"),
        cantidad=Count("id"),
    ).order_by("-total")

<<<<<<< HEAD
    mas_vendidos = (
        DetalleVenta.objects.filter(
            venta__estado="pagada",
            venta__fecha__date__range=(fecha_desde, fecha_hasta),
        )
        .values("producto__nombre")
        .annotate(
            total=Sum(
                ExpressionWrapper(
                    F("cantidad") * F("precio"),
                    output_field=IntegerField(),
                )
            ),
            cantidad=Sum("cantidad"),
        )
        .order_by("-cantidad")[:10]
    )

    entregados = Ticket.objects.filter(
        atendido=True,
        generado_en__date__range=(fecha_desde, fecha_hasta),
    ).exclude(tipo="cliente")

    espera_promedio = 0
    if entregados.exists():
        espera_promedio = round(
            sum(t.minutos_espera() for t in entregados)
            / entregados.count()
        )

    ventas_entregadas = [
        v
        for v in base.prefetch_related("detalles")
        if v.minutos_hasta_entrega() is not None
    ]
    entrega_promedio = 0
    if ventas_entregadas:
        entrega_promedio = round(
            sum(v.minutos_hasta_entrega() for v in ventas_entregadas)
            / len(ventas_entregadas)
        )

    # Tiempo promedio de permanencia en mesa (HU-23)
    liberaciones = HistorialAccion.objects.filter(
        accion="Liberación de mesa",
        fecha__date__range=(fecha_desde, fecha_hasta),
    ).values_list("detalle", flat=True)
    minutos_mesas = []
    for texto in liberaciones:
        coincidencia = re.search(r"ocupada\s+(\d+)\s+minutos", texto)
        if coincidencia:
            minutos_mesas.append(int(coincidencia.group(1)))
    permanencia_mesa_promedio = (
        round(sum(minutos_mesas) / len(minutos_mesas))
        if minutos_mesas
        else 0
    )

    # Reportes de control (HU-24): cierres de caja, anulaciones y consumos internos
    cierres_caja = (
        CierreCaja.objects.filter(
            fecha__date__range=(fecha_desde, fecha_hasta),
        )
        .select_related("caja", "caja__usuario", "caja__jornada")
        .order_by("-fecha")[:30]
    )
    ventas_anuladas = (
        Venta.objects.filter(
            estado="anulada",
            fecha__date__range=(fecha_desde, fecha_hasta),
        )
        .select_related("usuario", "punto_venta")
        .order_by("-fecha")[:30]
    )
    consumos_internos = (
        base.filter(
            medio_pago="interno",
            cliente_interno__isnull=False,
        )
        .values(
            "cliente_interno__nombre",
            "cliente_interno__rut",
            "cliente_interno__area",
        )
        .annotate(cantidad=Count("id"), total=Sum("total"))
        .order_by("-total")
    )

    # Comparación con el mismo día del año anterior
    anio_anterior = _mismo_dia_anio_anterior(fecha_hasta)
    ventas_dia_ref = Venta.objects.filter(
        estado="pagada",
        fecha__date=fecha_hasta,
    ).aggregate(total=Sum("total"), cantidad=Count("id"))
    ventas_anio_anterior = Venta.objects.filter(
        estado="pagada",
        fecha__date=anio_anterior,
    ).aggregate(total=Sum("total"), cantidad=Count("id"))

    comparacion = {
        "fecha_actual": fecha_hasta,
        "fecha_anterior": anio_anterior,
        "total_actual": ventas_dia_ref["total"] or 0,
        "total_anterior": ventas_anio_anterior["total"] or 0,
        "cantidad_actual": ventas_dia_ref["cantidad"] or 0,
        "cantidad_anterior": ventas_anio_anterior["cantidad"] or 0,
    }

    if comparacion["total_anterior"]:
        comparacion["variacion"] = round(
            (
                comparacion["total_actual"]
                - comparacion["total_anterior"]
            )
            / comparacion["total_anterior"]
            * 100,
            1,
        )
    else:
        comparacion["variacion"] = None

    # Tendencia de los últimos 7 días
    serie = []
    for dias in range(6, -1, -1):
        dia = fecha_hasta - timedelta(days=dias)
        total_dia = (
            Venta.objects.filter(
                estado="pagada",
                fecha__date=dia,
            ).aggregate(total=Sum("total"))["total"]
            or 0
        )
        total_anterior = (
            Venta.objects.filter(
                estado="pagada",
                fecha__date=_mismo_dia_anio_anterior(dia),
            ).aggregate(total=Sum("total"))["total"]
            or 0
        )
        serie.append(
            {
                "dia": dia.strftime("%d-%m"),
                "actual": total_dia,
                "anterior": total_anterior,
            }
        )
=======
    # Monto = precio cobrado x cantidad (antes sumaba solo el precio).
    mas_vendidos = (
        DetalleVenta.objects.filter(venta__in=base)
        .values("producto__nombre")
        .annotate(total=Sum(F("precio") * F("cantidad")))
        .annotate(cantidad=Sum("cantidad"))
        .order_by("-cantidad", "producto__nombre")[:10]
    )

    tiempos = _reporte_de_tiempos(desde, hasta)
    comparacion = _comparacion_anio_anterior(desde, hasta, modo, resumen)
    serie = _serie_diaria(desde, hasta, modo)
    control = _reporte_de_control(desde, hasta)
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a

    return render(
        request,
        "ventas/reportes.html",
        {
<<<<<<< HEAD
            "jornada": jornada,
            "fecha_desde": fecha_desde,
            "fecha_hasta": fecha_hasta,
=======
            "desde": desde,
            "hasta": hasta,
            "un_dia": desde == hasta,
            "modo": modo,
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
            "resumen": resumen,
            "por_medio": por_medio,
            "por_punto": por_punto,
            "mas_vendidos": mas_vendidos,
<<<<<<< HEAD
            "espera_promedio": espera_promedio,
            "entrega_promedio": entrega_promedio,
            "permanencia_mesa_promedio": permanencia_mesa_promedio,
            "cierres_caja": cierres_caja,
            "ventas_anuladas": ventas_anuladas,
            "consumos_internos": consumos_internos,
            "comparacion": comparacion,
            "serie": serie,
=======
            "tiempos": tiempos,
            "comparacion": comparacion,
            "serie": serie,
            "control": control,
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
        },
    )


<<<<<<< HEAD
@requiere_grupo("Administrador")
def exportar_reporte_csv(request):
    """Exporta las ventas del rango seleccionado a CSV seguro (HU-22)."""
    hoy = timezone.localdate()
    fecha_desde = _parsear_fecha(request.GET.get("desde"), hoy)
    fecha_hasta = _parsear_fecha(request.GET.get("hasta"), hoy)
    if fecha_desde > fecha_hasta:
        fecha_desde, fecha_hasta = fecha_hasta, fecha_desde

    ventas = (
        Venta.objects.filter(
            fecha__date__range=(fecha_desde, fecha_hasta),
        )
        .select_related(
            "usuario",
            "punto_venta",
            "mesa",
            "convenio",
            "cliente_interno",
        )
        .order_by("fecha")
    )

    nombre_archivo = (
        f"reporte_ventas_{fecha_desde:%Y%m%d}_{fecha_hasta:%Y%m%d}.csv"
    )
    respuesta = HttpResponse(content_type="text/csv; charset=utf-8-sig")
    respuesta["Content-Disposition"] = (
        f'attachment; filename="{nombre_archivo}"'
    )

    escritor = csv.writer(respuesta, delimiter=";")
    escritor.writerow(
        [
            "Folio",
            "Fecha",
            "Estado",
            "Tipo",
            "Punto de venta",
            "Mesa",
            "Usuario",
            "Medio de pago",
            "Convenio",
            "Cliente interno",
            "Subtotal",
            "Descuento",
            "Total",
            "Motivo anulacion",
        ]
    )
    for v in ventas:
        escritor.writerow(
            [
                _sanitizar_csv(v.codigo),
                timezone.localtime(v.fecha).strftime("%Y-%m-%d %H:%M:%S"),
                _sanitizar_csv(v.get_estado_display()),
                _sanitizar_csv(v.get_tipo_display()),
                _sanitizar_csv(v.punto_venta.nombre if v.punto_venta else ""),
                _sanitizar_csv(v.mesa.codigo if v.mesa else ""),
                _sanitizar_csv(v.usuario.username),
                _sanitizar_csv(v.get_medio_pago_display()),
                _sanitizar_csv(v.convenio.nombre if v.convenio else ""),
                _sanitizar_csv(
                    v.cliente_interno.nombre if v.cliente_interno else ""
                ),
                v.subtotal,
                v.descuento,
                v.total,
                _sanitizar_csv(v.motivo_anulacion),
            ]
        )

    _historial(
        request.user,
        "Exportación de reporte CSV",
        f"Período {fecha_desde:%d-%m-%Y} al {fecha_hasta:%d-%m-%Y}",
    )
    return respuesta
=======
MAX_DIAS_REPORTE = 366


def _rango_de_fechas(request, hoy):
    """Lee ?desde=AAAA-MM-DD&hasta=AAAA-MM-DD. Por defecto, hoy."""
    texto_desde = request.GET.get("desde", "").strip()
    texto_hasta = request.GET.get("hasta", "").strip()
    if not texto_desde and not texto_hasta:
        return hoy, hoy, None
    try:
        desde = date.fromisoformat(texto_desde) if texto_desde else hoy
        hasta = date.fromisoformat(texto_hasta) if texto_hasta else desde
    except ValueError:
        return hoy, hoy, "Fecha no válida. Se muestran los datos de hoy."
    if desde > hasta:
        desde, hasta = hasta, desde
    if hasta > hoy:
        return hoy, hoy, "No se pueden consultar fechas futuras."
    if (hasta - desde).days + 1 > MAX_DIAS_REPORTE:
        return hoy, hoy, "El rango máximo es de un año."
    return desde, hasta, None


def _mismo_dia_anio_anterior(fecha, modo="fecha"):
    """Fecha equivalente del año anterior.

    modo "fecha": misma fecha calendario (el 29 de febrero pasa al 28).
    modo "semana": mismo día de la semana, 52 semanas antes (364 días).
    """
    if modo == "semana":
        return fecha - timedelta(days=364)
    try:
        return fecha.replace(year=fecha.year - 1)
    except ValueError:
        return fecha.replace(year=fecha.year - 1, day=28)


def _totales_por_dia(desde, hasta):
    filas = (
        Venta.objects.filter(
            estado="pagada",
            fecha__date__gte=desde,
            fecha__date__lte=hasta,
        )
        .annotate(dia=TruncDate("fecha"))
        .values("dia")
        .annotate(total=Sum("total"), cantidad=Count("id"))
    )
    return {f["dia"]: f for f in filas}


def _comparacion_anio_anterior(desde, hasta, modo, resumen):
    desde_ant = _mismo_dia_anio_anterior(desde, modo)
    hasta_ant = _mismo_dia_anio_anterior(hasta, modo)
    anterior = Venta.objects.filter(
        estado="pagada",
        fecha__date__gte=desde_ant,
        fecha__date__lte=hasta_ant,
    ).aggregate(total=Sum("total"), cantidad=Count("id"))
    comparacion = {
        "desde_anterior": desde_ant,
        "hasta_anterior": hasta_ant,
        "total_actual": resumen["total"],
        "cantidad_actual": resumen["cantidad"],
        "total_anterior": anterior["total"] or 0,
        "cantidad_anterior": anterior["cantidad"] or 0,
        "variacion": None,
    }
    if comparacion["total_anterior"]:
        comparacion["variacion"] = round(
            (comparacion["total_actual"] - comparacion["total_anterior"])
            / comparacion["total_anterior"]
            * 100,
            1,
        )
    return comparacion


def _serie_diaria(desde, hasta, modo):
    """Totales por día para el gráfico: actual vs año anterior.

    Con un solo día se muestran los 7 días que terminan en esa fecha;
    con un rango, sus últimos 31 días como máximo.
    """
    if desde == hasta:
        inicio = hasta - timedelta(days=6)
    else:
        inicio = max(desde, hasta - timedelta(days=30))
    dias = [inicio + timedelta(days=n) for n in range((hasta - inicio).days + 1)]
    actuales = _totales_por_dia(inicio, hasta)
    anteriores = _totales_por_dia(
        _mismo_dia_anio_anterior(inicio, modo),
        _mismo_dia_anio_anterior(hasta, modo),
    )
    serie = []
    for dia in dias:
        dia_ant = _mismo_dia_anio_anterior(dia, modo)
        serie.append(
            {
                "dia": dia.strftime("%d-%m"),
                "actual": (actuales.get(dia) or {}).get("total") or 0,
                "anterior": (anteriores.get(dia_ant) or {}).get("total") or 0,
            }
        )
    return serie


def _promedio(valores):
    valores = [v for v in valores if v is not None]
    return round(sum(valores) / len(valores)) if valores else None


def _reporte_de_tiempos(desde, hasta):
    """Tiempos de preparación, entrega y uso de mesas (REQ-23)."""
    tickets = list(
        Ticket.objects.filter(
            atendido=True,
            generado_en__date__gte=desde,
            generado_en__date__lte=hasta,
        )
        .exclude(tipo="cliente")
        .select_related("venta__punto_venta")
    )

    por_punto = {}
    for t in tickets:
        nombre = (
            t.venta.punto_venta.nombre if t.venta.punto_venta else "Sin punto"
        )
        por_punto.setdefault(nombre, []).append(t)
    filas_punto = [
        {
            "punto": nombre,
            "pedidos": len(lista),
            "preparacion": _promedio(t.minutos_preparacion() for t in lista),
            "entrega": _promedio(t.minutos_hasta_entrega() for t in lista),
            "total": _promedio(t.minutos_espera() for t in lista),
        }
        for nombre, lista in sorted(por_punto.items())
    ]

    ocupaciones = list(
        OcupacionMesa.objects.filter(
            fin__isnull=False,
            inicio__date__gte=desde,
            inicio__date__lte=hasta,
        ).select_related("mesa")
    )
    por_mesa = {}
    for o in ocupaciones:
        por_mesa.setdefault(o.mesa.codigo, []).append(o.minutos)
    filas_mesa = sorted(
        (
            {
                "mesa": codigo,
                "usos": len(minutos),
                "promedio": _promedio(minutos),
                "total": sum(minutos),
            }
            for codigo, minutos in por_mesa.items()
        ),
        key=lambda f: (-f["usos"], f["mesa"]),
    )[:10]

    return {
        "pedidos": len(tickets),
        "preparacion": _promedio(t.minutos_preparacion() for t in tickets),
        "entrega": _promedio(t.minutos_hasta_entrega() for t in tickets),
        "espera": _promedio(t.minutos_espera() for t in tickets),
        "por_punto": filas_punto,
        "usos_mesa": len(ocupaciones),
        "mesa_promedio": _promedio(o.minutos for o in ocupaciones),
        "por_mesa": filas_mesa,
    }


def _reporte_de_control(desde, hasta):
    """Reporte de control para el administrador (REQ-24)."""
    cierres = (
        CierreCaja.objects.filter(
            fecha__date__gte=desde,
            fecha__date__lte=hasta,
        )
        .select_related("caja__usuario")
        .order_by("-fecha")
    )
    anuladas = (
        Venta.objects.filter(
            estado="anulada",
            fecha__date__gte=desde,
            fecha__date__lte=hasta,
        )
        .select_related("usuario")
        .order_by("-fecha")
    )
    consumo_interno = (
        Venta.objects.filter(
            estado="pagada",
            medio_pago="interno",
            fecha__date__gte=desde,
            fecha__date__lte=hasta,
        )
        .values("cliente_interno__nombre", "cliente_interno__rut")
        .annotate(cantidad=Count("id"), total=Sum("total"))
        .order_by("-total")
    )
    convenios = (
        Venta.objects.filter(
            estado="pagada",
            convenio__isnull=False,
            fecha__date__gte=desde,
            fecha__date__lte=hasta,
        )
        .values("convenio__nombre", "convenio__empresa")
        .annotate(
            cantidad=Count("id"),
            total=Sum("total"),
            descuento=Sum("descuento"),
        )
        .order_by("-cantidad")
    )
    precios_modificados = DetalleVenta.objects.filter(
        venta__estado="pagada",
        venta__fecha__date__gte=desde,
        venta__fecha__date__lte=hasta,
    ).exclude(precio=F("precio_original")).count()

    return {
        "cierres": cierres,
        "cierres_con_diferencia": sum(1 for c in cierres if c.diferencia),
        "suma_diferencias": sum(c.diferencia for c in cierres),
        "anuladas": anuladas,
        "total_anulado": sum(v.total for v in anuladas),
        "consumo_interno": consumo_interno,
        "convenios": convenios,
        "precios_modificados": precios_modificados,
    }
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a


@requiere_grupo("Administrador")
def historial(request):
<<<<<<< HEAD
    usuario_filtro = request.GET.get("usuario", "").strip()
    texto_filtro = request.GET.get("q", "").strip()

    acciones = HistorialAccion.objects.select_related("usuario")
    if usuario_filtro:
        acciones = acciones.filter(
            usuario__username__icontains=usuario_filtro
        )
    if texto_filtro:
        acciones = acciones.filter(
            Q(accion__icontains=texto_filtro)
            | Q(detalle__icontains=texto_filtro)
        )
    acciones = acciones.order_by("-fecha")[:200]
=======
    acciones = HistorialAccion.objects.select_related(
        "usuario"
    ).order_by("-fecha")
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a

    return render(
        request,
        "ventas/historial.html",
<<<<<<< HEAD
        {
            "acciones": acciones,
            "usuario_filtro": usuario_filtro,
            "texto_filtro": texto_filtro,
        },
=======
        {"acciones": _paginar(request, acciones)},
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
    )


# ===================================================================
# MANTENEDORES: CATEGORÍAS
# ===================================================================


@requiere_grupo("Administrador")
def categorias(request):
    return render(
        request,
        "ventas/categorias.html",
<<<<<<< HEAD
        {"categorias": Categoria.objects.all().order_by("nombre")},
=======
        {"categorias": _paginar(request, Categoria.objects.all().order_by("nombre"))},
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
    )


@requiere_grupo("Administrador")
def crear_categoria(request):
    if request.method == "POST":
        form = CategoriaForm(request.POST)
        if form.is_valid():
            categoria = form.save()
            _historial(
                request.user,
                "Alta de categoría",
                categoria.nombre,
            )
            messages.success(
                request,
                f"Categoría '{categoria.nombre}' creada.",
            )
            return redirect("categorias")
    else:
        form = CategoriaForm()

    return render(
        request,
        "ventas/formulario.html",
        {
            "form": form,
            "titulo": "Crear categoría",
            "volver_url": "categorias",
            "boton": "Guardar categoría",
        },
    )


@requiere_grupo("Administrador")
def editar_categoria(request, categoria_id):
    categoria = get_object_or_404(Categoria, id=categoria_id)

    if request.method == "POST":
        form = CategoriaForm(request.POST, instance=categoria)
        if form.is_valid():
            form.save()
            _historial(
                request.user,
                "Edición de categoría",
                categoria.nombre,
            )
            messages.success(
                request,
                "Categoría actualizada correctamente.",
            )
            return redirect("categorias")
    else:
        form = CategoriaForm(instance=categoria)

    return render(
        request,
        "ventas/formulario.html",
        {
            "form": form,
            "titulo": "Editar categoría",
            "volver_url": "categorias",
            "boton": "Guardar cambios",
        },
    )


@requiere_grupo("Administrador")
def desactivar_categoria(request, categoria_id):
    categoria = get_object_or_404(Categoria, id=categoria_id)

    if request.method == "POST":
        categoria.activa = not categoria.activa
        categoria.save(update_fields=["activa"])
        _historial(
            request.user,
            "Cambio de estado de categoría",
            f"{categoria.nombre}: activa={categoria.activa}",
        )
        messages.success(
            request,
            "Estado de la categoría actualizado.",
        )

    return redirect("categorias")


# ===================================================================
# MANTENEDORES: PRODUCTOS
# ===================================================================


@requiere_grupo("Administrador")
def administrar_productos(request):
    productos = Producto.objects.select_related(
        "categoria"
    ).order_by("nombre")

    return render(
        request,
        "ventas/productos_admin.html",
<<<<<<< HEAD
        {"productos": productos},
=======
        {"productos": _paginar(request, productos)},
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
    )


@requiere_grupo("Administrador")
def crear_producto(request):
    if request.method == "POST":
        form = ProductoForm(request.POST)
        if form.is_valid():
            producto = form.save()
            _historial(
                request.user,
                "Alta de producto",
                f"{producto.nombre} ${producto.precio}",
            )
            messages.success(
                request,
                f"Producto '{producto.nombre}' creado.",
            )
            return redirect("administrar_productos")
    else:
        form = ProductoForm()

    return render(
        request,
        "ventas/formulario.html",
        {
            "form": form,
            "titulo": "Crear producto",
            "volver_url": "administrar_productos",
            "boton": "Guardar producto",
        },
    )


@requiere_grupo("Administrador")
def editar_producto(request, producto_id):
    producto = get_object_or_404(Producto, id=producto_id)

    if request.method == "POST":
        form = ProductoForm(request.POST, instance=producto)
        if form.is_valid():
            form.save()
            _historial(
                request.user,
                "Edición de producto",
                producto.nombre,
            )
            messages.success(
                request,
                "Producto actualizado correctamente.",
            )
            return redirect("administrar_productos")
    else:
        form = ProductoForm(instance=producto)

    return render(
        request,
        "ventas/formulario.html",
        {
            "form": form,
            "titulo": "Editar producto",
            "volver_url": "administrar_productos",
            "boton": "Guardar cambios",
        },
    )


@requiere_grupo("Administrador")
def desactivar_producto(request, producto_id):
    producto = get_object_or_404(Producto, id=producto_id)

    if request.method == "POST":
        producto.activo = not producto.activo
        producto.save(update_fields=["activo"])
        _historial(
            request.user,
            "Cambio de estado de producto",
            f"{producto.nombre}: activo={producto.activo}",
        )
        messages.success(request, "Estado del producto actualizado.")

    return redirect("administrar_productos")


# ===================================================================
# MANTENEDORES: PUNTOS DE VENTA
# ===================================================================


@requiere_grupo("Administrador")
def puntos_venta(request):
    return render(
        request,
        "ventas/puntos_venta.html",
        {
<<<<<<< HEAD
            "puntos_venta": PuntoVenta.objects.all().order_by(
                "nombre"
=======
            "puntos_venta": _paginar(
                request, PuntoVenta.objects.all().order_by("nombre")
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
            )
        },
    )


@requiere_grupo("Administrador")
def crear_punto_venta(request):
    if request.method == "POST":
        form = PuntoVentaForm(request.POST)
        if form.is_valid():
            punto = form.save()
            _historial(
                request.user,
                "Alta de punto de venta",
                punto.nombre,
            )
            messages.success(
                request,
                f"Punto de venta '{punto.nombre}' creado.",
            )
            return redirect("puntos_venta")
    else:
        form = PuntoVentaForm()

    return render(
        request,
        "ventas/formulario.html",
        {
            "form": form,
            "titulo": "Crear punto de venta",
            "volver_url": "puntos_venta",
            "boton": "Guardar punto de venta",
        },
    )


@requiere_grupo("Administrador")
def editar_punto_venta(request, punto_id):
    punto = get_object_or_404(PuntoVenta, id=punto_id)

    if request.method == "POST":
        form = PuntoVentaForm(request.POST, instance=punto)
        if form.is_valid():
            form.save()
            _historial(
                request.user,
                "Edición de punto de venta",
                punto.nombre,
            )
            messages.success(
                request,
                "Punto de venta actualizado.",
            )
            return redirect("puntos_venta")
    else:
        form = PuntoVentaForm(instance=punto)

    return render(
        request,
        "ventas/formulario.html",
        {
            "form": form,
            "titulo": "Editar punto de venta",
            "volver_url": "puntos_venta",
            "boton": "Guardar cambios",
        },
    )


@requiere_grupo("Administrador")
def desactivar_punto_venta(request, punto_id):
    punto = get_object_or_404(PuntoVenta, id=punto_id)

    if request.method == "POST":
        punto.activo = not punto.activo
        punto.save(update_fields=["activo"])
        _historial(
            request.user,
            "Cambio de estado de punto de venta",
            f"{punto.nombre}: activo={punto.activo}",
        )
        messages.success(
            request,
            "Estado del punto de venta actualizado.",
        )

    return redirect("puntos_venta")


# ===================================================================
# MANTENEDORES: MESAS
# ===================================================================


@requiere_grupo("Administrador")
def administrar_mesas(request):
    return render(
        request,
        "ventas/mesas_admin.html",
<<<<<<< HEAD
        {"mesas": Mesa.objects.all().order_by("codigo")},
=======
        {"mesas": _paginar(request, Mesa.objects.all().order_by("codigo"))},
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
    )


@requiere_grupo("Administrador")
def crear_mesa(request):
    if request.method == "POST":
        form = MesaForm(request.POST)
        if form.is_valid():
            mesa = form.save()
            _historial(
                request.user,
                "Alta de mesa",
                mesa.codigo,
            )
            messages.success(
                request,
                f"Mesa {mesa.codigo} creada.",
            )
            return redirect("administrar_mesas")
    else:
        form = MesaForm()

    return render(
        request,
        "ventas/formulario.html",
        {
            "form": form,
            "titulo": "Crear mesa",
            "volver_url": "administrar_mesas",
            "boton": "Guardar mesa",
        },
    )


@requiere_grupo("Administrador")
def editar_mesa(request, mesa_id):
    mesa = get_object_or_404(Mesa, id=mesa_id)

    if request.method == "POST":
        form = MesaForm(request.POST, instance=mesa)
        if form.is_valid():
            form.save()
            _historial(
                request.user,
                "Edición de mesa",
                mesa.codigo,
            )
            messages.success(
                request,
                "Mesa actualizada correctamente.",
            )
            return redirect("administrar_mesas")
    else:
        form = MesaForm(instance=mesa)

    return render(
        request,
        "ventas/formulario.html",
        {
            "form": form,
            "titulo": "Editar mesa",
            "volver_url": "administrar_mesas",
            "boton": "Guardar cambios",
        },
    )


@requiere_grupo("Administrador")
def deshabilitar_mesa(request, mesa_id):
    mesa = get_object_or_404(Mesa, id=mesa_id)

    if request.method == "POST":
        if mesa.estado == "ocupada":
            messages.error(
                request,
                "No se puede deshabilitar una mesa ocupada.",
            )
        else:
            mesa.habilitada = not mesa.habilitada
            mesa.estado = (
                "disponible" if mesa.habilitada else "deshabilitada"
            )
            mesa.save(update_fields=["habilitada", "estado"])
            _historial(
                request.user,
                "Cambio de estado de mesa",
                f"{mesa.codigo}: habilitada={mesa.habilitada}",
            )
            messages.success(
                request,
                f"Mesa {mesa.codigo} actualizada.",
            )

    return redirect("administrar_mesas")


# ===================================================================
# MANTENEDORES: MENÚS POR PUNTO DE VENTA
# ===================================================================


@requiere_grupo("Administrador")
def menus(request):
    punto_id = request.GET.get("punto")
    puntos = PuntoVenta.objects.filter(activo=True).order_by("nombre")
    punto = None

    if punto_id:
        punto = PuntoVenta.objects.filter(id=punto_id).first()
    if punto is None:
        punto = puntos.first()

    items = MenuProducto.objects.none()
    if punto:
        items = MenuProducto.objects.filter(
            punto_venta=punto
        ).select_related("producto").order_by("posicion")

    return render(
        request,
        "ventas/menus.html",
<<<<<<< HEAD
        {"puntos": puntos, "punto": punto, "items": items},
=======
        {"puntos": puntos, "punto": punto, "items": _paginar(request, items)},
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
    )


@requiere_grupo("Administrador")
def crear_menu_producto(request):
    punto_id = request.GET.get("punto") or request.POST.get("punto")

    if request.method == "POST":
        form = MenuProductoForm(request.POST)
        if form.is_valid():
            item = form.save()
            _historial(
                request.user,
                "Alta en menú",
                f"{item.punto_venta}: {item.producto}",
            )
            messages.success(
                request,
                "Producto agregado al menú del punto de venta.",
            )
            return redirect(f"/gestion/menus/?punto={item.punto_venta_id}")
        messages.error(request, "Revisa los datos del formulario.")
    else:
        form = MenuProductoForm(
            initial={"punto_venta": punto_id} if punto_id else None
        )

    return render(
        request,
        "ventas/formulario.html",
        {
            "form": form,
            "titulo": "Agregar producto al menú",
            "volver_url": "menus",
            "boton": "Agregar al menú",
        },
    )


@requiere_grupo("Administrador")
def eliminar_menu_producto(request, item_id):
    item = get_object_or_404(MenuProducto, id=item_id)

    if request.method == "POST":
        punto_id = item.punto_venta_id
        detalle = f"{item.punto_venta}: {item.producto}"
        item.delete()
        _historial(request.user, "Baja de menú", detalle)
        messages.success(request, "Producto quitado del menú.")
        return redirect(f"/gestion/menus/?punto={punto_id}")

    return redirect("menus")


# ===================================================================
# MANTENEDORES: USUARIOS
# ===================================================================


@requiere_grupo("Administrador")
def usuarios(request):
    lista = (
        User.objects.select_related("perfil")
        .prefetch_related("groups")
        .order_by("username")
    )
    grupos_disponibles = Group.objects.filter(
        name__in=["Administrador", "Cajero", "Mesero", "Cocina"]
    ).order_by("name")
    return render(
        request,
        "ventas/usuarios.html",
        {
<<<<<<< HEAD
            "usuarios": lista,
=======
            "usuarios": _paginar(request, lista),
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
            "grupos_disponibles": grupos_disponibles,
        },
    )

@requiere_grupo("Administrador")
def asignar_rol(request, usuario_id):
    usuario = get_object_or_404(User, id=usuario_id)

    if request.method == "POST":
        grupo_id = request.POST.get("grupo")
        grupo = Group.objects.filter(
            id=grupo_id,
            name__in=["Administrador", "Cajero", "Mesero", "Cocina"],
        ).first()
        usuario.groups.clear()
        if grupo:
            usuario.groups.add(grupo)
            detalle = f"{usuario.username}: {grupo.name}"
        else:
            detalle = f"{usuario.username}: Sin rol"
        _historial(request.user, "Cambio de rol", detalle)
        messages.success(request, "Rol actualizado.")

    return redirect("usuarios")

@requiere_grupo("Administrador")
def crear_usuario(request):
    if request.method == "POST":
        form = UsuarioForm(request.POST)

        if form.is_valid():
            datos = form.cleaned_data

            with transaction.atomic():
                usuario = User.objects.create_user(
                    username=datos["username"],
                    email=datos["email"],
                    password=datos["password1"],
                    first_name=datos["first_name"],
                    last_name=datos["last_name"],
                )

                usuario.groups.add(datos["grupo"])
                PerfilUsuario.objects.create(
                    usuario=usuario,
                    rut=datos["rut"],
                )

                _historial(
                    request.user,
                    "Alta de usuario",
                    f"{usuario.username} ({datos['grupo']})",
                )

            messages.success(
                request,
                f"Usuario '{usuario.username}' creado.",
            )

            return redirect("usuarios")
    else:
        form = UsuarioForm()

    return render(
        request,
        "ventas/formulario.html",
        {
            "form": form,
            "titulo": "Crear usuario",
            "subtitulo": (
                "Alta de administradores, cajeros, meseros y cocina"
            ),
            "volver_url": "usuarios",
            "boton": "Crear usuario",
        },
    )

@requiere_grupo("Administrador")
def editar_usuario(request, usuario_id):
    usuario = get_object_or_404(User, id=usuario_id)
    perfil, _ = PerfilUsuario.objects.get_or_create(usuario=usuario)

    if request.method == "POST":
        form = UsuarioEditarForm(request.POST, usuario=usuario)
        if form.is_valid():
            datos = form.cleaned_data
            with transaction.atomic():
                usuario.first_name = datos["first_name"]
                usuario.last_name = datos["last_name"]
                usuario.email = datos["email"]
                usuario.save(
                    update_fields=["first_name", "last_name", "email"]
                )
                perfil.rut = datos["rut"]
                perfil.save(update_fields=["rut"])
                _historial(
                    request.user,
                    "Edición de usuario",
                    usuario.username,
                )
            messages.success(
                request,
                f"Datos de '{usuario.username}' actualizados.",
            )
            return redirect("usuarios")
    else:
        form = UsuarioEditarForm(
            usuario=usuario,
            initial={
                "first_name": usuario.first_name,
                "last_name": usuario.last_name,
                "rut": perfil.rut or "",
                "email": usuario.email,
            },
        )

    return render(
        request,
        "ventas/formulario.html",
        {
            "form": form,
            "titulo": f"Editar usuario {usuario.username}",
            "subtitulo": "El rol se cambia desde la lista de usuarios",
            "volver_url": "usuarios",
            "boton": "Guardar cambios",
        },
    )


@requiere_grupo("Administrador")
def cambiar_estado_usuario(request, usuario_id):
    usuario = get_object_or_404(User, id=usuario_id)

    if request.method == "POST":
        if usuario == request.user:
            messages.error(
                request,
                "No puedes desactivar tu propia cuenta.",
            )
        else:
            usuario.is_active = not usuario.is_active
            usuario.save(update_fields=["is_active"])
            _historial(
                request.user,
                "Cambio de estado de usuario",
                f"{usuario.username}: activo={usuario.is_active}",
            )
            messages.success(
                request,
                "Estado del usuario actualizado.",
            )
<<<<<<< HEAD
=======
            if not usuario.is_active and Caja.objects.filter(
                usuario=usuario, abierta=True
            ).exists():
                messages.warning(
                    request,
                    f"{usuario.get_full_name() or usuario.username} tenía su caja "
                    "abierta. Quedó abierta: la cerrarás tú, contando el "
                    "efectivo, al cerrar la jornada.",
                )
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a

    return redirect("usuarios")


# ===================================================================
# MANTENEDORES: CLIENTES INTERNOS, CONVENIOS Y COMENTARIOS
# ===================================================================


@requiere_grupo("Administrador")
def clientes_internos(request):
    return render(
        request,
        "ventas/clientes_internos.html",
        {
<<<<<<< HEAD
            "clientes": ClienteInterno.objects.all().order_by(
                "nombre"
=======
            "clientes": _paginar(
                request, ClienteInterno.objects.all().order_by("nombre")
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
            )
        },
    )


@requiere_grupo("Administrador")
def crear_cliente_interno(request):
    if request.method == "POST":
        form = ClienteInternoForm(request.POST)
        if form.is_valid():
            cliente = form.save()
            _historial(
                request.user,
                "Alta de cliente interno",
                cliente.nombre,
            )
            messages.success(
                request,
                f"Cliente interno '{cliente.nombre}' creado.",
            )
            return redirect("clientes_internos")
    else:
        form = ClienteInternoForm()

    return render(
        request,
        "ventas/formulario.html",
        {
            "form": form,
            "titulo": "Crear cliente interno",
            "subtitulo": "Trabajadores con consumo a crédito",
            "volver_url": "clientes_internos",
            "boton": "Guardar cliente",
        },
    )

@requiere_grupo("Administrador")
def editar_cliente_interno(request, cliente_id):
    objeto = get_object_or_404(ClienteInterno, id=cliente_id)
    if request.method == "POST":
        form = ClienteInternoForm(request.POST, instance=objeto)
        if form.is_valid():
            form.save()
            _historial(request.user, "Edición de cliente interno", objeto.nombre)
            messages.success(request, "Cliente interno actualizado.")
            return redirect("clientes_internos")
    else:
        form = ClienteInternoForm(instance=objeto)
    return render(request, "ventas/formulario.html", {
        "form": form,
        "titulo": "Editar cliente interno",
        "volver_url": "clientes_internos",
        "boton": "Guardar cambios",
    })

@requiere_grupo("Administrador")
def desactivar_cliente_interno(request, cliente_id):
    objeto = get_object_or_404(ClienteInterno, id=cliente_id)
    if request.method == "POST":
        objeto.activo = not objeto.activo
        objeto.save(update_fields=["activo"])
        _historial(request.user, "Cambio de estado de cliente interno", objeto.nombre)
        messages.success(request, "Estado actualizado.")
    return redirect("clientes_internos")


@requiere_grupo("Administrador")
def convenios(request):
    return render(
        request,
        "ventas/convenios.html",
<<<<<<< HEAD
        {"convenios": Convenio.objects.all().order_by("nombre")},
=======
        {"convenios": _paginar(request, Convenio.objects.all().order_by("nombre"))},
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
    )


@requiere_grupo("Administrador")
def crear_convenio(request):
    if request.method == "POST":
        form = ConvenioForm(request.POST)
        if form.is_valid():
            convenio = form.save()
            _historial(
                request.user,
                "Alta de convenio",
                convenio.nombre,
            )
            messages.success(
                request,
                f"Convenio '{convenio.nombre}' creado.",
            )
            return redirect("convenios")
    else:
        form = ConvenioForm()

    return render(
        request,
        "ventas/formulario.html",
        {
            "form": form,
            "titulo": "Crear convenio",
            "subtitulo": "Precios especiales autorizados",
            "volver_url": "convenios",
            "boton": "Guardar convenio",
        },
    )

@requiere_grupo("Administrador")
def editar_convenio(request, convenio_id):
    convenio = get_object_or_404(
        Convenio,
        id=convenio_id,
    )

    if request.method == "POST":
        form = ConvenioForm(
            request.POST,
            instance=convenio,
        )

        if form.is_valid():
            form.save()

            _historial(
                request.user,
                "Edición de convenio",
                convenio.nombre,
            )

            messages.success(
                request,
                "Convenio actualizado correctamente.",
            )

            return redirect("convenios")
    else:
        form = ConvenioForm(
            instance=convenio,
        )

    return render(
        request,
        "ventas/formulario.html",
        {
            "form": form,
            "titulo": "Editar convenio",
            "subtitulo": "Modificar convenio existente",
            "volver_url": "convenios",
            "boton": "Guardar cambios",
        },
    )


@requiere_grupo("Administrador")
def desactivar_convenio(request, convenio_id):
    convenio = get_object_or_404(
        Convenio,
        id=convenio_id,
    )

    if request.method == "POST":
        convenio.activo = not convenio.activo
        convenio.save(
            update_fields=["activo"]
        )

        estado = (
            "activado"
            if convenio.activo
            else "desactivado"
        )

        _historial(
            request.user,
            "Cambio de estado de convenio",
            f"{convenio.nombre}: {estado}",
        )

        messages.success(
            request,
            f"Convenio {estado} correctamente.",
        )

    return redirect("convenios")

@requiere_grupo("Administrador")
def comentarios(request):
    return render(
        request,
        "ventas/comentarios.html",
        {
<<<<<<< HEAD
            "comentarios": ObservacionProducto.objects.select_related(
                "producto"
            ).order_by("producto__nombre", "texto")
=======
            "comentarios": _paginar(
                request,
                ObservacionProducto.objects.select_related(
                    "producto"
                ).order_by("producto__nombre", "texto"),
            )
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
        },
    )


@requiere_grupo("Administrador")
def crear_comentario(request):
    if request.method == "POST":
        form = ObservacionProductoForm(request.POST)

        if form.is_valid():
            comentario = form.save()

            _historial(
                request.user,
                "Alta de comentario predefinido",
                comentario.texto,
            )

            messages.success(
                request,
                "Comentario creado correctamente.",
            )

            return redirect("comentarios")
    else:
        form = ObservacionProductoForm()

    return render(
        request,
        "ventas/formulario.html",
        {
            "form": form,
            "titulo": "Crear comentario predefinido",
            "volver_url": "comentarios",
            "boton": "Guardar comentario",
        },
    )

@requiere_grupo("Administrador")
def editar_comentario(request, comentario_id):
    comentario = get_object_or_404(
        ObservacionProducto,
        id=comentario_id,
    )

    if request.method == "POST":
        form = ObservacionProductoForm(
            request.POST,
            instance=comentario,
        )

        if form.is_valid():
            form.save()

            _historial(
                request.user,
                "Edición de comentario predefinido",
                comentario.texto,
            )

            messages.success(
                request,
                "Comentario actualizado correctamente.",
            )

            return redirect("comentarios")
    else:
        form = ObservacionProductoForm(
            instance=comentario,
        )

    return render(
        request,
        "ventas/formulario.html",
        {
            "form": form,
            "titulo": "Editar comentario predefinido",
            "volver_url": "comentarios",
            "boton": "Guardar cambios",
        },
    )


@requiere_grupo("Administrador")
def desactivar_comentario(request, comentario_id):
    comentario = get_object_or_404(
        ObservacionProducto,
        id=comentario_id,
    )

    if request.method == "POST":
        comentario.activo = not comentario.activo
        comentario.save(
            update_fields=["activo"]
        )

        estado = (
            "activado"
            if comentario.activo
            else "desactivado"
        )

        _historial(
            request.user,
            "Cambio de estado de comentario predefinido",
            f"{comentario.texto}: {estado}",
        )

        messages.success(
            request,
            f"Comentario {estado} correctamente.",
        )

    return redirect("comentarios")

@requiere_grupo("Administrador")
def impresoras(request):
    return render(
        request,
        "ventas/impresoras.html",
        {
<<<<<<< HEAD
            "impresoras": PuntoImpresion.objects.all().order_by(
                "tipo"
=======
            "impresoras": _paginar(
                request, PuntoImpresion.objects.all().order_by("tipo")
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
            )
        },
    )


@requiere_grupo("Administrador")
def crear_impresora(request):
    if request.method == "POST":
        form = PuntoImpresionForm(request.POST)
        if form.is_valid():
            impresora = form.save()
            _historial(
                request.user,
                "Alta de punto de impresión",
                str(impresora),
            )
            return redirect("impresoras")
    else:
        form = PuntoImpresionForm()

    return render(
        request,
        "ventas/formulario.html",
        {
            "form": form,
            "titulo": "Crear punto de impresión",
            "volver_url": "impresoras",
            "boton": "Guardar",
        },
    )

@requiere_grupo("Administrador")
def editar_impresora(request, impresora_id):
    impresora = get_object_or_404(
        PuntoImpresion,
        id=impresora_id,
    )

    if request.method == "POST":
        form = PuntoImpresionForm(
            request.POST,
            instance=impresora,
        )

        if form.is_valid():
            form.save()

            _historial(
                request.user,
                "Edición de punto de impresión",
                str(impresora),
            )

            messages.success(
                request,
                "Punto de impresión actualizado correctamente.",
            )

            return redirect("impresoras")
    else:
        form = PuntoImpresionForm(
            instance=impresora,
        )

    return render(
        request,
        "ventas/formulario.html",
        {
            "form": form,
            "titulo": "Editar punto de impresión",
            "volver_url": "impresoras",
            "boton": "Guardar cambios",
        },
    )


@requiere_grupo("Administrador")
def desactivar_impresora(request, impresora_id):
    impresora = get_object_or_404(
        PuntoImpresion,
        id=impresora_id,
    )

    if request.method == "POST":
        impresora.activo = not impresora.activo
        impresora.save(
            update_fields=["activo"]
        )

        estado = (
            "activado"
            if impresora.activo
            else "desactivado"
        )

        _historial(
            request.user,
            "Cambio de estado de punto de impresión",
            f"{impresora}: {estado}",
        )

        messages.success(
            request,
            f"Punto de impresión {estado} correctamente.",
        )

    return redirect("impresoras")

# ===================================================================
# ERRORES PERSONALIZADOS
# ===================================================================


def error_404(request, exception=None):
    return render(request, "404.html", status=404)


def error_500(request):
    # Sin datos de sesión: debe mostrarse aunque falle lo demás.
    from django.http import HttpResponseServerError
    from django.template import loader

    return HttpResponseServerError(loader.get_template("500.html").render())


def error_403(request, exception=None):
<<<<<<< HEAD
    return render(request, "403.html", status=403)
=======
    return render(request, "403.html", status=403)
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
