import json
from io import StringIO
import time

from django.contrib.auth.models import Group
from django.contrib.auth.models import User
from django.test import Client
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .forms import UsuarioForm
from .models import Caja
from .models import Categoria
from .models import DetalleVenta
from .models import Jornada
from .models import MenuProducto
from .models import Mesa
from .models import Pago
from .models import Producto
from .models import PuntoVenta
from .models import Ticket
from .models import Venta


class BaseDePruebas(TestCase):
    """Datos mínimos compartidos por las pruebas."""

    def setUp(self):
        self.grupo_admin = Group.objects.create(name="Administrador")
        self.grupo_cajero = Group.objects.create(name="Cajero")

        self.admin = User.objects.create_user(
            username="admin",
            password="ClaveSegura123",
        )
        self.admin.groups.add(self.grupo_admin)

        self.cajero = User.objects.create_user(
            username="cajero",
            password="ClaveSegura123",
        )
        self.cajero.groups.add(self.grupo_cajero)

        self.punto = PuntoVenta.objects.create(
            codigo="PV-01",
            nombre="Restaurante",
            ubicacion="Sector comida",
            usa_mesas=True,
        )
        self.categoria = Categoria.objects.create(nombre="Comidas")

        self.producto = Producto.objects.create(
            codigo="P-01",
            nombre="Completo",
            categoria=self.categoria,
            precio=3000,
            tipo="elaboracion",
        )
        self.bebida = Producto.objects.create(
            codigo="P-02",
            nombre="Bebida",
            categoria=self.categoria,
            precio=1500,
            tipo="terminado",
        )

        MenuProducto.objects.create(
            punto_venta=self.punto,
            producto=self.producto,
            posicion=1,
        )
        MenuProducto.objects.create(
            punto_venta=self.punto,
            producto=self.bebida,
            posicion=2,
        )

        self.mesa = Mesa.objects.create(codigo="A1")

        self.jornada = Jornada.objects.create(
            fecha=timezone.localdate(),
            usuario_apertura=self.cajero,
        )
        self.caja = Caja.objects.create(
            usuario=self.cajero,
            jornada=self.jornada,
            monto_inicial=20000,
        )

        self.cliente = Client()

    def iniciar_sesion(self, usuario):
        self.cliente.force_login(usuario)

    def carrito(self, lineas):
        return json.dumps(lineas)


class PruebasDeAcceso(BaseDePruebas):
    """Pruebas de seguridad de acceso y permisos."""

    def test_pagina_privada_redirige_al_login(self):
        respuesta = self.cliente.get(reverse("inicio"))
        self.assertEqual(respuesta.status_code, 302)
        self.assertIn("/login/", respuesta.url)

    def test_cajero_no_puede_entrar_a_reportes(self):
        self.iniciar_sesion(self.cajero)
        respuesta = self.cliente.get(reverse("reportes"))
        self.assertEqual(respuesta.status_code, 302)

    def test_post_sin_token_csrf_es_rechazado(self):
        cliente = Client(enforce_csrf_checks=True)
        cliente.force_login(self.cajero)
        respuesta = cliente.post(
            reverse("abrir_caja"),
            {"monto_inicial": "10000"},
        )
        self.assertEqual(respuesta.status_code, 403)

    def test_contrasena_se_guarda_cifrada(self):
        self.assertNotEqual(self.cajero.password, "ClaveSegura123")
        self.assertTrue(self.cajero.password.startswith("pbkdf2_"))

    def test_usuario_rechaza_nombre_con_numeros(self):
        formulario = UsuarioForm(
            data={
                "username": "usuario_test",
                "first_name": "Ana123",
                "last_name": "Pérez",
                "email": "ana@example.com",
                "grupo": self.grupo_cajero.id,
                "password1": "ClaveSegura123",
                "password2": "ClaveSegura123",
            }
        )
        self.assertFalse(formulario.is_valid())
        self.assertIn("first_name", formulario.errors)


class PruebasDeTickets(BaseDePruebas):
    def test_mesero_puede_ver_tickets(self):
        grupo_mesero = Group.objects.create(name="Mesero")
        mesero = User.objects.create_user(
            username="mesero_prueba",
            password="ClaveSegura123",
        )
        mesero.groups.add(grupo_mesero)
        self.iniciar_sesion(mesero)
        respuesta = self.cliente.get(reverse("tickets"))
        self.assertEqual(respuesta.status_code, 200)


class PruebasDeJornadaYCaja(BaseDePruebas):
    def test_apertura_de_caja_sin_jornada_crea_la_jornada(self):
        Caja.objects.all().delete()
        Jornada.objects.all().delete()

        self.iniciar_sesion(self.cajero)
        respuesta = self.cliente.post(
            reverse("abrir_caja"),
            {"monto_inicial": "30000"},
        )

        self.assertEqual(respuesta.status_code, 302)
        self.assertTrue(Jornada.objects.filter(abierta=True).exists())
        caja = Caja.objects.get(usuario=self.cajero)
        self.assertEqual(caja.monto_inicial, 30000)

    def test_monto_inicial_negativo_es_rechazado(self):
        Caja.objects.all().delete()
        self.iniciar_sesion(self.cajero)

        respuesta = self.cliente.post(
            reverse("abrir_caja"),
            {"monto_inicial": "-5000"},
        )

        self.assertEqual(respuesta.status_code, 200)
        self.assertFalse(Caja.objects.filter(usuario=self.cajero).exists())

    def test_cuadratura_calcula_diferencia(self):
        self.iniciar_sesion(self.cajero)

        # Efectivo esperado: 20.000 inicial + 0 ventas = 20.000
        respuesta = self.cliente.post(
            reverse("cerrar_caja"),
            {
                "billetes_20000": 1,
                "billetes_10000": 0,
                "billetes_5000": 0,
                "billetes_1000": 0,
                "monedas_500": 0,
                "monedas_100": 0,
                "monedas_50": 0,
                "monedas_5": 0,
                "monedas_1": 0,
                "observacion": "",
            },
        )

        self.assertEqual(respuesta.status_code, 302)
        self.caja.refresh_from_db()
        cierre = self.caja.cierre
        self.assertEqual(cierre.monto_contado, 20000)
        self.assertEqual(cierre.diferencia, 0)
        self.assertFalse(self.caja.abierta)


