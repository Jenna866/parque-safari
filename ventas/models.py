from django.contrib.auth.models import User
from django.db import models
from django.db.models import Sum
from django.utils import timezone


# ===================================================================
# CATÁLOGOS
# ===================================================================


class Categoria(models.Model):
    nombre = models.CharField(max_length=100, unique=True)
    activa = models.BooleanField(default=True)

    class Meta:
        verbose_name = "categoría"
        verbose_name_plural = "categorías"
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre


class PuntoVenta(models.Model):
    codigo = models.CharField(max_length=20, unique=True)
    nombre = models.CharField(max_length=100)
    ubicacion = models.CharField(max_length=150)
    usa_mesas = models.BooleanField(default=False)
    activo = models.BooleanField(default=True)

    class Meta:
        verbose_name = "punto de venta"
        verbose_name_plural = "puntos de venta"
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre


class PuntoImpresion(models.Model):
    """Los tres puntos de impresión del restaurante (REQ-11)."""

    TIPOS = [
        ("cocina", "Cocina"),
        ("barra", "Barra"),
        ("cliente", "Comprobante de cliente"),
    ]

    nombre = models.CharField(max_length=80)
    tipo = models.CharField(max_length=20, choices=TIPOS)
    punto_venta = models.ForeignKey(
        PuntoVenta,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="impresoras",
    )
    activo = models.BooleanField(default=True)

    class Meta:
        verbose_name = "punto de impresión"
        verbose_name_plural = "puntos de impresión"
        ordering = ["tipo", "nombre"]

    def __str__(self):
        return f"{self.nombre} ({self.get_tipo_display()})"


class Producto(models.Model):
    TIPOS = [
        ("elaboracion", "Elaboración propia"),
        ("terminado", "Producto terminado"),
        ("juego", "Ticket de juego"),
    ]

    codigo = models.CharField(
        max_length=30,
        unique=True,
        null=True,
        blank=True,
    )
    nombre = models.CharField(max_length=100)
    categoria = models.ForeignKey(
        Categoria,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="productos",
    )
    precio = models.PositiveIntegerField()
    tipo = models.CharField(
        max_length=20,
        choices=TIPOS,
        default="terminado",
    )
    activo = models.BooleanField(default=True)

    class Meta:
        verbose_name = "producto"
        verbose_name_plural = "productos"
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre

    @property
    def va_a_cocina(self):
        return self.tipo == "elaboracion"


class MenuProducto(models.Model):
    """Productos que ofrece cada punto de venta (REQ-5)."""

    punto_venta = models.ForeignKey(
        PuntoVenta,
        on_delete=models.CASCADE,
        related_name="menu_productos",
    )
    producto = models.ForeignKey(
        Producto,
        on_delete=models.PROTECT,
        related_name="menus",
    )
    posicion = models.PositiveIntegerField(default=1)

    class Meta:
        ordering = ["posicion"]
        constraints = [
            models.UniqueConstraint(
                fields=["punto_venta", "producto"],
                name="producto_unico_por_punto_venta",
            ),
        ]

    def __str__(self):
        return f"{self.punto_venta.nombre} - {self.producto.nombre}"


class ObservacionProducto(models.Model):
    """Comentario rápido de un producto de elaboración propia (REQ-14).

    Cada producto tiene sus propios comentarios: por ejemplo, "Sin palta"
    para el completo o "Bien cocido" para el churrasco.
    """

    producto = models.ForeignKey(
        "Producto",
        on_delete=models.CASCADE,
        related_name="comentarios",
        null=True,
    )
    texto = models.CharField(max_length=120)
    activo = models.BooleanField(default=True)

    class Meta:
        verbose_name = "observación de producto"
        verbose_name_plural = "observaciones de producto"
        ordering = ["producto__nombre", "texto"]
        constraints = [
            models.UniqueConstraint(
                fields=["producto", "texto"],
                name="comentario_unico_por_producto",
            )
        ]

    def __str__(self):
        if self.producto_id:
            return f"{self.producto.nombre}: {self.texto}"
        return self.texto


