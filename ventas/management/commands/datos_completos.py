"""Carga un parque completo para la demostración en video.

Primero ejecuta «datos_demo» y luego agrega más categorías, productos y
menús para los 5 puntos de venta del parque (sin crear puntos nuevos), usuarios, clientes internos, convenios y 30 días de ventas cerradas
(más el mismo período del año anterior, para la comparación de reportes).

Uso:
    python manage.py datos_completos

Se puede ejecutar más de una vez: no duplica datos ni toca la jornada de
hoy ni los días que ya tienen jornada.
"""

import random
from datetime import datetime
from datetime import time
from datetime import timedelta

from django.contrib.auth.models import Group
from django.contrib.auth.models import User
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from ventas.models import Caja
from ventas.models import Categoria
from ventas.models import CierreCaja
from ventas.models import ClienteInterno
from ventas.models import Convenio
from ventas.models import DetalleVenta
from ventas.models import HistorialAccion
from ventas.models import Jornada
from ventas.models import MenuProducto
from ventas.models import Mesa
from ventas.models import ObservacionProducto
from ventas.models import OcupacionMesa
from ventas.models import Pago
from ventas.models import PerfilUsuario
from ventas.models import Producto
from ventas.models import PuntoImpresion
from ventas.models import PuntoVenta
from ventas.models import Ticket
from ventas.models import Venta

CLAVE = "Parque2026."
DIAS_HISTORIA = 30