class PruebasDeVenta(BaseDePruebas):
    def test_venta_rapida_crea_pago_y_tickets(self):
        self.iniciar_sesion(self.cajero)

        respuesta = self.cliente.post(
            reverse("nueva_venta"),
            {
                "punto_venta": self.punto.id,
                "tipo": "rapida",
                "medio_pago": "efectivo",
                "monto_recibido": "5000",
                "carrito": self.carrito(
                    [
                        {"id": self.producto.id, "cantidad": 1,
                         "precio": 3000, "comentario": "sin mayonesa"},
                        {"id": self.bebida.id, "cantidad": 1,
                         "precio": 1500, "comentario": ""},
                    ]
                ),
            },
        )

        self.assertEqual(respuesta.status_code, 302)
        venta = Venta.objects.get()
        self.assertEqual(venta.total, 4500)
        self.assertEqual(venta.estado, "pagada")
        self.assertEqual(venta.caja, self.caja)
        self.assertEqual(venta.detalles.count(), 2)

        pago = Pago.objects.get(venta=venta)
        self.assertEqual(pago.vuelto, 500)

        tipos = set(venta.tickets.values_list("tipo", flat=True))
        self.assertEqual(tipos, {"cocina", "barra", "cliente"})

    def test_venta_en_mesa_queda_por_cobrar(self):
        self.iniciar_sesion(self.cajero)

        self.cliente.post(
            reverse("nueva_venta"),
            {
                "punto_venta": self.punto.id,
                "tipo": "mesa",
                "mesa": self.mesa.id,
                "medio_pago": "efectivo",
                "monto_recibido": "0",
                "carrito": self.carrito(
                    [
                        {"id": self.producto.id, "cantidad": 2,
                         "precio": 3000, "comentario": ""},
                    ]
                ),
            },
        )

        venta = Venta.objects.get()
        self.assertEqual(venta.estado, "abierta")
        self.assertEqual(venta.medio_pago, "pendiente")

        self.mesa.refresh_from_db()
        self.assertEqual(self.mesa.estado, "ocupada")

    def test_cantidad_extrema_no_rompe_la_vista(self):
        self.iniciar_sesion(self.cajero)
        respuesta = self.cliente.post(
            reverse("nueva_venta"),
            {
                "punto_venta": self.punto.id,
                "tipo": "rapida",
                "medio_pago": "efectivo",
                "monto_recibido": "0",
                "carrito": self.carrito(
                    [
                        {
                            "id": self.producto.id,
                            "cantidad": "999999999999999999999999",
                            "precio": "3000",
                            "comentario": "",
                        }
                    ]
                ),
            },
        )
        self.assertIn(respuesta.status_code, [200, 302])
        self.assertFalse(Venta.objects.exists())

    def test_venta_sin_caja_redirige_a_apertura(self):
        Caja.objects.all().delete()
        self.iniciar_sesion(self.cajero)

        respuesta = self.cliente.get(reverse("nueva_venta"))
        self.assertEqual(respuesta.status_code, 302)
        self.assertIn("abrir-caja", respuesta.url)

    def test_cajero_no_puede_cambiar_precio(self):
        self.iniciar_sesion(self.cajero)

        self.cliente.post(
            reverse("nueva_venta"),
            {
                "punto_venta": self.punto.id,
                "tipo": "rapida",
                "medio_pago": "efectivo",
                "monto_recibido": "1000",
                "carrito": self.carrito(
                    [
                        {"id": self.producto.id, "cantidad": 1,
                         "precio": 100, "comentario": ""},
                    ]
                ),
            },
        )

        self.assertFalse(Venta.objects.exists())

    def test_administrador_puede_cambiar_precio(self):
        Caja.objects.create(
            usuario=self.admin,
            jornada=self.jornada,
            monto_inicial=10000,
        )
        self.iniciar_sesion(self.admin)

        self.cliente.post(
            reverse("nueva_venta"),
            {
                "punto_venta": self.punto.id,
                "tipo": "rapida",
                "medio_pago": "tarjeta",
                "monto_recibido": "0",
                "carrito": self.carrito(
                    [
                        {"id": self.producto.id, "cantidad": 1,
                         "precio": 2500, "comentario": ""},
                    ]
                ),
            },
        )

        detalle = DetalleVenta.objects.get()
        self.assertEqual(detalle.precio, 2500)
        self.assertEqual(detalle.precio_original, 3000)

    def test_comentario_con_html_se_escapa_en_el_comprobante(self):
        self.iniciar_sesion(self.cajero)

        self.cliente.post(
            reverse("nueva_venta"),
            {
                "punto_venta": self.punto.id,
                "tipo": "rapida",
                "medio_pago": "tarjeta",
                "monto_recibido": "0",
                "carrito": self.carrito(
                    [
                        {"id": self.producto.id, "cantidad": 1,
                         "precio": 3000,
                         "comentario": "<script>alert(1)</script>"},
                    ]
                ),
            },
        )

        venta = Venta.objects.get()
        respuesta = self.cliente.get(
            reverse("comprobante", args=[venta.id])
        )

        self.assertNotIn(
            b"<script>alert(1)</script>",
            respuesta.content,
        )

    def test_traslado_de_mesa(self):
        mesa_destino = Mesa.objects.create(codigo="A2")
        self.iniciar_sesion(self.cajero)

        self.cliente.post(
            reverse("nueva_venta"),
            {
                "punto_venta": self.punto.id,
                "tipo": "mesa",
                "mesa": self.mesa.id,
                "medio_pago": "efectivo",
                "monto_recibido": "0",
                "carrito": self.carrito(
                    [
                        {"id": self.producto.id, "cantidad": 1,
                         "precio": 3000, "comentario": ""},
                    ]
                ),
            },
        )

        venta = Venta.objects.get()
        self.cliente.post(
            reverse("trasladar_venta", args=[venta.id]),
            {"mesa_destino": mesa_destino.id},
        )

        venta.refresh_from_db()
        self.mesa.refresh_from_db()
        mesa_destino.refresh_from_db()

        self.assertEqual(venta.mesa, mesa_destino)
        self.assertEqual(self.mesa.estado, "disponible")
        self.assertEqual(mesa_destino.estado, "ocupada")

    def test_anulacion_requiere_motivo(self):
        Caja.objects.create(
            usuario=self.admin,
            jornada=self.jornada,
            monto_inicial=10000,
        )
        self.iniciar_sesion(self.admin)

        self.cliente.post(
            reverse("nueva_venta"),
            {
                "punto_venta": self.punto.id,
                "tipo": "rapida",
                "medio_pago": "tarjeta",
                "monto_recibido": "0",
                "carrito": self.carrito(
                    [
                        {"id": self.producto.id, "cantidad": 1,
                         "precio": 3000, "comentario": ""},
                    ]
                ),
            },
        )

        venta = Venta.objects.get()

        self.cliente.post(
            reverse("anular_venta", args=[venta.id]),
            {"motivo": ""},
        )
        venta.refresh_from_db()
        self.assertEqual(venta.estado, "pagada")

        self.cliente.post(
            reverse("anular_venta", args=[venta.id]),
            {"motivo": "Cliente se retiró sin pagar"},
        )
        venta.refresh_from_db()
        self.assertEqual(venta.estado, "anulada")


