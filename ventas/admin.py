from django.contrib import admin

from .models import Caja
from .models import Categoria
from .models import CierreCaja
from .models import ClienteInterno
<<<<<<< HEAD
=======
from .models import ObservacionProducto
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
from .models import Convenio
from .models import DetalleVenta
from .models import HistorialAccion
from .models import Jornada
from .models import MenuProducto
from .models import Mesa
<<<<<<< HEAD
from .models import MovimientoCaja
from .models import ObservacionProducto
from .models import Pago
from .models import PerfilUsuario
=======
from .models import OcupacionMesa
from .models import MovimientoCaja
from .models import Pago
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
from .models import Producto
from .models import PuntoImpresion
from .models import PuntoVenta
from .models import Ticket
from .models import Venta


class DetalleInline(admin.TabularInline):
    model = DetalleVenta
    extra = 0


@admin.register(Venta)
class VentaAdmin(admin.ModelAdmin):
    list_display = (
        "codigo",
        "fecha",
        "usuario",
        "punto_venta",
        "mesa",
        "tipo",
        "medio_pago",
        "total",
        "estado",
    )
    list_filter = ("estado", "tipo", "medio_pago", "punto_venta")
    search_fields = ("codigo", "usuario__username")
    inlines = [DetalleInline]
    readonly_fields = ("codigo", "fecha")


@admin.register(Producto)
class ProductoAdmin(admin.ModelAdmin):
    list_display = ("nombre", "categoria", "precio", "tipo", "activo")
    list_filter = ("tipo", "activo", "categoria")
    search_fields = ("nombre", "codigo")


@admin.register(Mesa)
class MesaAdmin(admin.ModelAdmin):
    list_display = ("codigo", "estado", "habilitada", "fecha_ocupacion")
    list_filter = ("estado", "habilitada")


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
<<<<<<< HEAD
    list_display = ("id", "venta", "tipo", "generado_en", "atendido")
    list_filter = ("tipo", "atendido")
=======
    list_display = (
        "id", "venta", "tipo", "generado_en",
        "listo", "fecha_listo", "atendido", "fecha_atencion",
    )
    list_filter = ("tipo", "listo", "atendido")
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a


@admin.register(Caja)
class CajaAdmin(admin.ModelAdmin):
    list_display = (
        "usuario",
        "jornada",
        "monto_inicial",
        "abierta",
        "fecha_apertura",
    )
    list_filter = ("abierta",)


@admin.register(CierreCaja)
class CierreCajaAdmin(admin.ModelAdmin):
    list_display = (
        "caja",
        "monto_esperado",
        "monto_contado",
        "diferencia",
        "fecha",
    )


<<<<<<< HEAD
@admin.register(PerfilUsuario)
class PerfilUsuarioAdmin(admin.ModelAdmin):
    list_display = ("usuario", "rut", "intentos_fallidos", "bloqueado_hasta")
    search_fields = ("usuario__username", "rut")


@admin.register(HistorialAccion)
class HistorialAccionAdmin(admin.ModelAdmin):
    """Historial de auditoría inmutable (AM-09, sección 9.2)."""

    list_display = ("fecha", "usuario", "accion", "detalle")
    list_filter = ("accion", "fecha")
    search_fields = ("usuario__username", "accion", "detalle")
    readonly_fields = ("usuario", "accion", "detalle", "fecha")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


admin.site.register(Categoria)
=======
admin.site.register(Categoria)
admin.site.register(OcupacionMesa)
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
admin.site.register(PuntoVenta)
admin.site.register(PuntoImpresion)
admin.site.register(MenuProducto)
admin.site.register(ObservacionProducto)
admin.site.register(Convenio)
admin.site.register(ClienteInterno)
admin.site.register(Jornada)
admin.site.register(MovimientoCaja)
admin.site.register(Pago)
<<<<<<< HEAD

admin.site.site_header = "Parque Safari · Administración"
admin.site.site_title = "Parque Safari"
admin.site.index_title = "Módulos del sistema"
=======
admin.site.register(HistorialAccion)

admin.site.site_header = "Parque Safari · Administración"
admin.site.site_title = "Parque Safari"
admin.site.index_title = "Módulos del sistema"
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
