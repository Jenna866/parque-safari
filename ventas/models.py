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
    fecha = models.DateTimeField(auto_now_add=True)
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
    generado_en = models.DateTimeField(auto_now_add=True)
    atendido = models.BooleanField(default=False)
    fecha_atencion = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "ticket"
        verbose_name_plural = "tickets"
        ordering = ["-generado_en"]

    def __str__(self):
        return f"Ticket {self.get_tipo_display()} - Venta {self.venta_id}"

    def minutos_espera(self):
        if not self.fecha_atencion:
            delta = timezone.now() - self.generado_en
        else:
            delta = self.fecha_atencion - self.generado_en
        return int(delta.total_seconds() // 60)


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