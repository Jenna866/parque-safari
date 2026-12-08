"""Carga datos de demostración para la presentación del prototipo.

Uso:
    python manage.py datos_demo
    python manage.py datos_demo --limpiar
"""

from datetime import timedelta

from django.contrib.auth.models import Group
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.utils import timezone

from ventas.models import Caja
from ventas.models import Categoria
from ventas.models import CierreCaja
from ventas.models import ClienteInterno
from ventas.models import ObservacionProducto
from ventas.models import Convenio
from ventas.models import DetalleVenta
from ventas.models import HistorialAccion
from ventas.models import Jornada
from ventas.models import MenuProducto
from ventas.models import Mesa
from ventas.models import MovimientoCaja
from ventas.models import Pago
from ventas.models import PerfilUsuario
from ventas.models import Producto
from ventas.models import PuntoImpresion
from ventas.models import PuntoVenta
from ventas.models import Ticket
from ventas.models import Venta

CLAVE = "Parque2026."


class Command(BaseCommand):
    help = "Crea usuarios, productos, mesas y ventas de ejemplo."

    def add_arguments(self, parser):
        parser.add_argument(
            "--limpiar",
            action="store_true",
            help="Elimina los datos operativos antes de cargar.",
        )

    def handle(self, *args, **options):
        if options["limpiar"]:
            self.stdout.write("Eliminando datos operativos...")
            CierreCaja.objects.all().delete()
            MovimientoCaja.objects.all().delete()
            Ticket.objects.all().delete()
            Pago.objects.all().delete()
            DetalleVenta.objects.all().delete()
            Venta.objects.all().delete()
            Caja.objects.all().delete()
            Jornada.objects.all().delete()
            HistorialAccion.objects.all().delete()

        grupos = self.crear_grupos()
        usuarios = self.crear_usuarios(grupos)
        puntos = self.crear_puntos_venta()
        categorias = self.crear_categorias()
        productos = self.crear_productos(categorias)
        self.crear_menus(puntos, productos)
        self.crear_mesas()
        self.crear_impresoras(puntos)
        self.crear_comentarios(productos)
        self.crear_convenios()
        self.crear_clientes_internos()
        self.crear_ventas_historicas(
            usuarios["cajero1"],
            puntos,
            productos,
        )

        self.stdout.write(
            self.style.SUCCESS("Datos de demostración cargados.")
        )
        self.stdout.write("Usuarios y claves:")
        for rol, usuario in usuarios.items():
            self.stdout.write(f"  {rol}: {usuario.username} / {CLAVE}")

    # -----------------------------------------------------------------

    def crear_grupos(self):
        nombres = [
            "Administrador",
            "Cajero",
            "Mesero",
            "Cocina",
        ]
        grupos = {}
        for nombre in nombres:
            grupo, _ = Group.objects.get_or_create(name=nombre)
            grupos[nombre] = grupo
        return grupos

    def crear_usuarios(self, grupos):
        definicion = [
            ("admin", "Administrador", "Administrador", "Sistema", "15234567-4"),
            ("cajero1", "Cajero", "Camila", "Rojas", "16345678-8"),
            ("cajero2", "Cajero", "Diego", "Muñoz", "17456789-1"),
            ("mesero1", "Mesero", "Ignacio", "Fuentes", "18567890-3"),
            ("mesero2", "Mesero", "Wayans", "Crespo", "19678901-4"),
            ("cocina1", "Cocina", "Paula", "Vergara", "20789012-K"),
        ]


        usuarios = {}
        for username, rol, nombre, apellido, rut in definicion:
            usuario, creado = User.objects.get_or_create(
                username=username,
                defaults={
                    "first_name": nombre,
                    "last_name": apellido,
                    "email": f"{username}@parquesafari.cl",
                    "is_staff": rol == "Administrador",
                    "is_superuser": rol == "Administrador",
                },
            )
            # La clave demo se reasigna siempre para que el ingreso funcione
            # aunque la base ya tuviera estos usuarios.
            usuario.set_password(CLAVE)
            usuario.is_active = True
            usuario.save()
            usuario.groups.add(grupos[rol])
            PerfilUsuario.objects.update_or_create(
                usuario=usuario,
                defaults={
                    "rut": rut,
                    "intentos_fallidos": 0,
                    "bloqueado_hasta": None,
                },
            )
            usuarios[username] = usuario
        return usuarios

    def crear_puntos_venta(self):
        datos = [
            ("PV-REST", "Restaurante", "Sector comida", True),
            ("PV-BAR", "Barra", "Sector comida", False),
            ("PV-PEL", "Punto Peluches", "Sector recuerdos", False),
            ("PV-HEL", "Heladería", "Sector juegos", False),
            ("PV-JUE", "Boletería de juegos", "Sector juegos", False),
        ]
        puntos = {}
        for codigo, nombre, ubicacion, usa_mesas in datos:
            punto, _ = PuntoVenta.objects.get_or_create(
                codigo=codigo,
                defaults={
                    "nombre": nombre,
                    "ubicacion": ubicacion,
                    "usa_mesas": usa_mesas,
                },
            )
            puntos[nombre] = punto
        return puntos

    def crear_categorias(self):
        nombres = [
            "Completos y sándwiches",
            "Bebidas",
            "Snacks",
            "Helados",
            "Juegos",
            "Recuerdos",
        ]
        categorias = {}
        for nombre in nombres:
            categoria, _ = Categoria.objects.get_or_create(nombre=nombre)
            categorias[nombre] = categoria
        return categorias

    def crear_productos(self, categorias):
        datos = [
            (
                "P-001",
                "Completo italiano",
                "Completos y sándwiches",
                3500,
                "elaboracion",
            ),
            (
                "P-002",
                "Completo dinámico",
                "Completos y sándwiches",
                3500,
                "elaboracion",
            ),
            (
                "P-003",
                "Churrasco",
                "Completos y sándwiches",
                5500,
                "elaboracion",
            ),
            (
                "P-004",
                "Papas fritas",
                "Completos y sándwiches",
                3000,
                "elaboracion",
            ),
            (
                "P-005",
                "Bebida 500 ml",
                "Bebidas",
                1800,
                "terminado",
            ),
            (
                "P-006",
                "Agua mineral",
                "Bebidas",
                1200,
                "terminado",
            ),
            (
                "P-007",
                "Jugo natural",
                "Bebidas",
                2500,
                "terminado",
            ),
            (
                "P-008",
                "Galletón",
                "Snacks",
                1200,
                "terminado",
            ),
            (
                "P-009",
                "Helado artesanal",
                "Helados",
                2200,
                "terminado",
            ),
            (
                "P-010",
                "Safari en camión",
                "Juegos",
                5000,
                "juego",
            ),
            (
                "P-011",
                "Pista de karts",
                "Juegos",
                4000,
                "juego",
            ),
            (
                "P-012",
                "Peluche jirafa",
                "Recuerdos",
                12000,
                "terminado",
            ),
            (
                "P-013",
                "Tirolesa",
                "Juegos",
                5000,
                "juego",
            ),
        ]

        productos = {}
        for codigo, nombre, categoria, precio, tipo in datos:
            # update_or_create: si el producto ya existe, se actualizan
            # su nombre, categoría, precio y tipo de demostración.
            producto, _ = Producto.objects.update_or_create(
                codigo=codigo,
                defaults={
                    "nombre": nombre,
                    "categoria": categorias[categoria],
                    "precio": precio,
                    "tipo": tipo,
                },
            )
            productos[nombre] = producto
        return productos

    def crear_menus(self, puntos, productos):
        # Cada punto de venta vende solo lo suyo: la comida y las bebidas
        # no se mezclan con los recuerdos ni con las entradas a juegos.
        menus = {
            "Restaurante": [
                "Completo italiano",
                "Churrasco",
                "Papas fritas",
                "Bebida 500 ml",
                "Agua mineral",
                "Jugo natural",
            ],
            "Barra": [
                "Bebida 500 ml",
                "Agua mineral",
                "Jugo natural",
                "Galletón",
            ],
            "Punto Peluches": [
                "Peluche jirafa",
            ],
            "Heladería": [
                "Helado artesanal",
                "Bebida 500 ml",
                "Agua mineral",
            ],
            "Boletería de juegos": [
                "Safari en camión",
                "Tirolesa",
                "Pista de karts",
            ],
        }

        # Quita del menú los productos que ya no corresponden al punto.
        for nombre_punto, nombres_productos in menus.items():
            MenuProducto.objects.filter(
                punto_venta=puntos[nombre_punto]
            ).exclude(
                producto__nombre__in=nombres_productos
            ).delete()

        for nombre_punto, nombres_productos in menus.items():
            punto = puntos[nombre_punto]
            for posicion, nombre_producto in enumerate(
                nombres_productos,
                start=1,
            ):
                MenuProducto.objects.get_or_create(
                    punto_venta=punto,
                    producto=productos[nombre_producto],
                    defaults={"posicion": posicion},
                )

    def crear_mesas(self):
        for letra in "ABCDEFGH":
            for numero in range(1, 8):
                codigo = f"{letra}{numero}"
                habilitada = letra in "ABCDE"
                Mesa.objects.get_or_create(
                    codigo=codigo,
                    defaults={
                        "habilitada": habilitada,
                        "estado": (
                            "disponible"
                            if habilitada
                            else "deshabilitada"
                        ),
                    },
                )

    def crear_impresoras(self, puntos):
        datos = [
            ("Impresora cocina", "cocina", puntos["Restaurante"]),
            ("Impresora barra", "barra", puntos["Barra"]),
            ("Impresora caja", "cliente", None),
        ]
        for nombre, tipo, punto in datos:
            PuntoImpresion.objects.get_or_create(
                nombre=nombre,
                defaults={"tipo": tipo, "punto_venta": punto},
            )

    def crear_comentarios(self, productos):
        # Cada producto de elaboración propia tiene sus propios comentarios.
        por_producto = {
            "Completo italiano": ["Sin palta", "Sin tomate", "Sin mayonesa"],
            "Completo dinámico": ["Sin chucrut", "Sin americana", "Sin mayonesa"],
            "Churrasco": ["Bien cocido", "Sin palta", "Sin tomate", "Sin mayonesa"],
            "Papas fritas": ["Sin sal", "Extra crujientes"],
        }
        ObservacionProducto.objects.filter(producto__isnull=True).delete()
        for nombre, textos in por_producto.items():
            producto = productos.get(nombre)
            if producto is None:
                continue
            for texto in textos:
                ObservacionProducto.objects.get_or_create(
                    producto=producto,
                    texto=texto,
                )

    def crear_convenios(self):
        datos = [
            ("Convenio Municipalidad", "Municipalidad de Rancagua", 10),
            ("Convenio Colegio", "Colegio San Andrés", 15),
        ]
        for nombre, empresa, descuento in datos:
            Convenio.objects.get_or_create(
                nombre=nombre,
                defaults={
                    "empresa": empresa,
                    "descuento": descuento,
                },
            )

    def crear_clientes_internos(self):
        datos = [
            ("15432123-4", "Andrea Soto", "Administración"),
            ("17888999-1", "Luis Paredes", "Mantención"),
            ("20111222-3", "Francisca Núñez", "Cocina"),
        ]
        for rut, nombre, area in datos:
            ClienteInterno.objects.get_or_create(
                rut=rut,
                defaults={"nombre": nombre, "area": area},
            )

    def crear_ventas_historicas(self, cajero, puntos, productos):
        """Ventas de ejemplo del año anterior para la comparación."""
        if Venta.objects.exists():
            return

        hoy = timezone.localdate()