class PruebasDeIntegracion(BaseDePruebas):
    def test_flujo_completo_de_venta_y_cobro(self):
        self.iniciar_sesion(self.cajero)

        self.cliente.post(
            reverse("nueva_venta"),
            {
                "punto_venta": self.punto.id,
                "tipo": "mesa",
                "mesa": self.mesa.id,
                "medio_pago": "efectivo",
                "monto_recibido": "0",
                "carrito": self.carrito(
                    [
                        {"id": self.producto.id, "cantidad": 1,
                         "precio": 3000, "comentario": ""},
                        {"id": self.bebida.id, "cantidad": 2,
                         "precio": 1500, "comentario": ""},
                    ]
                ),
            },
        )

        venta = Venta.objects.get()
        self.assertEqual(venta.total, 6000)

        # Entregar el ticket de cocina
        ticket_cocina = Ticket.objects.get(tipo="cocina")
        self.cliente.post(
            reverse("entregar_ticket", args=[ticket_cocina.id])
        )
        ticket_cocina.refresh_from_db()
        self.assertTrue(ticket_cocina.atendido)

        # Cobrar el pedido
        self.cliente.post(
            reverse("cobrar_venta", args=[venta.id]),
            {"medio_pago": "efectivo", "monto_recibido": "10000"},
        )

        venta.refresh_from_db()
        self.assertEqual(venta.estado, "pagada")
        self.assertEqual(venta.pago.vuelto, 4000)

        # Liberar la mesa
        self.cliente.post(reverse("liberar_mesa", args=[self.mesa.id]))
        self.mesa.refresh_from_db()
        self.assertEqual(self.mesa.estado, "disponible")


class PruebasDeRendimiento(BaseDePruebas):
    def test_registro_de_100_ventas_en_menos_de_5_segundos(self):
        self.iniciar_sesion(self.cajero)
        inicio = time.time()

        for _ in range(100):
            self.cliente.post(
                reverse("nueva_venta"),
                {
                    "punto_venta": self.punto.id,
                    "tipo": "rapida",
                    "medio_pago": "tarjeta",
                    "monto_recibido": "0",
                    "carrito": self.carrito(
                        [
                            {"id": self.bebida.id, "cantidad": 1,
                             "precio": 1500, "comentario": ""},
                        ]
                    ),
                },
            )

        duracion = time.time() - inicio
        self.assertEqual(Venta.objects.count(), 100)
        self.assertLess(duracion, 5)

    def test_listado_de_ventas_no_genera_consultas_excesivas(self):
        self.iniciar_sesion(self.cajero)

        for _ in range(10):
            Venta.objects.create(
                usuario=self.cajero,
                jornada=self.jornada,
                caja=self.caja,
                punto_venta=self.punto,
                tipo="rapida",
                medio_pago="tarjeta",
                subtotal=1500,
                total=1500,
                estado="pagada",
            )

        # 13 consultas: incluye la verificación del rol del usuario.
        with self.assertNumQueries(13):
            self.cliente.get(reverse("ventas_jornada"))


# ===================================================================
# PRUEBAS AGREGADAS: SEGURIDAD DE ACCESO Y USUARIOS
# ===================================================================


class PruebasSeguridadAcceso(TestCase):
    CLAVE = "ClaveSegura2026."

    def setUp(self):
        from django.contrib.auth.models import Group

        self.grupos = {
            nombre: Group.objects.get_or_create(name=nombre)[0]
            for nombre in ["Administrador", "Cajero", "Mesero", "Cocina"]
        }
        self.admin = User.objects.create_user("admin", password=self.CLAVE)
        self.admin.groups.add(self.grupos["Administrador"])
        self.mesero = User.objects.create_user("mesero", password=self.CLAVE)
        self.mesero.groups.add(self.grupos["Mesero"])
        self.cocina = User.objects.create_user("cocina", password=self.CLAVE)
        self.cocina.groups.add(self.grupos["Cocina"])

    def _login(self, cliente, usuario, clave):
        return cliente.post(
            reverse("login"),
            {"username": usuario, "password": clave},
        )

    def test_cuenta_se_bloquea_tras_cinco_intentos_fallidos(self):
        cliente = Client()
        for _ in range(5):
            self._login(cliente, "mesero", "incorrecta")
        respuesta = self._login(cliente, "mesero", self.CLAVE)
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "bloqueada")
        self.assertNotIn("_auth_user_id", cliente.session)

    def test_cuenta_se_desbloquea_despues_de_quince_minutos(self):
        from datetime import timedelta

        from django.utils import timezone

        from .models import PerfilUsuario

        cliente = Client()
        for _ in range(5):
            self._login(cliente, "mesero", "incorrecta")
        perfil = PerfilUsuario.objects.get(usuario=self.mesero)
        perfil.bloqueado_hasta = timezone.now() - timedelta(minutes=1)
        perfil.save()
        respuesta = self._login(cliente, "mesero", self.CLAVE)
        self.assertEqual(respuesta.status_code, 302)

    def test_inicio_de_sesion_queda_en_historial(self):
        from .models import HistorialAccion

        self._login(Client(), "mesero", self.CLAVE)
        self.assertTrue(
            HistorialAccion.objects.filter(
                usuario=self.mesero,
                accion="Inicio de sesión",
            ).exists()
        )

    def test_mesero_y_cocina_no_pueden_abrir_caja(self):
        for usuario in ["mesero", "cocina"]:
            cliente = Client()
            cliente.login(username=usuario, password=self.CLAVE)
            respuesta = cliente.get(reverse("abrir_caja"))
            self.assertRedirects(respuesta, reverse("inicio"))

    def test_cocina_no_ve_el_mapa_de_mesas(self):
        cliente = Client()
        cliente.login(username="cocina", password=self.CLAVE)
        respuesta = cliente.get(reverse("mesas"))
        self.assertRedirects(respuesta, reverse("inicio"))

    def test_rut_de_usuario_valido_y_no_repetido(self):
        from .forms import UsuarioForm

        datos = {
            "username": "nuevo",
            "first_name": "Ana",
            "last_name": "Pérez",
            "rut": "15.234.567-4",
            "email": "ana@parquesafari.cl",
            "grupo": self.grupos["Cajero"].id,
            "password1": self.CLAVE,
            "password2": self.CLAVE,
        }
        self.assertTrue(UsuarioForm(datos).is_valid())
        self.assertFalse(UsuarioForm({**datos, "rut": "15.234.567-5"}).is_valid())

        cliente = Client()
        cliente.login(username="admin", password=self.CLAVE)
        cliente.post(reverse("crear_usuario"), datos)
        repetido = UsuarioForm({**datos, "username": "otro"})
        self.assertFalse(repetido.is_valid())
        self.assertIn("rut", repetido.errors)

    def test_administrador_puede_editar_usuario(self):
        cliente = Client()
        cliente.login(username="admin", password=self.CLAVE)
        cliente.post(
            reverse("editar_usuario", args=[self.mesero.id]),
            {
                "first_name": "Ignacio",
                "last_name": "Fuentes",
                "rut": "16345678-8",
                "email": "mesero@parquesafari.cl",
            },
        )
        self.mesero.refresh_from_db()
        self.assertEqual(self.mesero.first_name, "Ignacio")
        self.assertEqual(self.mesero.perfil.rut, "16345678-8")

    def test_formato_de_precios_en_pesos(self):
        from .templatetags.formato import pesos

        self.assertEqual(pesos(1200), "$1.200")
        self.assertEqual(pesos(1500000), "$1.500.000")
        self.assertEqual(pesos(-500), "-$500")