# (código, nombre, categoría, precio, tipo)
PRODUCTOS = [
    ("P-014", "Completo as", "Completos y sándwiches", 4200, "elaboracion"),
    ("P-015", "Barros luco", "Completos y sándwiches", 5900, "elaboracion"),
    ("P-016", "Chacarero", "Completos y sándwiches", 6200, "elaboracion"),
    ("P-017", "Lomito italiano", "Completos y sándwiches", 6500, "elaboracion"),
    ("P-018", "Sándwich ave palta", "Completos y sándwiches", 4800, "elaboracion"),
    ("P-019", "Hamburguesa clásica", "Hamburguesas", 5500, "elaboracion"),
    ("P-020", "Hamburguesa doble queso", "Hamburguesas", 7200, "elaboracion"),
    ("P-021", "Hamburguesa león", "Hamburguesas", 7900, "elaboracion"),
    ("P-022", "Hamburguesa vegetariana", "Hamburguesas", 6300, "elaboracion"),
    ("P-023", "Pollo asado con papas", "Platos principales", 7900, "elaboracion"),
    ("P-024", "Lasaña de carne", "Platos principales", 8200, "elaboracion"),
    ("P-025", "Pastel de choclo", "Platos principales", 7800, "elaboracion"),
    ("P-026", "Cazuela de vacuno", "Platos principales", 7500, "elaboracion"),
    ("P-027", "Fajitas de pollo", "Platos principales", 8500, "elaboracion"),
    ("P-028", "Pizza margarita", "Pizzas", 8900, "elaboracion"),
    ("P-029", "Pizza pepperoni", "Pizzas", 9900, "elaboracion"),
    ("P-030", "Pizza safari (carnes)", "Pizzas", 11900, "elaboracion"),
    ("P-031", "Pizza vegetariana", "Pizzas", 9500, "elaboracion"),
    ("P-032", "Ensalada césar", "Ensaladas", 6200, "elaboracion"),
    ("P-033", "Ensalada chilena", "Ensaladas", 3500, "elaboracion"),
    ("P-034", "Ensalada mixta", "Ensaladas", 4200, "elaboracion"),
    ("P-035", "Nuggets con papas", "Menú infantil", 4500, "elaboracion"),
    ("P-036", "Mini hamburguesa con jugo", "Menú infantil", 5200, "elaboracion"),
    ("P-037", "Vienesa con papas", "Menú infantil", 3900, "elaboracion"),
    ("P-038", "Salchipapas", "Completos y sándwiches", 4500, "elaboracion"),
    ("P-039", "Empanada de pino", "Snacks", 2800, "elaboracion"),
    ("P-040", "Empanada de queso", "Snacks", 2500, "elaboracion"),
    ("P-041", "Kuchen de frambuesa", "Postres", 2900, "terminado"),
    ("P-042", "Brownie con helado", "Postres", 3900, "elaboracion"),
    ("P-043", "Torta tres leches", "Postres", 3500, "terminado"),
    ("P-044", "Mote con huesillo", "Postres", 2500, "terminado"),
    ("P-045", "Café americano", "Bebidas", 1900, "terminado"),
    ("P-046", "Café cortado", "Bebidas", 2200, "terminado"),
    ("P-047", "Capuchino", "Bebidas", 2800, "terminado"),
    ("P-048", "Té o infusión", "Bebidas", 1500, "terminado"),
    ("P-049", "Chocolate caliente", "Bebidas", 2600, "terminado"),
    ("P-050", "Bebida 1,5 litros", "Bebidas", 3200, "terminado"),
    ("P-051", "Bebida en lata", "Bebidas", 1500, "terminado"),
    ("P-052", "Agua con gas", "Bebidas", 1300, "terminado"),
    ("P-053", "Limonada menta jengibre", "Jugos y batidos", 2900, "terminado"),
    ("P-054", "Jugo de frutilla", "Jugos y batidos", 2700, "terminado"),
    ("P-055", "Batido de plátano", "Jugos y batidos", 3200, "terminado"),
    ("P-056", "Papas fritas en bolsa", "Snacks", 1000, "terminado"),
    ("P-057", "Maní salado", "Snacks", 900, "terminado"),
    ("P-058", "Cabritas dulces", "Snacks", 1800, "terminado"),
    ("P-059", "Algodón de azúcar", "Snacks", 1500, "terminado"),
    ("P-060", "Helado de vainilla (cono)", "Helados", 1800, "terminado"),
    ("P-061", "Helado de chocolate (cono)", "Helados", 1800, "terminado"),
    ("P-062", "Sundae de manjar", "Helados", 3200, "terminado"),
    ("P-063", "Paleta de agua", "Helados", 900, "terminado"),
    ("P-064", "Helado doble sabor", "Helados", 2800, "terminado"),
    ("P-065", "Peluche león", "Recuerdos", 12000, "terminado"),
    ("P-066", "Peluche elefante", "Recuerdos", 13500, "terminado"),
    ("P-067", "Peluche cebra", "Recuerdos", 11000, "terminado"),
    ("P-068", "Llavero safari", "Recuerdos", 2500, "terminado"),
    ("P-069", "Gorro explorador", "Recuerdos", 6900, "terminado"),
    ("P-070", "Polera Parque Safari", "Recuerdos", 9900, "terminado"),
    ("P-071", "Taza Parque Safari", "Recuerdos", 5900, "terminado"),
    ("P-078", "Helado de frutilla", "Helados", 1800, "terminado"),
    ("P-079", "Helado de menta chip", "Helados", 1900, "terminado"),
    ("P-080", "Helado de lúcuma", "Helados", 1900, "terminado"),
    ("P-081", "Helado de manjar", "Helados", 1900, "terminado"),
    ("P-082", "Helado de chocolate amargo", "Helados", 2000, "terminado"),
    ("P-083", "Helado de piña", "Helados", 1800, "terminado"),
    ("P-084", "Helado de frambuesa a la crema", "Helados", 2000, "terminado"),
    ("P-085", "Copa safari (3 sabores)", "Helados", 4500, "terminado"),
    ("P-086", "Banana split", "Helados", 4900, "terminado"),
    ("P-087", "Milkshake de vainilla", "Helados", 3500, "terminado"),
    ("P-088", "Milkshake de chocolate", "Helados", 3500, "terminado"),
    ("P-089", "Waffle con helado", "Helados", 4200, "terminado"),
    ("P-090", "Granizado de frutilla", "Helados", 2200, "terminado"),
    ("P-091", "Chocobanana", "Helados", 1500, "terminado"),
    ("P-092", "Peluche mono", "Recuerdos", 9900, "terminado"),
    ("P-093", "Peluche tigre", "Recuerdos", 12500, "terminado"),
    ("P-094", "Peluche hipopótamo", "Recuerdos", 11500, "terminado"),
    ("P-095", "Peluche rinoceronte", "Recuerdos", 11500, "terminado"),
    ("P-096", "Imán Parque Safari", "Recuerdos", 2000, "terminado"),
    ("P-097", "Lápiz con animal", "Recuerdos", 1500, "terminado"),
    ("P-098", "Botella reutilizable", "Recuerdos", 7500, "terminado"),
    ("P-099", "Mochila infantil jirafa", "Recuerdos", 14900, "terminado"),
    ("P-100", "Binoculares de juguete", "Recuerdos", 5900, "terminado"),
    ("P-101", "Libro para colorear safari", "Recuerdos", 3900, "terminado"),
    ("P-102", "Postal del parque", "Recuerdos", 1000, "terminado"),
    ("P-103", "Gorra safari", "Recuerdos", 7900, "terminado"),
    ("P-104", "Set de animales de juguete", "Recuerdos", 8900, "terminado"),
    ("P-105", "Pulsera de animales", "Recuerdos", 2500, "terminado"),
    ("P-106", "Lomo a lo pobre", "Platos principales", 10900, "elaboracion"),
    ("P-107", "Pollo apanado con arroz", "Platos principales", 7500, "elaboracion"),
    ("P-108", "Costillar BBQ con papas", "Platos principales", 11900, "elaboracion"),
    ("P-109", "Pescado frito con papas", "Platos principales", 8900, "elaboracion"),
    ("P-110", "Spaghetti boloñesa", "Platos principales", 7200, "elaboracion"),
    ("P-111", "Pizza hawaiana", "Pizzas", 9500, "elaboracion"),
    ("P-112", "Pizza cuatro quesos", "Pizzas", 10500, "elaboracion"),
    ("P-113", "Hamburguesa BBQ", "Hamburguesas", 7900, "elaboracion"),
    ("P-114", "Hamburguesa pollo crispy", "Hamburguesas", 6900, "elaboracion"),
    ("P-115", "Wrap de pollo", "Completos y sándwiches", 5500, "elaboracion"),
    ("P-116", "Quesadilla de queso", "Snacks", 4500, "elaboracion"),
    ("P-117", "Tabla para compartir", "Platos principales", 15900, "elaboracion"),
    ("P-118", "Té helado de durazno", "Bebidas", 2200, "terminado"),
    ("P-119", "Smoothie de mango", "Jugos y batidos", 3400, "terminado"),
    ("P-120", "Medialuna", "Postres", 1200, "terminado"),
    ("P-121", "Croissant jamón queso", "Snacks", 3200, "terminado"),
]