<<<<<<< HEAD
        try:
            anio_anterior = hoy.replace(year=hoy.year - 1)
        except ValueError:
            anio_anterior = hoy.replace(year=hoy.year - 1, day=28)
=======
        anio_anterior = hoy.replace(year=hoy.year - 1)
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a

        jornada, _ = Jornada.objects.get_or_create(
            fecha=anio_anterior,
            defaults={
                "abierta": False,
                "usuario_apertura": cajero,
            },
        )

        caja, _ = Caja.objects.get_or_create(
            usuario=cajero,
            jornada=jornada,
            defaults={"monto_inicial": 50000, "abierta": False},
        )

        ejemplos = [
            ("Completo italiano", 4, "efectivo"),
            ("Bebida 500 ml", 6, "tarjeta"),
            ("Peluche jirafa", 1, "tarjeta"),
        ]

        for indice, (nombre, cantidad, medio) in enumerate(ejemplos):
            producto = productos[nombre]
            total = producto.precio * cantidad

            venta = Venta.objects.create(
                usuario=cajero,
                jornada=jornada,
                caja=caja,
                punto_venta=puntos["Barra"],
                tipo="rapida",
                medio_pago=medio,
                subtotal=total,
                total=total,
                estado="pagada",
            )
            venta.fecha = timezone.now() - timedelta(
                days=365,
                minutes=indice * 7,
            )
            venta.save(update_fields=["fecha"])

            DetalleVenta.objects.create(
                venta=venta,
                producto=producto,
                cantidad=cantidad,
                precio=producto.precio,
                precio_original=producto.precio,
            )
            Pago.objects.create(
                venta=venta,
                medio=medio,
                monto_recibido=total,
                vuelto=0,
<<<<<<< HEAD
            )
=======
            )
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