class PruebasBoleteriaJuegos(TestCase):
    """Las entradas a juegos no generan tickets de cocina ni de barra."""

    def test_venta_de_juego_solo_genera_comprobante(self):
        from django.core.management import call_command

        from .models import Ticket

        call_command("datos_demo", "--limpiar", stdout=StringIO())
        cliente = Client()
        cliente.login(username="cajero1", password="Parque2026.")
        cliente.post(reverse("abrir_caja"), {"monto_inicial": "20000"})

        punto = PuntoVenta.objects.get(codigo="PV-JUE")
        tirolesa = Producto.objects.get(nombre="Tirolesa")
        carrito = [{"id": tirolesa.id, "cantidad": 2, "precio": tirolesa.precio, "comentario": ""}]
        cliente.post(
            reverse("nueva_venta") + f"?punto={punto.id}",
            {
                "punto_venta": punto.id,
                "carrito": json.dumps(carrito),
                "tipo": "rapida",
                "medio_pago": "tarjeta",
            },
        )
        venta = Venta.objects.filter(punto_venta=punto).latest("id")
        tipos = set(Ticket.objects.filter(venta=venta).values_list("tipo", flat=True))
        self.assertEqual(tipos, {"cliente"})
        self.assertTrue(venta.detalles.get().entregado)

    def test_juegos_solo_en_la_boleteria(self):
        from django.core.management import call_command

        from .models import MenuProducto

        call_command("datos_demo", "--limpiar", stdout=StringIO())
        juegos_fuera = MenuProducto.objects.filter(
            producto__tipo="juego"
        ).exclude(punto_venta__codigo="PV-JUE")
        self.assertFalse(juegos_fuera.exists())


class PruebasVentaEnMesa(TestCase):
    """Una venta rápida no puede quedar asociada a una mesa."""

    def setUp(self):
        from django.core.management import call_command

        call_command("datos_demo", "--limpiar", stdout=StringIO())
        self.cliente = Client()
        self.cliente.login(username="cajero1", password="Parque2026.")
        self.cliente.post(reverse("abrir_caja"), {"monto_inicial": "20000"})
        self.punto = PuntoVenta.objects.get(codigo="PV-REST")
        self.mesa = Mesa.objects.get(codigo="A1")
        producto = Producto.objects.get(nombre="Churrasco")
        self.carrito = json.dumps(
            [{"id": producto.id, "cantidad": 1, "precio": producto.precio, "comentario": ""}]
        )

    def _vender(self, tipo):
        return self.cliente.post(
            reverse("nueva_venta") + f"?punto={self.punto.id}",
            {
                "punto_venta": self.punto.id,
                "carrito": self.carrito,
                "tipo": tipo,
                "mesa": self.mesa.id,
                "medio_pago": "tarjeta",
            },
        )

    def test_venta_rapida_con_mesa_es_rechazada(self):
        self._vender("rapida")
        self.mesa.refresh_from_db()
        self.assertEqual(self.mesa.estado, "disponible")
        self.assertFalse(Venta.objects.filter(mesa=self.mesa).exists())

    def test_mesa_ocupada_no_acepta_otro_pedido(self):
        self._vender("mesa")
        self.mesa.refresh_from_db()
        self.assertEqual(self.mesa.estado, "ocupada")
        self._vender("mesa")
        self.assertEqual(Venta.objects.filter(mesa=self.mesa).count(), 1)


class PruebasCierreCiego(TestCase):
    """El cajero cierra la caja sin ver el efectivo esperado."""

    def setUp(self):
        from django.core.management import call_command

        call_command("datos_demo", "--limpiar", stdout=StringIO())

    def _pantalla_cierre(self, usuario):
        cliente = Client()
        cliente.login(username=usuario, password="Parque2026.")
        cliente.post(reverse("abrir_caja"), {"monto_inicial": "20000"})
        return cliente.get(reverse("cerrar_caja"))

    def test_cajero_no_ve_el_esperado(self):
        respuesta = self._pantalla_cierre("cajero1")
        self.assertContains(respuesta, "Cierre ciego")
        self.assertNotContains(respuesta, "Efectivo esperado")
        self.assertNotContains(respuesta, 'id="diferencia"')

    def test_administrador_ve_el_esperado(self):
        respuesta = self._pantalla_cierre("admin")
        self.assertContains(respuesta, "Efectivo esperado")


class PruebasPedidoMesero(TestCase):
    """El mesero toma pedidos en mesa sin caja y el cajero los cobra."""

    def setUp(self):
        from django.core.management import call_command

        call_command("datos_demo", "--limpiar", stdout=StringIO())
        self.punto = PuntoVenta.objects.get(codigo="PV-REST")
        self.mesa = Mesa.objects.get(codigo="B2")
        producto = Producto.objects.get(nombre="Completo italiano")
        self.carrito = json.dumps(
            [{"id": producto.id, "cantidad": 2, "precio": producto.precio, "comentario": "sin palta"}]
        )

    def _cliente(self, usuario):
        cliente = Client()
        cliente.login(username=usuario, password="Parque2026.")
        return cliente

    def test_mesero_sin_jornada_ve_un_solo_aviso(self):
        respuesta = self._cliente("mesero1").get(reverse("nueva_venta"), follow=True)
        mensajes = [str(m) for m in respuesta.context["messages"]]
        self.assertEqual(
            mensajes,
            ["Un cajero debe abrir la jornada para tomar pedidos."],
        )

    def test_mesero_toma_pedido_y_cajero_cobra_en_su_caja(self):
        cajero = self._cliente("cajero1")
        cajero.post(reverse("abrir_caja"), {"monto_inicial": "20000"})

        mesero = self._cliente("mesero1")
        pantalla = mesero.get(reverse("nueva_venta"))
        self.assertContains(pantalla, "Nuevo pedido en mesa")
        mesero.post(
            reverse("nueva_venta"),
            {
                "punto_venta": self.punto.id,
                "carrito": self.carrito,
                "tipo": "rapida",
                "mesa": self.mesa.id,
            },
        )
        venta = Venta.objects.get(mesa=self.mesa)
        self.assertEqual(venta.estado, "abierta")
        self.assertIsNone(venta.caja)

        cajero.post(
            reverse("cobrar_venta", args=[venta.id]),
            {"medio_pago": "efectivo", "monto_recibido": "10000"},
        )
        venta.refresh_from_db()
        self.assertEqual(venta.estado, "pagada")
        self.assertEqual(venta.caja, Caja.objects.get(usuario__username="cajero1", abierta=True))