CATEGORIAS_NUEVAS = [
    "Hamburguesas", "Platos principales", "Pizzas", "Ensaladas",
    "Menú infantil", "Postres", "Jugos y batidos",
]


MENUS = {
    "Restaurante": [
        "Completo italiano", "Completo dinámico", "Completo as", "Churrasco",
        "Barros luco", "Chacarero", "Lomito italiano", "Sándwich ave palta",
        "Hamburguesa clásica", "Hamburguesa doble queso", "Hamburguesa león",
        "Hamburguesa vegetariana", "Pollo asado con papas", "Lasaña de carne",
        "Pastel de choclo", "Cazuela de vacuno", "Fajitas de pollo",
        "Pizza margarita", "Pizza pepperoni", "Pizza safari (carnes)",
        "Pizza vegetariana", "Ensalada césar", "Ensalada chilena",
        "Ensalada mixta", "Nuggets con papas", "Mini hamburguesa con jugo",
        "Vienesa con papas", "Salchipapas", "Papas fritas", "Brownie con helado",
        "Torta tres leches", "Kuchen de frambuesa", "Bebida 500 ml",
        "Bebida 1,5 litros", "Agua mineral", "Agua con gas", "Jugo natural",
        "Limonada menta jengibre", "Jugo de frutilla", "Batido de plátano",
        "Café americano", "Capuchino",
        "Lomo a lo pobre", "Pollo apanado con arroz", "Costillar BBQ con papas", "Pescado frito con papas", "Spaghetti boloñesa", "Pizza hawaiana", "Pizza cuatro quesos", "Hamburguesa BBQ", "Hamburguesa pollo crispy", "Wrap de pollo", "Quesadilla de queso", "Tabla para compartir", "Té helado de durazno", "Smoothie de mango", "Banana split", "Copa safari (3 sabores)",
    ],
    "Barra": [
        "Bebida 500 ml", "Bebida en lata", "Bebida 1,5 litros", "Agua mineral",
        "Agua con gas", "Jugo natural", "Limonada menta jengibre",
        "Jugo de frutilla", "Batido de plátano", "Galletón",
        "Papas fritas en bolsa", "Maní salado", "Empanada de pino",
        "Empanada de queso", "Mote con huesillo",
        "Café americano", "Café cortado", "Capuchino", "Té o infusión",
        "Chocolate caliente", "Medialuna", "Croissant jamón queso",
        "Kuchen de frambuesa", "Cabritas dulces", "Algodón de azúcar",
        "Té helado de durazno", "Smoothie de mango", "Quesadilla de queso",
    ],
    "Heladería": [
        "Helado artesanal", "Helado de vainilla (cono)",
        "Helado de chocolate (cono)", "Sundae de manjar", "Paleta de agua",
        "Helado doble sabor", "Bebida 500 ml", "Agua mineral",
        "Helado de frutilla", "Helado de menta chip", "Helado de lúcuma", "Helado de manjar", "Helado de chocolate amargo", "Helado de piña", "Helado de frambuesa a la crema", "Copa safari (3 sabores)", "Banana split", "Milkshake de vainilla", "Milkshake de chocolate", "Waffle con helado", "Granizado de frutilla", "Chocobanana",
    ],
    "Punto Peluches": [
        "Peluche jirafa", "Peluche león", "Peluche elefante", "Peluche cebra",
        "Llavero safari", "Gorro explorador", "Polera Parque Safari",
        "Taza Parque Safari",
        "Peluche mono", "Peluche tigre", "Peluche hipopótamo", "Peluche rinoceronte", "Imán Parque Safari", "Lápiz con animal", "Botella reutilizable", "Mochila infantil jirafa", "Binoculares de juguete", "Libro para colorear safari", "Postal del parque", "Gorra safari", "Set de animales de juguete", "Pulsera de animales",
    ],
}