class Convenio(models.Model):
    """Convenios con empresas que autorizan precios especiales (REQ-9)."""

    nombre = models.CharField(max_length=100, unique=True)
    empresa = models.CharField(max_length=120)
    descuento = models.PositiveSmallIntegerField(
        default=0,
        help_text="Porcentaje de descuento autorizado (0 a 100).",
    )
    activo = models.BooleanField(default=True)

    class Meta:
        verbose_name = "convenio"
        verbose_name_plural = "convenios"
        ordering = ["nombre"]

    def __str__(self):
        return f"{self.nombre} ({self.descuento}%)"


# ===================================================================
# MESAS
# ===================================================================


class Mesa(models.Model):
    ESTADOS = [
        ("disponible", "Disponible"),
        ("ocupada", "Ocupada"),
        ("deshabilitada", "Deshabilitada"),
    ]

    codigo = models.CharField(max_length=2, unique=True)
    estado = models.CharField(
        max_length=20,
        choices=ESTADOS,
        default="disponible",
    )
    habilitada = models.BooleanField(default=True)
    fecha_ocupacion = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "mesa"
        verbose_name_plural = "mesas"
        ordering = ["codigo"]

    def __str__(self):
        return self.codigo

    @property
    def minutos_ocupada(self):
        if not self.fecha_ocupacion:
            return 0
        delta = timezone.now() - self.fecha_ocupacion
        return int(delta.total_seconds() // 60)

    @property
    def venta_activa(self):
        return (
            self.ventas.filter(estado="abierta")
            .order_by("-fecha")
            .first()
        )

<<<<<<< HEAD
=======
    def ocupar(self):
        """Marca la mesa como ocupada y abre su registro de ocupación.

        Si ya estaba ocupada (otro pedido en la misma mesa), se mantiene
        la hora de inicio original.
        """
        if self.estado == "ocupada" and self.fecha_ocupacion:
            return
        self.estado = "ocupada"
        self.fecha_ocupacion = timezone.now()
        self.save(update_fields=["estado", "fecha_ocupacion"])
        OcupacionMesa.objects.create(mesa=self, inicio=self.fecha_ocupacion)

    def liberar(self):
        """Deja la mesa disponible y guarda cuánto tiempo estuvo en uso.

        Devuelve los minutos de ocupación.
        """
        minutos = self.minutos_ocupada
        ahora = timezone.now()
        OcupacionMesa.objects.filter(mesa=self, fin__isnull=True).update(
            fin=ahora
        )
        self.estado = "disponible"
        self.fecha_ocupacion = None
        self.save(update_fields=["estado", "fecha_ocupacion"])
        return minutos


class OcupacionMesa(models.Model):
    """Cada uso de una mesa: desde que se ocupa hasta que se libera (REQ-19)."""

    mesa = models.ForeignKey(
        Mesa,
        on_delete=models.PROTECT,
        related_name="ocupaciones",
    )
    inicio = models.DateTimeField(db_index=True)
    fin = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "ocupación de mesa"
        verbose_name_plural = "ocupaciones de mesa"
        ordering = ["-inicio"]

    def __str__(self):
        return f"Mesa {self.mesa_id} desde {self.inicio:%d-%m %H:%M}"

    @property
    def minutos(self):
        if not self.fin:
            return None
        return int((self.fin - self.inicio).total_seconds() // 60)

>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a

# ===================================================================
# JORNADA Y CAJA
# ===================================================================


class Jornada(models.Model):
    fecha = models.DateField(default=timezone.localdate, unique=True)
    abierta = models.BooleanField(default=True)
    fecha_apertura = models.DateTimeField(auto_now_add=True)
    fecha_cierre = models.DateTimeField(null=True, blank=True)
    usuario_apertura = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="jornadas_abiertas",
        null=True,
        blank=True,
    )
    usuario_cierre = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="jornadas_cerradas",
        null=True,
        blank=True,
    )

    class Meta:
        verbose_name = "jornada"
        verbose_name_plural = "jornadas"
        ordering = ["-fecha"]

    def __str__(self):
        return f"Jornada {self.fecha:%d-%m-%Y}"

    @classmethod
    def activa(cls):
        return cls.objects.filter(
            fecha=timezone.localdate(),
            abierta=True,
        ).first()