class PruebasCierreJornada(TestCase):
    """Al cerrar la jornada se liberan las mesas y el día siguiente parte de cero."""

    def setUp(self):
        from django.core.management import call_command

        call_command("datos_demo", "--limpiar", stdout=StringIO())
        self.admin = Client()
        self.admin.login(username="admin", password="Parque2026.")
        self.cajero = Client()
        self.cajero.login(username="cajero1", password="Parque2026.")
        self.cajero.post(reverse("abrir_caja"), {"monto_inicial": "20000"})
        punto = PuntoVenta.objects.get(codigo="PV-REST")
        producto = Producto.objects.get(nombre="Churrasco")
        self.mesa = Mesa.objects.get(codigo="C3")
        self.cajero.post(
            reverse("nueva_venta") + f"?punto={punto.id}",
            {
                "punto_venta": punto.id,
                "carrito": json.dumps([{"id": producto.id, "cantidad": 1, "precio": producto.precio, "comentario": ""}]),
                "tipo": "mesa",
                "mesa": self.mesa.id,
            },
        )
        venta = Venta.objects.get(mesa=self.mesa)
        self.cajero.post(
            reverse("cobrar_venta", args=[venta.id]),
            {"medio_pago": "tarjeta"},
        )

    def test_pantalla_de_cierre_de_jornada_carga(self):
        respuesta = self.admin.get(reverse("cerrar_jornada"))
        self.assertEqual(respuesta.status_code, 200)

    def test_cierre_de_jornada_libera_mesas_y_tickets(self):
        self.cajero.post(reverse("cerrar_caja"), {
            "billetes_20000": 1, "billetes_10000": 0, "billetes_5000": 0,
            "billetes_1000": 0, "monedas_500": 0, "monedas_100": 0,
            "monedas_50": 0, "monedas_5": 0, "monedas_1": 0, "observacion": "",
        })
        self.admin.post(reverse("cerrar_jornada"))
        self.mesa.refresh_from_db()
        self.assertEqual(self.mesa.estado, "disponible")
        self.assertFalse(Ticket.objects.filter(atendido=False).exists())
        respuesta = self.admin.get(reverse("tickets"))
        self.assertEqual(len(respuesta.context["pendientes"]), 0)

    def test_aviso_al_salir_con_caja_abierta(self):
        respuesta = self.cajero.post(reverse("logout"), follow=True)
        self.assertContains(respuesta, "Tu caja sigue abierta")


class PruebasAvisoPedidosPendientes(TestCase):
    """Cerrar la caja con pedidos de mesa sin cobrar está permitido, con aviso."""

    def test_aviso_de_pedidos_sin_cobrar(self):
        from django.core.management import call_command

        call_command("datos_demo", "--limpiar", stdout=StringIO())
        cajero = Client()
        cajero.login(username="cajero1", password="Parque2026.")
        cajero.post(reverse("abrir_caja"), {"monto_inicial": "20000"})
        punto = PuntoVenta.objects.get(codigo="PV-REST")
        producto = Producto.objects.get(nombre="Papas fritas")
        mesa = Mesa.objects.get(codigo="D4")
        cajero.post(
            reverse("nueva_venta") + f"?punto={punto.id}",
            {
                "punto_venta": punto.id,
                "carrito": json.dumps([{"id": producto.id, "cantidad": 1, "precio": producto.precio, "comentario": ""}]),
                "tipo": "mesa",
                "mesa": mesa.id,
            },
        )
        pantalla = cajero.get(reverse("cerrar_caja"))
        self.assertContains(pantalla, "sin cobrar (D4)")

        respuesta = cajero.post(
            reverse("cerrar_caja"),
            {
                "billetes_20000": 1, "billetes_10000": 0, "billetes_5000": 0,
                "billetes_1000": 0, "monedas_500": 0, "monedas_100": 0,
                "monedas_50": 0, "monedas_5": 0, "monedas_1": 0, "observacion": "",
            },
            follow=True,
        )
        self.assertContains(respuesta, "Quedarán pendientes para el siguiente cajero")
        self.assertFalse(
            Caja.objects.filter(usuario__username="cajero1", abierta=True).exists()
        )


class PruebasComentariosPorProducto(TestCase):
    """Cada producto tiene sus propios comentarios rápidos."""

    def setUp(self):
        from django.core.management import call_command

        call_command("datos_demo", "--limpiar", stdout=StringIO())

    def test_comentarios_ligados_a_su_producto(self):
        from .models import ObservacionProducto

        completo = Producto.objects.get(nombre="Completo italiano")
        churrasco = Producto.objects.get(nombre="Churrasco")
        textos_completo = set(
            ObservacionProducto.objects.filter(producto=completo).values_list("texto", flat=True)
        )
        self.assertIn("Sin palta", textos_completo)
        self.assertNotIn("Bien cocido", textos_completo)
        self.assertTrue(
            ObservacionProducto.objects.filter(producto=churrasco, texto="Bien cocido").exists()
        )
        self.assertFalse(ObservacionProducto.objects.filter(producto__isnull=True).exists())

    def test_formulario_exige_producto_y_evita_repetidos(self):
        from .forms import ObservacionProductoForm

        completo = Producto.objects.get(nombre="Completo italiano")
        papas = Producto.objects.get(nombre="Papas fritas")
        self.assertFalse(ObservacionProductoForm({"texto": "Sin cebolla", "activo": True}).is_valid())
        self.assertFalse(
            ObservacionProductoForm({"producto": completo.id, "texto": "sin palta", "activo": True}).is_valid()
        )
        self.assertTrue(
            ObservacionProductoForm({"producto": papas.id, "texto": "Sin palta", "activo": True}).is_valid()
        )

    def test_pantalla_de_venta_envia_comentarios_por_producto(self):
        cajero = Client()
        cajero.login(username="cajero1", password="Parque2026.")
        cajero.post(reverse("abrir_caja"), {"monto_inicial": "20000"})
        punto = PuntoVenta.objects.get(codigo="PV-REST")
        respuesta = cajero.get(reverse("nueva_venta") + f"?punto={punto.id}")
        completo = Producto.objects.get(nombre="Completo italiano")
        datos = respuesta.context["comentarios_por_producto"]
        self.assertIn("Sin palta", datos[str(completo.id)])
        self.assertContains(respuesta, 'id="comentarios-producto"')


class PruebasLiberarMesaAlCobrar(TestCase):
    """Al cobrar se puede liberar la mesa de inmediato."""

    def setUp(self):
        from django.core.management import call_command

        call_command("datos_demo", "--limpiar", stdout=StringIO())
        self.cajero = Client()
        self.cajero.login(username="cajero1", password="Parque2026.")
        self.cajero.post(reverse("abrir_caja"), {"monto_inicial": "20000"})
        punto = PuntoVenta.objects.get(codigo="PV-REST")
        producto = Producto.objects.get(nombre="Churrasco")
        self.mesa = Mesa.objects.get(codigo="E5")
        self.cajero.post(
            reverse("nueva_venta") + f"?punto={punto.id}",
            {
                "punto_venta": punto.id,
                "carrito": json.dumps([{"id": producto.id, "cantidad": 1, "precio": producto.precio, "comentario": ""}]),
                "tipo": "mesa",
                "mesa": self.mesa.id,
            },
        )
        self.venta = Venta.objects.get(mesa=self.mesa)

    def test_cobrar_y_liberar_mesa(self):
        self.cajero.post(
            reverse("cobrar_venta", args=[self.venta.id]),
            {"medio_pago": "tarjeta", "liberar_mesa": "si"},
        )
        self.mesa.refresh_from_db()
        self.assertEqual(self.mesa.estado, "disponible")

    def test_monto_recibido_enorme_no_rompe_el_cobro(self):
        """Hallazgo de la revisión de pares: números enormes al cobrar."""
        respuesta = self.cajero.post(
            reverse("cobrar_venta", args=[self.venta.id]),
            {"medio_pago": "efectivo", "monto_recibido": "9" * 25},
        )
        self.assertIn(respuesta.status_code, [200, 302])
        self.venta.refresh_from_db()
        self.assertEqual(self.venta.estado, "abierta")

    def test_cobrar_sin_liberar_mesa(self):
        self.cajero.post(
            reverse("cobrar_venta", args=[self.venta.id]),
            {"medio_pago": "tarjeta", "liberar_mesa": "no"},
        )
        self.mesa.refresh_from_db()
        self.assertEqual(self.mesa.estado, "ocupada")