COMENTARIOS = {
    "Hamburguesa clásica": ["Sin cebolla", "Sin pepinillos", "Término medio"],
    "Hamburguesa doble queso": ["Sin cebolla", "Extra queso", "Bien cocida"],
    "Hamburguesa león": ["Sin tocino", "Salsa aparte", "Bien cocida"],
    "Hamburguesa vegetariana": ["Sin mayonesa", "Pan integral"],
    "Barros luco": ["Pan frica", "Sin mantequilla"],
    "Chacarero": ["Sin ají verde", "Sin porotos verdes"],
    "Lomito italiano": ["Sin palta", "Sin mayonesa"],
    "Completo as": ["Sin cebolla", "Sin salsa verde"],
    "Pizza margarita": ["Masa delgada", "Cortar en 8"],
    "Pizza pepperoni": ["Masa delgada", "Extra queso"],
    "Pizza safari (carnes)": ["Sin aceitunas", "Cortar en 8"],
    "Ensalada césar": ["Aderezo aparte", "Sin crutones"],
    "Pollo asado con papas": ["Papas sin sal", "Pechuga"],
    "Lasaña de carne": ["Bien caliente"],
    "Fajitas de pollo": ["Sin picante", "Extra guacamole"],
    "Nuggets con papas": ["Sin sal", "Con kétchup"],
    "Salchipapas": ["Sin mayonesa", "Extra kétchup"],
    "Brownie con helado": ["Helado aparte"],
    "Lomo a lo pobre": ["Huevo bien cocido", "Sin cebolla", "Término medio"],
    "Costillar BBQ con papas": ["Salsa aparte", "Papas sin sal"],
    "Pizza hawaiana": ["Sin piña", "Masa delgada"],
    "Pizza cuatro quesos": ["Masa delgada", "Cortar en 8"],
    "Hamburguesa BBQ": ["Sin cebolla caramelizada", "Bien cocida"],
    "Wrap de pollo": ["Sin salsa", "Cortado en dos"],
}