<<<<<<< HEAD
=======
    @classmethod
    def pendiente_anterior(cls):
        """Jornada de un día anterior que quedó sin cerrar (la más antigua)."""
        return (
            cls.objects.filter(abierta=True, fecha__lt=timezone.localdate())
            .order_by("fecha")
            .first()
        )

>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a

class Caja(models.Model):
    """Caja chica individual de cada cajero (REQ-4)."""

    usuario = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="cajas",
    )
    jornada = models.ForeignKey(
        Jornada,
        on_delete=models.PROTECT,
        related_name="cajas",
    )
    monto_inicial = models.PositiveIntegerField(default=0)
    abierta = models.BooleanField(default=True)
    fecha_apertura = models.DateTimeField(auto_now_add=True)
    fecha_cierre = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "caja"
        verbose_name_plural = "cajas"
        constraints = [
            models.UniqueConstraint(
                fields=["usuario", "jornada"],
                condition=models.Q(abierta=True),
                name="una_caja_abierta_por_usuario_jornada",
            ),
        ]

    def __str__(self):
        return f"Caja de {self.usuario.username} - {self.jornada.fecha}"

    @classmethod
<<<<<<< HEAD
=======
    def pendiente_de(cls, usuario):
        """Caja del usuario que quedó abierta en una jornada anterior."""
        return (
            cls.objects.filter(
                usuario=usuario,
                abierta=True,
                jornada__abierta=True,
                jornada__fecha__lt=timezone.localdate(),
            )
            .select_related("jornada")
            .order_by("jornada__fecha")
            .first()
        )

    @classmethod
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
    def activa_de(cls, usuario):
        jornada = Jornada.activa()
        if not jornada:
            return None
        return cls.objects.filter(
            usuario=usuario,
            jornada=jornada,
            abierta=True,
        ).first()

    def total_ventas(self):
        return (
            self.ventas.filter(estado="pagada").aggregate(
                total=Sum("total")
            )["total"]
            or 0
        )

    def total_efectivo(self):
        return (
            self.ventas.filter(
                estado="pagada",
                medio_pago="efectivo",
            ).aggregate(total=Sum("total"))["total"]
            or 0
        )

    def total_ingresos(self):
        return (
            self.movimientos.filter(tipo="ingreso").aggregate(
                total=Sum("monto")
            )["total"]
            or 0
        )

    def total_retiros(self):
        return (
            self.movimientos.filter(tipo="retiro").aggregate(
                total=Sum("monto")
            )["total"]
            or 0
        )

    def efectivo_esperado(self):
        """Efectivo que debería haber en la caja al cerrar."""
        return (
            self.monto_inicial
            + self.total_efectivo()
            + self.total_ingresos()
            - self.total_retiros()
        )


class MovimientoCaja(models.Model):
    TIPOS = [
        ("ingreso", "Ingreso"),
        ("retiro", "Retiro"),
    ]

    caja = models.ForeignKey(
        Caja,
        on_delete=models.CASCADE,
        related_name="movimientos",
    )
    tipo = models.CharField(max_length=20, choices=TIPOS)
    monto = models.PositiveIntegerField()
    motivo = models.CharField(max_length=255)
    fecha = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "movimiento de caja"
        verbose_name_plural = "movimientos de caja"
        ordering = ["-fecha"]

    def __str__(self):
        return f"{self.get_tipo_display()} - ${self.monto}"