class PruebasPlanDePruebas(TestCase):
    """Pruebas del plan de pruebas del informe (PU-05 a PU-07, PI-02 a PI-04, PS-01)."""

    def setUp(self):
        from django.core.management import call_command

        call_command("datos_demo", "--limpiar", stdout=StringIO())
        self.admin = Client()
        self.admin.login(username="admin", password="Parque2026.")

    def test_pu05_precio_invalido_es_rechazado(self):
        from .forms import ProductoForm

        categoria = Categoria.objects.first()
        for precio in ["0", "-500", "3500.5"]:
            form = ProductoForm(
                {
                    "codigo": "P-900",
                    "nombre": "Prueba",
                    "categoria": categoria.id,
                    "precio": precio,
                    "tipo": "terminado",
                    "activo": True,
                }
            )
            self.assertFalse(form.is_valid(), precio)

    def test_pu06_codigo_de_mesa_fuera_de_rango(self):
        from .forms import MesaForm

        for codigo in ["I1", "A8", "AA"]:
            form = MesaForm(
                {"codigo": codigo, "estado": "disponible", "habilitada": True}
            )
            self.assertFalse(form.is_valid(), codigo)

    def test_pu07_menu_muestra_solo_productos_activos(self):
        punto = PuntoVenta.objects.get(codigo="PV-REST")
        producto = punto.menu_productos.first().producto
        producto.activo = False
        producto.save()

        cajero = Client()
        cajero.login(username="cajero1", password="Parque2026.")
        cajero.post(reverse("abrir_caja"), {"monto_inicial": "20000"})
        respuesta = cajero.get(reverse("nueva_venta") + f"?punto={punto.id}")
        ids = [i.producto_id for i in respuesta.context["items_menu"]]
        self.assertNotIn(producto.id, ids)

    def test_pi02_producto_nuevo_aparece_en_el_menu(self):
        categoria = Categoria.objects.first()
        self.admin.post(
            reverse("crear_producto"),
            {
                "codigo": "P-900",
                "nombre": "Sopaipilla",
                "categoria": categoria.id,
                "precio": "1000",
                "tipo": "terminado",
                "activo": "on",
            },
        )
        producto = Producto.objects.get(codigo="P-900")
        punto = PuntoVenta.objects.get(codigo="PV-BAR")
        self.admin.post(
            reverse("crear_menu_producto"),
            {"punto_venta": punto.id, "producto": producto.id, "posicion": 9},
        )
        self.assertTrue(
            MenuProducto.objects.filter(punto_venta=punto, producto=producto).exists()
        )

    def test_pi03_cambio_en_mantenedor_queda_en_historial(self):
        from .models import HistorialAccion

        mesa = Mesa.objects.get(codigo="A1")
        self.admin.post(
            reverse("editar_mesa", args=[mesa.id]),
            {"codigo": "A1", "estado": "disponible", "habilitada": "on"},
        )
        registro = HistorialAccion.objects.filter(accion="Edición de mesa").first()
        self.assertIsNotNone(registro)
        self.assertEqual(registro.usuario.username, "admin")

    def test_pi04_paginas_de_error_personalizadas(self):
        with self.settings(DEBUG=False):
            respuesta = self.admin.get("/esta-pagina-no-existe/")
        self.assertEqual(respuesta.status_code, 404)
        self.assertTemplateUsed(respuesta, "404.html")
        self.assertNotIn("Traceback", respuesta.content.decode())

    def test_pi04_pagina_500_sin_informacion_tecnica(self):
        from django.test import RequestFactory
        from .views import error_500

        respuesta = error_500(RequestFactory().get("/"))
        self.assertEqual(respuesta.status_code, 500)
        self.assertNotIn("Traceback", respuesta.content.decode())

    def test_ps01_inyeccion_sql_se_guarda_como_texto(self):
        texto = "x'); DROP TABLE ventas_producto; --"
        total_productos = Producto.objects.count()
        self.admin.post(
            reverse("crear_categoria"),
            {"nombre": texto, "activa": "on"},
        )
        self.assertTrue(Categoria.objects.filter(nombre=texto).exists())
        self.assertEqual(Producto.objects.count(), total_productos)