# (usuario, rol, nombre, apellido, número de RUT sin dígito)
USUARIOS = [
    ("admin2", "Administrador", "Miguel", "Herrera", 13456789),
    ("cajero3", "Cajero", "Valentina", "Reyes", 18234567),
    ("cajero4", "Cajero", "Tomás", "Pizarro", 19345123),
    ("cajero5", "Cajero", "Fernanda", "Lagos", 20123456),
    ("mesero3", "Mesero", "Javiera", "Soto", 19876543),
    ("mesero4", "Mesero", "Matías", "González", 20456789),
    ("mesero5", "Mesero", "Constanza", "Araya", 21034567),
    ("mesero6", "Mesero", "Benjamín", "Torres", 20987654),
    ("cocina2", "Cocina", "Rodrigo", "Castillo", 16789012),
    ("cocina3", "Cocina", "Marcela", "Díaz", 17890123),
    ("barra1", "Cocina", "Sebastián", "Vera", 19012345),
]

CLIENTES = [
    (12345678, "Rosa Gutiérrez", "Administración"),
    (13579246, "Carlos Méndez", "Mantención"),
    (14725836, "Daniela Ortiz", "Boletería"),
    (15975346, "Jorge Salinas", "Seguridad"),
    (16482957, "Patricia Morales", "Cocina"),
    (17351846, "Felipe Riquelme", "Cuidado animal"),
    (18264759, "Camila Bravo", "Guías del safari"),
    (18573924, "Héctor Pino", "Mantención"),
    (19283746, "Antonia Vidal", "Recursos humanos"),
    (19648257, "Nicolás Cárdenas", "Guías del safari"),
    (20384756, "Catalina Fuentes", "Tienda de recuerdos"),
    (20915738, "Ricardo Lillo", "Seguridad"),
]

CONVENIOS = [
    ("Convenio Caja Los Andes", "Caja de Compensación Los Andes", 12),
    ("Convenio Bomberos", "Cuerpo de Bomberos de Rancagua", 15),
    ("Convenio INACAP", "INACAP Rancagua", 10),
    ("Convenio Hospital Regional", "Hospital Regional de Rancagua", 10),
    ("Convenio Codelco", "Codelco División El Teniente", 8),
    ("Convenio Jardín Infantil", "JUNJI O'Higgins", 20),
]

MOTIVOS_ANULACION = [
    "Cliente se arrepintió antes de recibir el pedido",
    "Producto ingresado por error",
    "Se cobró dos veces el mismo pedido",
    "Cliente se retiró sin consumir",
]


def digito_verificador(numero):
    suma, factor = 0, 2
    for d in reversed(str(numero)):
        suma += int(d) * factor
        factor = 2 if factor == 7 else factor + 1
    resto = 11 - suma % 11
    return {11: "0", 10: "K"}.get(resto, str(resto))


def rut(numero):
    return f"{numero}-{digito_verificador(numero)}"