class CierreCaja(models.Model):
    """Cuadratura de caja con conteo de billetes y monedas (REQ-4)."""

    caja = models.OneToOneField(
        Caja,
        on_delete=models.CASCADE,
        related_name="cierre",
    )
    billetes_20000 = models.PositiveIntegerField(default=0)
    billetes_10000 = models.PositiveIntegerField(default=0)
    billetes_5000 = models.PositiveIntegerField(default=0)
    billetes_1000 = models.PositiveIntegerField(default=0)
    monedas_500 = models.PositiveIntegerField(default=0)
    monedas_100 = models.PositiveIntegerField(default=0)
    monedas_50 = models.PositiveIntegerField(default=0)
    monedas_5 = models.PositiveIntegerField(default=0)
    monedas_1 = models.PositiveIntegerField(default=0)
    monto_contado = models.PositiveIntegerField(default=0)
    monto_esperado = models.PositiveIntegerField(default=0)
    diferencia = models.IntegerField(default=0)
    observacion = models.TextField(blank=True)
    fecha = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "cierre de caja"
        verbose_name_plural = "cierres de caja"
        ordering = ["-fecha"]

    def calcular_monto_contado(self):
        return (
            self.billetes_20000 * 20000
            + self.billetes_10000 * 10000
            + self.billetes_5000 * 5000
            + self.billetes_1000 * 1000
            + self.monedas_500 * 500
            + self.monedas_100 * 100
            + self.monedas_50 * 50
            + self.monedas_5 * 5
            + self.monedas_1
        )

    def __str__(self):
        return f"Cierre de caja #{self.caja_id}"


# ===================================================================
# CLIENTES INTERNOS
# ===================================================================


class ClienteInterno(models.Model):
    """Trabajador que consume a crédito (consumo interno / fiado, REQ-12)."""

    rut = models.CharField(max_length=12, unique=True)
    nombre = models.CharField(max_length=150)
    area = models.CharField(max_length=100)
    activo = models.BooleanField(default=True)

    class Meta:
        verbose_name = "cliente interno"
        verbose_name_plural = "clientes internos"
        ordering = ["nombre"]

    def __str__(self):
        return f"{self.nombre} - {self.rut}"

    def saldo(self):
        return (
            self.consumos.filter(estado="pagada").aggregate(
                total=Sum("total")
            )["total"]
            or 0
        )


# ===================================================================
# VENTAS
# ===================================================================


class Venta(models.Model):
    TIPOS_VENTA = [
        ("rapida", "Venta rápida"),
        ("mesa", "Venta en mesa"),
    ]

    MEDIOS_PAGO = [
        ("pendiente", "Pendiente de pago"),
        ("efectivo", "Efectivo"),
        ("tarjeta", "Tarjeta"),
        ("interno", "Consumo interno"),
    ]

    ESTADOS = [
        ("abierta", "Abierta (por cobrar)"),
        ("pagada", "Pagada"),
        ("anulada", "Anulada"),
    ]

    codigo = models.CharField(
        max_length=20,
        unique=True,
        null=True,
        blank=True,
    )
    usuario = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="ventas",
    )
    jornada = models.ForeignKey(
        Jornada,
        on_delete=models.PROTECT,
        related_name="ventas",
    )
    caja = models.ForeignKey(
        Caja,
        on_delete=models.PROTECT,
        related_name="ventas",
        null=True,
        blank=True,
    )
    punto_venta = models.ForeignKey(
        PuntoVenta,
        on_delete=models.PROTECT,
        related_name="ventas",
        null=True,
        blank=True,
    )
    mesa = models.ForeignKey(
        Mesa,
        on_delete=models.PROTECT,
        related_name="ventas",
        null=True,
        blank=True,
    )
    cliente_interno = models.ForeignKey(
        ClienteInterno,
        on_delete=models.PROTECT,
        related_name="consumos",
        null=True,
        blank=True,
    )
    convenio = models.ForeignKey(
        Convenio,
        on_delete=models.PROTECT,
        related_name="ventas",
        null=True,
        blank=True,
    )
    tipo = models.CharField(max_length=10, choices=TIPOS_VENTA)
    medio_pago = models.CharField(max_length=20, choices=MEDIOS_PAGO)
    subtotal = models.PositiveIntegerField(default=0)
    descuento = models.PositiveIntegerField(default=0)
    total = models.PositiveIntegerField(default=0)
    observacion = models.CharField(max_length=255, blank=True)
    estado = models.CharField(
        max_length=20,
        choices=ESTADOS,
        default="pagada",
    )