class PruebasUnidad3YSeguridad(TestCase):
    """Pruebas de endurecimiento, reportes HU-24, HU-02, respaldo y NoSQL (Unidad 3)."""

    def setUp(self):
        from django.core.management import call_command

        call_command("datos_demo", "--limpiar", stdout=StringIO())
        self.admin = Client()
        self.admin.login(username="admin", password="Parque2026.")
        self.cajero = Client()
        self.cajero.login(username="cajero1", password="Parque2026.")

    def test_health_check_devuelve_200_json(self):
        respuesta = self.client.get(reverse("health_check"))
        self.assertEqual(respuesta.status_code, 200)
        datos = respuesta.json()
        self.assertEqual(datos["status"], "ok")
        self.assertEqual(datos["database"], "ok")

    def test_hu02_perfil_y_cambio_de_contrasena_seguro(self):
        from .models import HistorialAccion

        perfil = self.cajero.get(reverse("mi_perfil"))
        self.assertEqual(perfil.status_code, 200)
        self.assertContains(perfil, "cajero1")

        # Contraseña débil rechazada por validadores NIST
        invalido = self.cajero.post(
            reverse("cambiar_contrasena"),
            {
                "old_password": "Parque2026.",
                "new_password1": "12345678",
                "new_password2": "12345678",
            },
        )
        self.assertEqual(invalido.status_code, 200)

        # Contraseña fuerte aceptada y mantiene sesión activa
        valido = self.cajero.post(
            reverse("cambiar_contrasena"),
            {
                "old_password": "Parque2026.",
                "new_password1": "NuevaClaveSegura2026!",
                "new_password2": "NuevaClaveSegura2026!",
            },
            follow=True,
        )
        self.assertRedirects(valido, reverse("mi_perfil"))
        self.assertTrue(
            HistorialAccion.objects.filter(
                usuario__username="cajero1",
                accion="Cambio de contraseña",
            ).exists()
        )
        nuevo_cliente = Client()
        self.assertTrue(
            nuevo_cliente.login(
                username="cajero1",
                password="NuevaClaveSegura2026!",
            )
        )

    def test_cierre_ciego_oculta_diferencia_a_cajero_y_evita_idor(self):
        from .models import CierreCaja

        self.cajero.post(reverse("abrir_caja"), {"monto_inicial": "20000"})
        respuesta = self.cajero.post(
            reverse("cerrar_caja"),
            {
                "billetes_20000": 0,
                "billetes_10000": 1,
                "billetes_5000": 0,
                "billetes_1000": 0,
                "monedas_500": 0,
                "monedas_100": 0,
                "monedas_50": 0,
                "monedas_5": 0,
                "monedas_1": 0,
                "observacion": "Faltante intencional de prueba",
            },
            follow=True,
        )
        cierre = CierreCaja.objects.latest("id")
        self.assertEqual(cierre.diferencia, -10000)
        # El cajero no debe ver ni el esperado ni la diferencia
        self.assertNotContains(respuesta, "Diferencia de cuadratura")
        self.assertNotContains(respuesta, "Monto esperado")
        self.assertContains(respuesta, "Cierre ciego")

        # Otro cajero no puede consultar el comprobante (anti-IDOR)
        cajero2 = Client()
        cajero2.login(username="cajero2", password="Parque2026.")
        bloqueo = cajero2.get(reverse("comprobante_cierre", args=[cierre.id]))
        self.assertRedirects(bloqueo, reverse("inicio"))

        # El administrador sí ve el esperado y la diferencia
        vista_admin = self.admin.get(
            reverse("comprobante_cierre", args=[cierre.id])
        )
        self.assertContains(vista_admin, "Monto esperado")
        self.assertContains(vista_admin, "Diferencia")

    def test_admin_cambio_de_precio_queda_en_historial(self):
        from .models import HistorialAccion

        self.admin.post(reverse("abrir_caja"), {"monto_inicial": "10000"})
        punto = PuntoVenta.objects.get(codigo="PV-REST")
        producto = Producto.objects.get(nombre="Churrasco")
        self.admin.post(
            reverse("nueva_venta") + f"?punto={punto.id}",
            {
                "punto_venta": punto.id,
                "carrito": json.dumps(
                    [
                        {
                            "id": producto.id,
                            "cantidad": 1,
                            "precio": 3000,
                            "comentario": "",
                        }
                    ]
                ),
                "tipo": "rapida",
                "medio_pago": "tarjeta",
            },
        )
        self.assertTrue(
            HistorialAccion.objects.filter(
                usuario__username="admin",
                accion="Cambio de precio en venta",
            ).exists()
        )

    def test_convenio_en_cobro_de_pedido_en_mesa(self):
        from .models import Convenio

        self.cajero.post(reverse("abrir_caja"), {"monto_inicial": "20000"})
        punto = PuntoVenta.objects.get(codigo="PV-REST")
        producto = Producto.objects.get(nombre="Churrasco")  # $5.500
        mesa = Mesa.objects.get(codigo="A2")
        convenio = Convenio.objects.filter(activo=True).first()
        self.assertIsNotNone(convenio)

        self.cajero.post(
            reverse("nueva_venta") + f"?punto={punto.id}",
            {
                "punto_venta": punto.id,
                "carrito": json.dumps(
                    [
                        {
                            "id": producto.id,
                            "cantidad": 2,
                            "precio": producto.precio,
                            "comentario": "",
                        }
                    ]
                ),
                "tipo": "mesa",
                "mesa": mesa.id,
            },
        )
        venta = Venta.objects.get(mesa=mesa, estado="abierta")
        esperado_desc = (venta.subtotal * convenio.descuento) // 100
        esperado_total = venta.subtotal - esperado_desc

        self.cajero.post(
            reverse("cobrar_venta", args=[venta.id]),
            {
                "medio_pago": "efectivo",
                "convenio": convenio.id,
                "monto_recibido": str(esperado_total + 1000),
                "liberar_mesa": "si",
            },
        )
        venta.refresh_from_db()
        self.assertEqual(venta.estado, "pagada")
        self.assertEqual(venta.convenio_id, convenio.id)
        self.assertEqual(venta.descuento, esperado_desc)
        self.assertEqual(venta.total, esperado_total)

    def test_reportes_calculo_real_mas_vendidos_y_control_hu24(self):
        from .models import ClienteInterno

        self.cajero.post(reverse("abrir_caja"), {"monto_inicial": "20000"})
        punto = PuntoVenta.objects.get(codigo="PV-REST")
        producto = Producto.objects.get(nombre="Papas fritas")  # $2.500
        trabajador = ClienteInterno.objects.filter(activo=True).first()

        # Venta de 3 unidades => total real = 3 * precio
        self.cajero.post(
            reverse("nueva_venta") + f"?punto={punto.id}",
            {
                "punto_venta": punto.id,
                "carrito": json.dumps(
                    [
                        {
                            "id": producto.id,
                            "cantidad": 3,
                            "precio": producto.precio,
                            "comentario": "",
                        }
                    ]
                ),
                "tipo": "rapida",
                "medio_pago": "interno",
                "cliente_interno": trabajador.id,
            },
        )
        venta_anular = Venta.objects.latest("id")

        # Segunda venta pagada que permanece vigente
        self.cajero.post(
            reverse("nueva_venta") + f"?punto={punto.id}",
            {
                "punto_venta": punto.id,
                "carrito": json.dumps(
                    [
                        {
                            "id": producto.id,
                            "cantidad": 4,
                            "precio": producto.precio,
                            "comentario": "",
                        }
                    ]
                ),
                "tipo": "rapida",
                "medio_pago": "interno",
                "cliente_interno": trabajador.id,
            },
        )
        self.admin.post(
            reverse("anular_venta", args=[venta_anular.id]),
            {"motivo": "Error de digitación"},
        )

        respuesta = self.admin.get(reverse("reportes"))
        self.assertEqual(respuesta.status_code, 200)
        mas_vendidos = {
            fila["producto__nombre"]: fila
            for fila in respuesta.context["mas_vendidos"]
        }
        self.assertEqual(mas_vendidos["Papas fritas"]["cantidad"], 4)
        self.assertEqual(
            mas_vendidos["Papas fritas"]["total"],
            4 * producto.precio,
        )
        self.assertEqual(len(respuesta.context["ventas_anuladas"]), 1)
        self.assertEqual(len(respuesta.context["consumos_internos"]), 1)

    def test_exportar_reporte_csv_con_proteccion_formula_injection(self):
        self.cajero.post(reverse("abrir_caja"), {"monto_inicial": "20000"})
        punto = PuntoVenta.objects.get(codigo="PV-REST")
        producto = Producto.objects.get(nombre="Papas fritas")
        self.cajero.post(
            reverse("nueva_venta") + f"?punto={punto.id}",
            {
                "punto_venta": punto.id,
                "carrito": json.dumps(
                    [
                        {
                            "id": producto.id,
                            "cantidad": 1,
                            "precio": producto.precio,
                            "comentario": "",
                        }
                    ]
                ),
                "tipo": "rapida",
                "medio_pago": "tarjeta",
            },
        )
        venta = Venta.objects.latest("id")
        self.admin.post(
            reverse("anular_venta", args=[venta.id]),
            {"motivo": "=CMD|' /C calc'!A0"},
        )

        respuesta = self.admin.get(reverse("exportar_reporte_csv"))
        self.assertEqual(respuesta.status_code, 200)
        self.assertIn("text/csv", respuesta["Content-Type"])
        contenido = respuesta.content.decode("utf-8-sig")
        self.assertIn("'=CMD|' /C calc'!A0", contenido)
        self.assertNotIn(";=CMD|", contenido)

    def test_ventas_jornada_oculta_cobrar_a_mesero_y_soporta_filtros(self):
        self.cajero.post(reverse("abrir_caja"), {"monto_inicial": "20000"})
        punto = PuntoVenta.objects.get(codigo="PV-REST")
        producto = Producto.objects.get(nombre="Papas fritas")
        mesa = Mesa.objects.get(codigo="B2")
        self.cajero.post(
            reverse("nueva_venta") + f"?punto={punto.id}",
            {
                "punto_venta": punto.id,
                "carrito": json.dumps(
                    [
                        {
                            "id": producto.id,
                            "cantidad": 1,
                            "precio": producto.precio,
                            "comentario": "",
                        }
                    ]
                ),
                "tipo": "mesa",
                "mesa": mesa.id,
            },
        )
        venta = Venta.objects.get(mesa=mesa, estado="abierta")

        mesero = Client()
        mesero.login(username="mesero1", password="Parque2026.")
        vista_mesero = mesero.get(reverse("ventas_jornada"))
        self.assertNotContains(
            vista_mesero, reverse("cobrar_venta", args=[venta.id])
        )

        vista_cajero = self.cajero.get(
            reverse("ventas_jornada") + f"?estado=abierta&q={venta.codigo}"
        )
        self.assertContains(
            vista_cajero, reverse("cobrar_venta", args=[venta.id])
        )

    def test_historial_soporta_filtros_usuario_y_texto(self):
        respuesta = self.admin.get(
            reverse("historial") + "?usuario=admin&q=Inicio"
        )
        self.assertEqual(respuesta.status_code, 200)
        for item in respuesta.context["acciones"]:
            self.assertEqual(item.usuario.username, "admin")

    def test_abrir_caja_no_explota_si_jornada_hoy_esta_cerrada(self):
        from .models import Jornada

        Jornada.objects.create(
            fecha=timezone.localdate(),
            usuario_apertura=User.objects.get(username="admin"),
            usuario_cierre=User.objects.get(username="admin"),
            abierta=False,
        )
        respuesta = self.cajero.post(
            reverse("abrir_caja"),
            {"monto_inicial": "10000"},
            follow=True,
        )
        self.assertRedirects(respuesta, reverse("inicio"))
        self.assertContains(respuesta, "jornada de hoy ya fue cerrada")

    def test_entregar_ticket_bloquea_usuario_sin_grupo(self):
        from .models import Ticket

        sin_rol = User.objects.create_user(
            username="visitante",
            password="Parque2026.",
        )
        self.cajero.post(reverse("abrir_caja"), {"monto_inicial": "20000"})
        punto = PuntoVenta.objects.get(codigo="PV-REST")
        producto = Producto.objects.get(nombre="Churrasco")
        self.cajero.post(
            reverse("nueva_venta") + f"?punto={punto.id}",
            {
                "punto_venta": punto.id,
                "carrito": json.dumps(
                    [
                        {
                            "id": producto.id,
                            "cantidad": 1,
                            "precio": producto.precio,
                            "comentario": "",
                        }
                    ]
                ),
                "tipo": "rapida",
                "medio_pago": "tarjeta",
            },
        )
        ticket = Ticket.objects.filter(tipo="cocina").latest("id")
        cliente = Client()
        cliente.login(username=sin_rol.username, password="Parque2026.")
        respuesta = cliente.post(reverse("entregar_ticket", args=[ticket.id]))
        self.assertRedirects(respuesta, reverse("inicio"))
        ticket.refresh_from_db()
        self.assertFalse(ticket.atendido)

    def test_cierre_caja_form_bloquea_desbordamiento_denominaciones(self):
        from .forms import CierreCajaForm

        form = CierreCajaForm(
            {
                "billetes_20000": 999999999,
                "billetes_10000": 0,
                "billetes_5000": 0,
                "billetes_1000": 0,
                "monedas_500": 0,
                "monedas_100": 0,
                "monedas_50": 0,
                "monedas_5": 0,
                "monedas_1": 0,
                "observacion": "",
            }
        )
        self.assertFalse(form.is_valid())

    def test_usuario_form_exige_contrasena_segura_nist(self):
        from .forms import UsuarioForm

        grupo = Group.objects.get(name="Cajero")
        form = UsuarioForm(
            {
                "username": "cajero_nuevo",
                "first_name": "Pedro",
                "last_name": "Tapia",
                "email": "pedro@parquesafari.cl",
                "rut": "11.111.111-1",
                "grupo": grupo.id,
                "password1": "12345678",
                "password2": "12345678",
                "is_active": True,
            }
        )
        self.assertFalse(form.is_valid())
        self.assertIn("password1", form.errors)

    def test_admin_historial_accion_es_inmutable(self):
        from django.contrib.admin.sites import AdminSite
        from django.test import RequestFactory
        from .admin import HistorialAccionAdmin
        from .models import HistorialAccion

        admin_clase = HistorialAccionAdmin(HistorialAccion, AdminSite())
        req = RequestFactory().get("/admin/")
        req.user = User.objects.get(username="admin")
        self.assertFalse(admin_clase.has_add_permission(req))
        self.assertFalse(admin_clase.has_change_permission(req))
        self.assertFalse(admin_clase.has_delete_permission(req))

    def test_comando_respaldar_bd_genera_json_valido(self):
        import tempfile
        from pathlib import Path
        from django.core.management import call_command

        with tempfile.TemporaryDirectory() as tmpdir:
            destino = Path(tmpdir) / "respaldo_prueba.json"
            salida = StringIO()
            call_command("respaldar_bd", salida=str(destino), stdout=salida)
            self.assertTrue(destino.exists())
            datos = json.loads(destino.read_text(encoding="utf-8"))
            self.assertIsInstance(datos, list)
            self.assertGreater(len(datos), 0)

    def test_auditoria_nosql_jsonl_escribe_evento(self):
        import tempfile
        from pathlib import Path
        from .views import _historial

        with tempfile.TemporaryDirectory() as tmpdir:
            ruta_jsonl = Path(tmpdir) / "audit.jsonl"
            with self.settings(AUDIT_JSONL_PATH=str(ruta_jsonl)):
                _historial(
                    User.objects.get(username="admin"),
                    "Prueba NoSQL",
                    "Evento documental de prueba",
                    metadata={"modulo": "tests"},
                )
            lineas = ruta_jsonl.read_text(encoding="utf-8").strip().splitlines()
            self.assertEqual(len(lineas), 1)
            doc = json.loads(lineas[0])
            self.assertEqual(doc["accion"], "Prueba NoSQL")
            self.assertEqual(doc["metadata"]["modulo"], "tests")

    def test_bisiesto_mismo_dia_anio_anterior(self):
        from datetime import date
        from .views import _mismo_dia_anio_anterior

        self.assertEqual(
            _mismo_dia_anio_anterior(date(2024, 2, 29)),
            date(2023, 2, 28),
        )