class Command(BaseCommand):
    help = "Carga un parque completo (productos, usuarios y 30 días de ventas)."

    def handle(self, *args, **options):
        call_command("datos_demo", stdout=self.stdout)
        self.azar = random.Random(2026)

        with transaction.atomic():
            categorias = self.crear_categorias()
            puntos = self.crear_puntos()
            productos = self.crear_productos(categorias)
            self.crear_menus(puntos, productos)
            self.crear_comentarios(productos)
            self.crear_impresoras(puntos)
            usuarios = self.crear_usuarios()
            self.crear_clientes()
            self.crear_convenios()
            dias = self.crear_historia(puntos, usuarios)

        self.stdout.write(self.style.SUCCESS(
            f"Parque completo: {Producto.objects.count()} productos, "
            f"{Categoria.objects.count()} categorías, "
            f"{PuntoVenta.objects.count()} puntos de venta, "
            f"{User.objects.count()} usuarios, "
            f"{Venta.objects.count()} ventas ({dias} días nuevos)."
        ))
        self.stdout.write(f"Clave de todas las cuentas: {CLAVE}")

    # ------------------------------------------------------------------

    def crear_categorias(self):
        for nombre in CATEGORIAS_NUEVAS:
            Categoria.objects.get_or_create(nombre=nombre)
        return {c.nombre: c for c in Categoria.objects.all()}

    def crear_puntos(self):
        # Solo los 5 puntos de venta del parque (los crea «datos_demo»).
        return {p.nombre: p for p in PuntoVenta.objects.all()}

    def crear_productos(self, categorias):
        for codigo, nombre, categoria, precio, tipo in PRODUCTOS:
            Producto.objects.get_or_create(
                codigo=codigo,
                defaults={"nombre": nombre, "categoria": categorias[categoria],
                          "precio": precio, "tipo": tipo},
            )
        return {p.nombre: p for p in Producto.objects.all()}

    def crear_menus(self, puntos, productos):
        for nombre_punto, nombres in MENUS.items():
            punto = puntos.get(nombre_punto)
            if punto is None:
                continue
            for posicion, nombre in enumerate(nombres, start=1):
                if nombre in productos:
                    MenuProducto.objects.get_or_create(
                        punto_venta=punto, producto=productos[nombre],
                        defaults={"posicion": posicion},
                    )

    def crear_comentarios(self, productos):
        for nombre, textos in COMENTARIOS.items():
            for texto in textos:
                ObservacionProducto.objects.get_or_create(
                    producto=productos[nombre], texto=texto
                )

    def crear_impresoras(self, puntos):
        # Se mantienen los 3 puntos de impresión del parque («datos_demo»).
        return None

    def crear_usuarios(self):
        for username, rol, nombre, apellido, numero in USUARIOS:
            usuario, creado = User.objects.get_or_create(
                username=username,
                defaults={"first_name": nombre, "last_name": apellido,
                          "email": f"{username}@parquesafari.cl"},
            )
            if creado:
                usuario.set_password(CLAVE)
                usuario.save()
            usuario.groups.add(Group.objects.get(name=rol))
            PerfilUsuario.objects.get_or_create(
                usuario=usuario, defaults={"rut": rut(numero)}
            )
        return {
            rol: list(User.objects.filter(groups__name=rol, is_active=True)
                      .order_by("username"))
            for rol in ("Administrador", "Cajero", "Mesero", "Cocina")
        }

    def crear_clientes(self):
        for numero, nombre, area in CLIENTES:
            ClienteInterno.objects.get_or_create(
                rut=rut(numero), defaults={"nombre": nombre, "area": area}
            )

    def crear_convenios(self):
        for nombre, empresa, descuento in CONVENIOS:
            Convenio.objects.get_or_create(
                nombre=nombre,
                defaults={"empresa": empresa, "descuento": descuento},
            )

    # ------------------------------------------------------------------
    # Historia de ventas: días cerrados con sus cajas, mesas y tickets.
    # ------------------------------------------------------------------

    def crear_historia(self, puntos, usuarios):
        hoy = timezone.localdate()
        fechas = [hoy - timedelta(days=d) for d in range(1, DIAS_HISTORIA + 1)]
        # Mismo período del año anterior (más una semana de margen) para
        # la comparación «mismo día» y «misma semana» de los reportes.
        hace_un_anio = hoy - timedelta(days=364)
        fechas += [
            hace_un_anio - timedelta(days=d)
            for d in range(-7, DIAS_HISTORIA + 2)
        ]
        existentes = set(Jornada.objects.values_list("fecha", flat=True))
        fechas = sorted(f for f in set(fechas) if f not in existentes and f < hoy)

        self.menus = {
            p: [m.producto for m in MenuProducto.objects.filter(
                punto_venta=p, producto__activo=True).select_related("producto")]
            for p in puntos.values()
        }
        self.mesas = list(Mesa.objects.filter(habilitada=True))
        self.clientes = list(ClienteInterno.objects.filter(activo=True))
        self.convenios = list(Convenio.objects.filter(activo=True))
        self.impresoras = {
            (i.tipo, i.punto_venta_id): i
            for i in PuntoImpresion.objects.filter(activo=True)
        }
        self.restaurante = puntos["Restaurante"]
        self.puntos_rapidos = [
            (puntos["Barra"], 6), (puntos["Heladería"], 5),
            (puntos["Punto Peluches"], 2), (puntos["Boletería de juegos"], 5),
            (puntos["Restaurante"], 3),
        ]

        for fecha in fechas:
            self.crear_dia(fecha, usuarios)
        return len(fechas)

    def momento(self, fecha, hora, minuto=0):
        return timezone.make_aware(
            datetime.combine(fecha, time(hora, minuto))
        )

    def crear_dia(self, fecha, usuarios):
        azar = self.azar
        admin = usuarios["Administrador"][0]
        cajeros = azar.sample(usuarios["Cajero"], k=min(2, len(usuarios["Cajero"])))
        meseros = usuarios["Mesero"]
        apertura = self.momento(fecha, 10, azar.randint(0, 20))
        cierre = self.momento(fecha, 20, azar.randint(10, 50))

        jornada = Jornada.objects.create(
            fecha=fecha, abierta=False, usuario_apertura=cajeros[0],
            usuario_cierre=admin,
        )
        Jornada.objects.filter(id=jornada.id).update(
            fecha_apertura=apertura, fecha_cierre=cierre
        )
        cajas = []
        for cajero in cajeros:
            caja = Caja.objects.create(
                usuario=cajero, jornada=jornada, monto_inicial=50000,
                abierta=False,
            )
            Caja.objects.filter(id=caja.id).update(
                fecha_apertura=apertura, fecha_cierre=cierre
            )
            cajas.append(caja)
        self.historial(cajeros[0], "Apertura de jornada", f"Jornada {fecha}", apertura)

        fin_de_semana = fecha.weekday() >= 5
        cantidad = azar.randint(45, 70) if fin_de_semana else azar.randint(22, 38)
        for _ in range(cantidad):
            minuto = azar.randint(0, 9 * 60 + 20)
            hora = apertura + timedelta(minutes=50 + minuto)
            if hora >= cierre - timedelta(minutes=40):
                hora = cierre - timedelta(minutes=azar.randint(45, 90))
            caja = azar.choice(cajas)
            if azar.random() < 0.38:
                self.venta_en_mesa(jornada, caja, azar.choice(meseros), hora)
            else:
                self.venta_rapida(jornada, caja, hora)

        for caja in cajas:
            esperado = caja.efectivo_esperado()
            diferencia = azar.choice([0] * 8 + [-500, 1000, -1000, 200])
            contado = max(0, esperado + diferencia)
            billetes_20 = contado // 20000
            resto = contado % 20000
            cierre_caja = CierreCaja.objects.create(
                caja=caja,
                billetes_20000=billetes_20,
                billetes_10000=resto // 10000,
                billetes_5000=resto % 10000 // 5000,
                billetes_1000=resto % 5000 // 1000,
                monedas_500=resto % 1000 // 500,
                monedas_100=resto % 500 // 100,
                monto_contado=contado,
                monto_esperado=esperado,
                diferencia=contado - esperado,
                observacion="" if contado == esperado else "Diferencia revisada al cierre",
            )
            CierreCaja.objects.filter(id=cierre_caja.id).update(fecha=cierre)
            self.historial(caja.usuario, "Cierre de caja",
                           f"Contado ${contado} · diferencia ${contado - esperado}",
                           cierre - timedelta(minutes=10))
        self.historial(admin, "Cierre de jornada", f"Jornada {fecha}", cierre)

    def lineas(self, punto, maximo):
        productos = self.menus.get(punto) or []
        if not productos:
            return []
        elegidos = self.azar.sample(productos, k=min(len(productos),
                                                       self.azar.randint(1, maximo)))
        return [(p, self.azar.choice([1, 1, 1, 2, 2, 3])) for p in elegidos]

    def crear_venta(self, jornada, caja, usuario, punto, tipo, hora, mesa=None):
        azar = self.azar
        lineas = self.lineas(punto, 4 if tipo == "mesa" else 3)
        if not lineas:
            return None
        subtotal = sum(p.precio * c for p, c in lineas)
        convenio = azar.choice(self.convenios) if self.convenios and azar.random() < 0.08 else None
        descuento = subtotal * convenio.descuento // 100 if convenio else 0
        total = subtotal - descuento

        sorteo = azar.random()
        medio = "interno" if sorteo < 0.05 else ("efectivo" if sorteo < 0.5 else "tarjeta")
        cliente = azar.choice(self.clientes) if medio == "interno" and self.clientes else None
        if medio == "interno" and cliente is None:
            medio = "tarjeta"
        anulada = azar.random() < 0.025

        venta = Venta.objects.create(
            usuario=usuario, jornada=jornada, caja=caja, punto_venta=punto,
            mesa=mesa, cliente_interno=cliente, convenio=convenio, tipo=tipo,
            medio_pago=medio, subtotal=subtotal, descuento=descuento,
            total=total, estado="anulada" if anulada else "pagada",
            anulada=anulada,
            motivo_anulacion=azar.choice(MOTIVOS_ANULACION) if anulada else "",
        )
        Venta.objects.filter(id=venta.id).update(fecha=hora)

        detalles = []
        for producto, cantidad in lineas:
            detalles.append(DetalleVenta.objects.create(
                venta=venta, producto=producto, cantidad=cantidad,
                precio=producto.precio, precio_original=producto.precio,
                comentario="",
                entregado=not anulada,
            ))

        # Tickets de cocina y barra, preparados y entregados.
        ultimo = hora
        for tipo_ticket, tipo_producto in (("cocina", "elaboracion"), ("barra", "terminado")):
            propias = [d for d in detalles if d.producto.tipo == tipo_producto]
            if not propias:
                continue
            prepara = azar.randint(8, 22) if tipo_ticket == "cocina" else azar.randint(2, 7)
            listo = hora + timedelta(minutes=prepara)
            entrega = listo + timedelta(minutes=azar.randint(1, 6))
            ultimo = max(ultimo, entrega)
            impresora = (self.impresoras.get((tipo_ticket, punto.id))
                         or next((i for (t, _), i in self.impresoras.items() if t == tipo_ticket), None))
            ticket = Ticket.objects.create(
                venta=venta, tipo=tipo_ticket, punto_impresion=impresora,
                listo=True, atendido=True,
            )
            Ticket.objects.filter(id=ticket.id).update(
                generado_en=hora, fecha_listo=listo, fecha_atencion=entrega
            )
            DetalleVenta.objects.filter(id__in=[d.id for d in propias]).update(
                ticket=ticket, fecha_entrega=None if anulada else entrega
            )
        juegos = [d.id for d in detalles if d.producto.tipo == "juego"]
        if juegos:
            DetalleVenta.objects.filter(id__in=juegos).update(fecha_entrega=hora)
        ticket_cliente = Ticket.objects.create(
            venta=venta, tipo="cliente", listo=True, atendido=True,
            punto_impresion=self.impresoras.get(("cliente", None)),
        )
        Ticket.objects.filter(id=ticket_cliente.id).update(
            generado_en=hora, fecha_listo=hora, fecha_atencion=hora
        )

        if anulada:
            self.historial(caja.usuario, "Anulación de venta",
                           f"{venta.codigo} - {venta.motivo_anulacion}",
                           hora + timedelta(minutes=5))
        else:
            recibido = total
            if medio == "efectivo":
                recibido = -(-total // 5000) * 5000 if azar.random() < 0.6 else total
            pago = Pago.objects.create(
                venta=venta, medio=medio, monto_recibido=recibido,
                vuelto=recibido - total,
            )
            Pago.objects.filter(id=pago.id).update(
                fecha=ultimo if tipo == "mesa" else hora
            )
        return venta, ultimo

    def venta_rapida(self, jornada, caja, hora):
        puntos, pesos = zip(*self.puntos_rapidos)
        punto = self.azar.choices(puntos, weights=pesos)[0]
        self.crear_venta(jornada, caja, caja.usuario, punto, "rapida", hora)

    def venta_en_mesa(self, jornada, caja, mesero, hora):
        if not self.mesas:
            return self.venta_rapida(jornada, caja, hora)
        mesa = self.azar.choice(self.mesas)
        resultado = self.crear_venta(
            jornada, caja, mesero, self.restaurante, "mesa", hora, mesa
        )
        if resultado is None:
            return
        venta, ultimo = resultado
        fin = ultimo + timedelta(minutes=self.azar.randint(15, 45))
        OcupacionMesa.objects.create(mesa=mesa, inicio=hora, fin=fin)
        if venta.estado == "pagada":
            self.historial(caja.usuario, "Liberación de mesa",
                           f"Mesa {mesa.codigo} ocupada "
                           f"{int((fin - hora).total_seconds() // 60)} minutos", fin)

    def historial(self, usuario, accion, detalle, fecha):
        registro = HistorialAccion.objects.create(
            usuario=usuario, accion=accion, detalle=detalle
        )
        HistorialAccion.objects.filter(id=registro.id).update(fecha=fecha)