<<<<<<< HEAD
    fecha = models.DateTimeField(auto_now_add=True)
=======
    fecha = models.DateTimeField(auto_now_add=True, db_index=True)
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
    anulada = models.BooleanField(default=False)
    motivo_anulacion = models.TextField(blank=True)

    class Meta:
        verbose_name = "venta"
        verbose_name_plural = "ventas"
        ordering = ["-fecha"]

    def __str__(self):
        return f"Venta {self.codigo or self.pk}"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if not self.codigo:
            self.codigo = f"V-{self.pk:06d}"
            super().save(update_fields=["codigo"])

    @property
    def requiere_cocina(self):
        return any(d.producto.va_a_cocina for d in self.detalles.all())

    @property
    def requiere_barra(self):
        # Solo los productos terminados (bebidas, snacks, helados) van a
        # la barra. Las entradas a juegos no se preparan: el comprobante
        # del cliente sirve como entrada.
        return any(
            d.producto.tipo == "terminado" for d in self.detalles.all()
        )

    def minutos_hasta_entrega(self):
        """Tiempo entre la venta y la entrega del último producto."""
        entregas = [
            d.fecha_entrega
            for d in self.detalles.all()
            if d.fecha_entrega
        ]
        if not entregas:
            return None
        ultima = max(entregas)
        return int((ultima - self.fecha).total_seconds() // 60)


class DetalleVenta(models.Model):
    venta = models.ForeignKey(
        Venta,
        on_delete=models.CASCADE,
        related_name="detalles",
    )
    producto = models.ForeignKey(
        Producto,
        on_delete=models.PROTECT,
        related_name="detalles_venta",
    )
    cantidad = models.PositiveIntegerField()
    precio = models.PositiveIntegerField()
    precio_original = models.PositiveIntegerField(default=0)
    comentario = models.CharField(max_length=255, blank=True)
    entregado = models.BooleanField(default=False)
    fecha_entrega = models.DateTimeField(null=True, blank=True)
<<<<<<< HEAD
=======
    # Ticket de cocina o barra en que salió esta línea. Permite agregar
    # productos a un pedido abierto con un ticket nuevo solo para lo agregado.
    ticket = models.ForeignKey(
        "Ticket",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="lineas",
    )
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a

    class Meta:
        verbose_name = "detalle de venta"
        verbose_name_plural = "detalles de venta"

    def subtotal(self):
        return self.cantidad * self.precio

    @property
    def precio_modificado(self):
        return (
            self.precio_original
            and self.precio != self.precio_original
        )

    def __str__(self):
        return f"{self.producto.nombre} x {self.cantidad}"


class Pago(models.Model):
    venta = models.OneToOneField(
        Venta,
        on_delete=models.CASCADE,
        related_name="pago",
    )
    medio = models.CharField(max_length=20)
    monto_recibido = models.PositiveIntegerField(default=0)
    vuelto = models.PositiveIntegerField(default=0)
    fecha = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "pago"
        verbose_name_plural = "pagos"

    def __str__(self):
        return f"Pago venta {self.venta_id}"


class Ticket(models.Model):
    TIPOS = [
        ("cocina", "Cocina"),
        ("barra", "Barra"),
        ("cliente", "Cliente"),
    ]

    venta = models.ForeignKey(
        Venta,
        on_delete=models.CASCADE,
        related_name="tickets",
    )
    tipo = models.CharField(max_length=20, choices=TIPOS)
    punto_impresion = models.ForeignKey(
        PuntoImpresion,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="tickets",
    )
<<<<<<< HEAD
    generado_en = models.DateTimeField(auto_now_add=True)
=======
    generado_en = models.DateTimeField(auto_now_add=True, db_index=True)
    # Paso 1: cocina o barra termina de preparar el pedido.
    listo = models.BooleanField(default=False)
    fecha_listo = models.DateTimeField(null=True, blank=True)
    # Paso 2: el mesero o el cajero lo entrega al cliente.
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
    atendido = models.BooleanField(default=False)
    fecha_atencion = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "ticket"
        verbose_name_plural = "tickets"
        ordering = ["-generado_en"]

<<<<<<< HEAD
    def __str__(self):
        return f"Ticket {self.get_tipo_display()} - Venta {self.venta_id}"

    def minutos_espera(self):
        if not self.fecha_atencion:
            delta = timezone.now() - self.generado_en
        else:
            delta = self.fecha_atencion - self.generado_en
        return int(delta.total_seconds() // 60)
=======
    def productos(self):
        """Líneas que debe preparar este ticket (cocina o barra)."""
        if self.tipo not in ("cocina", "barra"):
            return self.venta.detalles.all()
        lineas = [d for d in self.venta.detalles.all() if d.ticket_id == self.id]
        if lineas:
            return lineas
        # Tickets anteriores a este cambio: todas las líneas de su tipo.
        tipo = "elaboracion" if self.tipo == "cocina" else "terminado"
        return [
            d for d in self.venta.detalles.all()
            if d.ticket_id is None and d.producto.tipo == tipo
        ]

    def __str__(self):
        return f"Ticket {self.get_tipo_display()} - Venta {self.venta_id}"

    @property
    def estado(self):
        if self.atendido:
            return "entregado"
        if self.listo:
            return "listo"
        return "preparacion"

    def minutos_espera(self):
        """Minutos desde que se generó hasta la entrega (o hasta ahora)."""
        fin = self.fecha_atencion or timezone.now()
        return int((fin - self.generado_en).total_seconds() // 60)

    def minutos_preparacion(self):
        """Minutos que tardó cocina o barra en dejar el pedido listo."""
        if not self.fecha_listo:
            return None
        return int((self.fecha_listo - self.generado_en).total_seconds() // 60)

    def minutos_hasta_entrega(self):
        """Minutos entre que el pedido estuvo listo y llegó al cliente."""
        if not (self.fecha_listo and self.fecha_atencion):
            return None
        return int((self.fecha_atencion - self.fecha_listo).total_seconds() // 60)

    def puede_marcar_listo(self, usuario):
        """Cocina (cocina y barra) o el administrador."""
        if self.listo or self.atendido or self.tipo == "cliente":
            return False
        return _tiene_rol(usuario, "Administrador", "Cocina")

    def puede_entregar(self, usuario):
        """Mesero si es pedido en mesa; cajero si es venta rápida."""
        if not self.listo or self.atendido:
            return False
        if self.venta.mesa_id:
            return _tiene_rol(usuario, "Administrador", "Mesero")
        return _tiene_rol(usuario, "Administrador", "Cajero")


def _tiene_rol(usuario, *roles):
    if usuario.is_superuser:
        return True
    nombres = getattr(usuario, "_roles_cache", None)
    if nombres is None:
        nombres = set(usuario.groups.values_list("name", flat=True))
        usuario._roles_cache = nombres
    return bool(nombres & set(roles))
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a


class PerfilUsuario(models.Model):
    """Datos adicionales del usuario: RUT y control de intentos de acceso."""

    usuario = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="perfil",
    )
    rut = models.CharField(
        max_length=12,
        unique=True,
        null=True,
        blank=True,
    )
    intentos_fallidos = models.PositiveSmallIntegerField(default=0)
    bloqueado_hasta = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "perfil de usuario"
        verbose_name_plural = "perfiles de usuario"

    def __str__(self):
        return f"{self.usuario.username} ({self.rut or 'sin RUT'})"

    @property
    def esta_bloqueado(self):
        return bool(
            self.bloqueado_hasta and self.bloqueado_hasta > timezone.now()
        )


class HistorialAccion(models.Model):
    usuario = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="historial_acciones",
    )
    accion = models.CharField(max_length=100)
    detalle = models.TextField(blank=True)
    fecha = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "acción del historial"
        verbose_name_plural = "historial de acciones"
        ordering = ["-fecha"]

    def __str__(self):
        return f"{self.usuario.username} - {self.accion}"

    @classmethod
    def registrar(cls, usuario, accion, detalle=""):
        return cls.objects.create(
            usuario=usuario,
            accion=accion,
            detalle=detalle,
        )