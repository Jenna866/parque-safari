import json
import logging
from datetime import date
from datetime import timedelta

from django.contrib import messages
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
from django.shortcuts import get_object_or_404
from django.shortcuts import redirect
from django.shortcuts import render
from django.utils import timezone

from .decorators import requiere_cualquier_grupo
from .decorators import requiere_grupo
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
from .models import OcupacionMesa
from .models import MovimientoCaja
from .models import Pago
from .models import PerfilUsuario
from .models import Producto
from .models import PuntoImpresion
from .models import PuntoVenta
from .models import Ticket
from .models import Venta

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
            )
        )
    return creados


# ===================================================================
# INICIO
# ===================================================================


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
# JORNADA Y CAJA
# ===================================================================


@requiere_cualquier_grupo("Administrador", "Cajero")
def abrir_caja(request):
    jornada = Jornada.activa()
    caja = Caja.activa_de(request.user)

    if caja:
        messages.info(request, "Tu caja ya está abierta.")
        return redirect("inicio")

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
    # Primero la caja que quedó abierta en un día anterior, si existe.
    caja = Caja.pendiente_de(request.user) or Caja.activa_de(request.user)
    if caja is None:
        _contexto_caja(request)
        return redirect("abrir_caja")
    jornada = caja.jornada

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

            messages.success(
                request,
                "Caja cerrada. Diferencia de cuadratura: "
                f"{pesos(cierre.diferencia)}.",
            )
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
    cierre = get_object_or_404(CierreCaja, id=cierre_id)
    return render(
        request,
        "ventas/caja_comprobante.html",
        {"cierre": cierre},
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

    if jornada is None:
        messages.info(request, "No hay una jornada abierta.")
        return redirect("inicio")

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
            return redirect("inicio")

        with transaction.atomic():
            # Fin del día: se liberan las mesas y se cierran los tickets
            # pendientes, para que la jornada siguiente parta de cero.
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

        messages.success(
            request,
            f"Jornada del {jornada.fecha:%d-%m-%Y} cerrada correctamente.",
        )
        return redirect("inicio")

    return render(
        request,
        "ventas/jornada_cerrada.html",
        {"jornada": jornada, "es_anterior": es_anterior,
         "cajas_pendientes": cajas_pendientes,
         "pedidos_pendientes": pedidos_pendientes,
         "motivo": "Cliente se retiró sin pagar"},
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

    items_menu = MenuProducto.objects.none()
    if punto:
        items_menu = (
            MenuProducto.objects.filter(
                punto_venta=punto,
                producto__activo=True,
            )
            .select_related("producto", "producto__categoria")
            # Agrupado por categoría (cada filtro aparece una sola vez) y,
            # dentro de cada una, según la posición definida en el menú.
            .order_by("producto__categoria__nombre", "posicion", "producto__nombre")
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
        "pedido_base": pedido_base,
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
    if pedido_base:
        # Lo agregado se suma a la cuenta de la mesa: se cobra al final.
        tipo = "mesa"
        medio_pago = "efectivo"
        mesa_id = ""
        cliente_id = ""
        convenio_id = ""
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
    if tipo == "mesa" and pedido_base is None:
        if not mesa_id:
            errores.append("Debes elegir o escribir una mesa.")
        else:
            mesa, error_mesa = _buscar_mesa_libre(mesa_id)
            if error_mesa:
                errores.append(error_mesa)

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
            mesa.ocupar()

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
    # Filtros por estado y por folio (aporte de Wayans Crespo).
    estado_filtro = request.GET.get("estado", "").strip()
    folio_filtro = request.GET.get("q", "").strip()

    ventas = Venta.objects.none()
    por_estado = {}
    if jornada:
        ventas = (
            Venta.objects.filter(jornada=jornada)
            .select_related("usuario", "mesa", "punto_venta")
            .prefetch_related("detalles__producto")
            .order_by("-fecha")
        )
        # Cantidad por estado para los botones de filtro (un toque filtra).
        por_estado = dict(
            Venta.objects.filter(jornada=jornada)
            .order_by().values_list("estado").annotate(n=Count("id"))
        )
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
            "botones_estado": [
                ("", "Todas", sum(por_estado.values())),
                ("pagada", "Pagadas", por_estado.get("pagada", 0)),
                ("abierta", "Por cobrar", por_estado.get("abierta", 0)),
                ("anulada", "Anuladas", por_estado.get("anulada", 0)),
            ],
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

    # Un pedido de un día anterior no se cobra en la caja de hoy: cada día
    # cuadra con su propio dinero. El administrador lo anula con su motivo.
    if _es_de_jornada_anterior(venta):
        messages.error(request, _aviso_pedido_anterior(venta))
        return redirect("mesas")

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

        recibido = venta.total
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
            elif recibido < venta.total:
                errores.append(
                    "El efectivo recibido es menor que el total."
                )
            else:
                vuelto = recibido - venta.total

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
            venta.estado = "pagada"
            venta.caja = caja_cobro
            venta.save(
                update_fields=[
                    "medio_pago",
                    "cliente_interno",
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
                minutos = mesa.liberar()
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

    # Aviso: se puede cobrar antes de entregar (el cliente quiere pagar
    # altiro), pero el cajero debe saber qué falta y la mesa no se libera
    # por defecto, porque la gente sigue esperando su pedido.
    sin_entregar = [d for d in venta.detalles.all() if not d.entregado]
    tickets_pendientes = list(
        venta.tickets.filter(tipo__in=["cocina", "barra"], atendido=False)
    )
    return render(
        request,
        "ventas/cobrar.html",
        {
            "venta": venta,
            "clientes": ClienteInterno.objects.filter(activo=True),
            "sin_entregar": sin_entregar,
            "tickets_pendientes": tickets_pendientes,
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
            venta.mesa.liberar()

        _historial(
            request.user,
            "Anulación de venta",
            f"{venta.codigo}: {motivo}",
        )

    messages.success(request, "Venta anulada correctamente.")
    if venta.mesa_id:
        return redirect("mesas")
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
    if request.method != "POST":
        return redirect("tickets")

    with transaction.atomic():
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
            "ventas_abiertas": ventas_abiertas,
            "hay_anteriores": any(v.de_jornada_anterior for v in ventas_abiertas),
        },
    )


@requiere_cualquier_grupo("Administrador", "Cajero", "Mesero")
def liberar_mesa(request, mesa_id):
    mesa = get_object_or_404(Mesa, id=mesa_id)

    if request.method != "POST":
        return redirect("mesas")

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

    if _es_de_jornada_anterior(venta):
        messages.error(request, _aviso_pedido_anterior(venta))
        return redirect("mesas")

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

            origen.liberar()
            destino.ocupar()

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

    por_medio = base.values("medio_pago").annotate(
        total=Sum("total"),
        cantidad=Count("id"),
    ).order_by("-total")
    nombres_medio = dict(Venta.MEDIOS_PAGO)
    por_medio = [
        {**fila, "nombre": nombres_medio.get(fila["medio_pago"], fila["medio_pago"])}
        for fila in por_medio
    ]

    por_punto = base.values("punto_venta__nombre").annotate(
        total=Sum("total"),
        cantidad=Count("id"),
    ).order_by("-total")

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

    return render(
        request,
        "ventas/reportes.html",
        {
            "desde": desde,
            "hasta": hasta,
            "un_dia": desde == hasta,
            "modo": modo,
            "resumen": resumen,
            "por_medio": por_medio,
            "por_punto": por_punto,
            "mas_vendidos": mas_vendidos,
            "tiempos": tiempos,
            "comparacion": comparacion,
            "serie": serie,
            "control": control,
        },
    )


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


@requiere_grupo("Administrador")
def historial(request):
    acciones = HistorialAccion.objects.select_related(
        "usuario"
    ).order_by("-fecha")

    return render(
        request,
        "ventas/historial.html",
        {"acciones": _paginar(request, acciones)},
    )


# ===================================================================
# MANTENEDORES: CATEGORÍAS
# ===================================================================


@requiere_grupo("Administrador")
def categorias(request):
    return render(
        request,
        "ventas/categorias.html",
        {"categorias": _paginar(request, Categoria.objects.all().order_by("nombre"))},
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
        {"productos": _paginar(request, productos)},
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
            "puntos_venta": _paginar(
                request, PuntoVenta.objects.all().order_by("nombre")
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
        {"mesas": _paginar(request, Mesa.objects.all().order_by("codigo"))},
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
        {"puntos": puntos, "punto": punto, "items": _paginar(request, items)},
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
            "usuarios": _paginar(request, lista),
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
            if not usuario.is_active and Caja.objects.filter(
                usuario=usuario, abierta=True
            ).exists():
                messages.warning(
                    request,
                    f"{usuario.get_full_name() or usuario.username} tenía su caja "
                    "abierta. Quedó abierta: la cerrarás tú, contando el "
                    "efectivo, al cerrar la jornada.",
                )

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
            "clientes": _paginar(
                request, ClienteInterno.objects.all().order_by("nombre")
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
        {"convenios": _paginar(request, Convenio.objects.all().order_by("nombre"))},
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
            "comentarios": _paginar(
                request,
                ObservacionProducto.objects.select_related(
                    "producto"
                ).order_by("producto__nombre", "texto"),
            )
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
            "impresoras": _paginar(
                request, PuntoImpresion.objects.all().order_by("tipo")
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
    return render(request, "403.html", status=403)