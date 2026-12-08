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

<<<<<<< HEAD
        # Entregar el ticket de cocina
        ticket_cocina = Ticket.objects.get(tipo="cocina")
        self.cliente.post(
            reverse("entregar_ticket", args=[ticket_cocina.id])
        )
        ticket_cocina.refresh_from_db()
=======
        # Cocina marca el pedido como listo y el mesero lo entrega
        cocina = User.objects.create_user(username="cocina", password="x")
        cocina.groups.add(Group.objects.create(name="Cocina"))
        mesero = User.objects.create_user(username="mesero", password="x")
        mesero.groups.add(Group.objects.create(name="Mesero"))
        ticket_cocina = Ticket.objects.get(tipo="cocina")
        c = Client()
        c.force_login(cocina)
        c.post(reverse("marcar_listo", args=[ticket_cocina.id]))
        c.force_login(mesero)
        c.post(reverse("entregar_ticket", args=[ticket_cocina.id]))
        ticket_cocina.refresh_from_db()
        self.assertTrue(ticket_cocina.listo)
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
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

<<<<<<< HEAD
        # 13 consultas: incluye la verificación del rol del usuario.
        with self.assertNumQueries(13):
=======
        # 16 consultas fijas: incluye la verificación del rol del usuario,
        # la revisión de jornadas o cajas de un día anterior sin cerrar y el
        # conteo por estado de los botones de filtro (una sola consulta).
        with self.assertNumQueries(16):
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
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


<<<<<<< HEAD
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
=======
# ===================================================================
# Evaluación 3: tickets en dos pasos, uso de mesas y reportes
# ===================================================================

from datetime import date
from datetime import timedelta

from .models import CierreCaja
from .models import ClienteInterno
from .models import OcupacionMesa
from .models import HistorialAccion
from .views import _mismo_dia_anio_anterior


class BaseEvaluacion3(BaseDePruebas):
    def setUp(self):
        super().setUp()
        self.cocina = User.objects.create_user(username="cocina", password="x")
        self.cocina.groups.add(Group.objects.create(name="Cocina"))
        self.mesero = User.objects.create_user(username="mesero", password="x")
        self.mesero.groups.add(Group.objects.create(name="Mesero"))

    def como(self, usuario):
        cliente = Client()
        cliente.force_login(usuario)
        return cliente

    def vender(self, tipo="rapida", mesa=None, cantidad=1, precio=3000,
               medio="tarjeta"):
        datos = {
            "punto_venta": self.punto.id,
            "tipo": tipo,
            "medio_pago": medio,
            "monto_recibido": "0",
            "carrito": self.carrito(
                [{"id": self.producto.id, "cantidad": cantidad,
                  "precio": precio, "comentario": ""}]
            ),
        }
        if mesa:
            datos["mesa"] = mesa.id
        self.como(self.cajero).post(reverse("nueva_venta"), datos)
        return Venta.objects.order_by("-id").first()


class PruebasTicketsDosPasos(BaseEvaluacion3):
    def test_cocina_marca_listo_y_mesero_entrega_pedido_en_mesa(self):
        venta = self.vender("mesa", self.mesa)
        ticket = venta.tickets.get(tipo="cocina")
        self.como(self.cocina).post(reverse("marcar_listo", args=[ticket.id]))
        ticket.refresh_from_db()
        self.assertTrue(ticket.listo)
        self.assertFalse(ticket.atendido)
        self.como(self.mesero).post(reverse("entregar_ticket", args=[ticket.id]))
        ticket.refresh_from_db()
        self.assertTrue(ticket.atendido)
        self.assertIsNotNone(venta.detalles.get().fecha_entrega)

    def test_no_se_puede_entregar_antes_de_estar_listo(self):
        venta = self.vender("mesa", self.mesa)
        ticket = venta.tickets.get(tipo="cocina")
        self.como(self.mesero).post(reverse("entregar_ticket", args=[ticket.id]))
        ticket.refresh_from_db()
        self.assertFalse(ticket.atendido)

    def test_mesero_y_cajero_no_pueden_marcar_listo(self):
        ticket = self.vender().tickets.get(tipo="cocina")
        for usuario in (self.mesero, self.cajero):
            self.como(usuario).post(reverse("marcar_listo", args=[ticket.id]))
        ticket.refresh_from_db()
        self.assertFalse(ticket.listo)

    def test_cada_rol_entrega_solo_lo_que_le_corresponde(self):
        # Pedido en mesa: el cajero no lo entrega, el mesero sí.
        en_mesa = self.vender("mesa", self.mesa).tickets.get(tipo="cocina")
        self.como(self.cocina).post(reverse("marcar_listo", args=[en_mesa.id]))
        self.como(self.cajero).post(reverse("entregar_ticket", args=[en_mesa.id]))
        en_mesa.refresh_from_db()
        self.assertFalse(en_mesa.atendido)
        # Venta rápida: el mesero no la entrega, el cajero sí.
        rapida = self.vender().tickets.get(tipo="cocina")
        self.como(self.cocina).post(reverse("marcar_listo", args=[rapida.id]))
        self.como(self.mesero).post(reverse("entregar_ticket", args=[rapida.id]))
        rapida.refresh_from_db()
        self.assertFalse(rapida.atendido)
        self.como(self.cajero).post(reverse("entregar_ticket", args=[rapida.id]))
        rapida.refresh_from_db()
        self.assertTrue(rapida.atendido)

    def test_marcar_dos_veces_no_cambia_la_hora_registrada(self):
        ticket = self.vender().tickets.get(tipo="cocina")
        cocina = self.como(self.cocina)
        cocina.post(reverse("marcar_listo", args=[ticket.id]))
        ticket.refresh_from_db()
        primera = ticket.fecha_listo
        time.sleep(0.01)
        cocina.post(reverse("marcar_listo", args=[ticket.id]))
        ticket.refresh_from_db()
        self.assertEqual(ticket.fecha_listo, primera)

        cajero = self.como(self.cajero)
        cajero.post(reverse("entregar_ticket", args=[ticket.id]))
        ticket.refresh_from_db()
        entrega = ticket.fecha_atencion
        time.sleep(0.01)
        cajero.post(reverse("entregar_ticket", args=[ticket.id]))
        ticket.refresh_from_db()
        self.assertEqual(ticket.fecha_atencion, entrega)

    def test_pantalla_muestra_el_boton_que_corresponde_a_cada_rol(self):
        ticket = self.vender("mesa", self.mesa).tickets.get(tipo="cocina")
        pantalla = self.como(self.cocina).get(reverse("tickets"))
        self.assertContains(pantalla, reverse("marcar_listo", args=[ticket.id]))
        pantalla = self.como(self.mesero).get(reverse("tickets"))
        self.assertNotContains(pantalla, reverse("marcar_listo", args=[ticket.id]))
        self.assertContains(pantalla, "Esperando a cocina")


class PruebasUsoDeMesas(BaseEvaluacion3):
    def test_ocupacion_queda_registrada_al_cobrar_y_liberar(self):
        venta = self.vender("mesa", self.mesa)
        ocupacion = OcupacionMesa.objects.get(mesa=self.mesa)
        self.assertIsNone(ocupacion.fin)
        self.como(self.cajero).post(
            reverse("cobrar_venta", args=[venta.id]),
            {"medio_pago": "tarjeta", "liberar_mesa": "si"},
        )
        ocupacion.refresh_from_db()
        self.assertIsNotNone(ocupacion.fin)
        self.assertEqual(ocupacion.minutos, 0)

    def test_mesa_ocupada_mantiene_un_solo_registro_de_uso(self):
        # Un segundo pedido en una mesa ocupada se rechaza, así que el
        # registro de uso abierto y su hora de inicio no cambian.
        self.vender("mesa", self.mesa)
        self.mesa.refresh_from_db()
        inicio = self.mesa.fecha_ocupacion
        self.vender("mesa", self.mesa)
        self.mesa.refresh_from_db()
        self.assertEqual(self.mesa.fecha_ocupacion, inicio)
        self.assertEqual(Venta.objects.filter(mesa=self.mesa).count(), 1)
        self.assertEqual(OcupacionMesa.objects.filter(mesa=self.mesa).count(), 1)

    def test_traslado_cierra_una_ocupacion_y_abre_otra(self):
        destino = Mesa.objects.create(codigo="B1")
        venta = self.vender("mesa", self.mesa)
        self.como(self.cajero).post(
            reverse("trasladar_venta", args=[venta.id]),
            {"mesa_destino": destino.id},
        )
        self.assertIsNotNone(OcupacionMesa.objects.get(mesa=self.mesa).fin)
        self.assertIsNone(OcupacionMesa.objects.get(mesa=destino).fin)


class PruebasReportesEvaluacion3(BaseEvaluacion3):
    def reporte(self, **parametros):
        return self.como(self.admin).get(reverse("reportes"), parametros)

    def test_mas_vendidos_multiplica_precio_por_cantidad(self):
        self.vender(cantidad=3, precio=3000)
        fila = list(self.reporte().context["mas_vendidos"])[0]
        self.assertEqual(fila["cantidad"], 3)
        self.assertEqual(fila["total"], 9000)

    def test_29_de_febrero_no_rompe_la_comparacion(self):
        self.assertEqual(_mismo_dia_anio_anterior(date(2028, 2, 29)), date(2027, 2, 28))
        semana = _mismo_dia_anio_anterior(date(2028, 2, 29), "semana")
        self.assertEqual(semana.weekday(), date(2028, 2, 29).weekday())

    def test_mismo_dia_de_la_semana_del_anio_anterior(self):
        hoy = timezone.localdate()
        anterior = _mismo_dia_anio_anterior(hoy, "semana")
        self.assertEqual(anterior.weekday(), hoy.weekday())
        respuesta = self.reporte(comparar="semana")
        self.assertEqual(respuesta.context["comparacion"]["desde_anterior"], anterior)

    def test_filtro_por_fecha_muestra_solo_ese_dia(self):
        venta = self.vender()
        ayer = timezone.now() - timedelta(days=1)
        Venta.objects.filter(id=venta.id).update(fecha=ayer)
        self.assertEqual(self.reporte().context["resumen"]["cantidad"], 0)
        dia = timezone.localdate(ayer).isoformat()
        respuesta = self.reporte(desde=dia, hasta=dia)
        self.assertEqual(respuesta.context["resumen"]["cantidad"], 1)

    def test_fechas_invalidas_o_futuras_vuelven_a_hoy(self):
        hoy = timezone.localdate()
        for parametros in (
            {"desde": "2026-13-45"},
            {"desde": (hoy + timedelta(days=3)).isoformat()},
            {"desde": "2020-01-01", "hasta": hoy.isoformat()},
        ):
            respuesta = self.reporte(**parametros)
            self.assertEqual(respuesta.status_code, 200)
            self.assertEqual(respuesta.context["desde"], hoy)

    def test_reporte_de_control(self):
        cliente_interno = ClienteInterno.objects.create(
            rut="11111111-1", nombre="Ana Trabajadora", area="Cocina"
        )
        Venta.objects.create(
            usuario=self.cajero, jornada=self.jornada, caja=self.caja,
            tipo="rapida", medio_pago="interno", total=2500,
            cliente_interno=cliente_interno,
        )
        Venta.objects.create(
            usuario=self.cajero, jornada=self.jornada, caja=self.caja,
            tipo="rapida", medio_pago="efectivo", total=4000,
            estado="anulada", anulada=True, motivo_anulacion="Error de digitación",
        )
        CierreCaja.objects.create(
            caja=self.caja, monto_esperado=20000, monto_contado=19000,
            diferencia=-1000,
        )
        control = self.reporte().context["control"]
        self.assertEqual(control["cierres_con_diferencia"], 1)
        self.assertEqual(control["suma_diferencias"], -1000)
        self.assertEqual(control["total_anulado"], 4000)
        self.assertEqual(list(control["consumo_interno"])[0]["total"], 2500)

    def test_tiempos_de_preparacion_y_entrega(self):
        ticket = self.vender().tickets.get(tipo="cocina")
        self.como(self.cocina).post(reverse("marcar_listo", args=[ticket.id]))
        self.como(self.cajero).post(reverse("entregar_ticket", args=[ticket.id]))
        tiempos = self.reporte().context["tiempos"]
        self.assertEqual(tiempos["pedidos"], 1)
        self.assertEqual(tiempos["preparacion"], 0)
        self.assertEqual(tiempos["por_punto"][0]["punto"], "Restaurante")


class PruebasDeEstres(BaseEvaluacion3):
    """PE: volumen alto de datos (estrés) para reportes y tickets."""

    def _cargar_ventas(self, cantidad, dias):
        ahora = timezone.now()
        ventas = Venta.objects.bulk_create(
            [
                Venta(
                    usuario=self.cajero, jornada=self.jornada, caja=self.caja,
                    punto_venta=self.punto, tipo="rapida", medio_pago="efectivo",
                    total=3000, codigo=f"E-{n:06d}",
                )
                for n in range(cantidad)
            ]
        )
        for n, v in enumerate(ventas):
            v.fecha = ahora - timedelta(days=n % dias)
        Venta.objects.bulk_update(ventas, ["fecha"], batch_size=500)
        DetalleVenta.objects.bulk_create(
            [
                DetalleVenta(venta=v, producto=self.producto, cantidad=1,
                             precio=3000, precio_original=3000)
                for v in ventas
            ]
        )
        return ventas

    def test_pe01_reporte_de_un_anio_con_5000_ventas(self):
        self._cargar_ventas(5000, 365)
        hoy = timezone.localdate()
        inicio = time.perf_counter()
        respuesta = self.como(self.admin).get(
            reverse("reportes"),
            {"desde": (hoy - timedelta(days=364)).isoformat(),
             "hasta": hoy.isoformat()},
        )
        segundos = time.perf_counter() - inicio
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.context["resumen"]["cantidad"], 5000)
        self.assertLess(segundos, 3)

    def test_pe02_pantalla_de_tickets_con_300_pedidos_pendientes(self):
        ventas = self._cargar_ventas(300, 1)
        Ticket.objects.bulk_create(
            [Ticket(venta=v, tipo="cocina") for v in ventas]
        )
        inicio = time.perf_counter()
        respuesta = self.como(self.cocina).get(reverse("tickets"))
        segundos = time.perf_counter() - inicio
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(len(respuesta.context["pendientes"]), 300)
        self.assertLess(segundos, 2)


class PruebasCoberturaCasosDeUso(BaseEvaluacion3):
    """Pruebas que completan la cobertura de los 25 casos de uso."""

    def test_cu02_usuario_cambia_su_contrasena(self):
        c = self.como(self.cajero)
        r = c.post(reverse("password_change"), {
            "old_password": "ClaveSegura123",
            "new_password1": "SafariNueva2026",
            "new_password2": "SafariNueva2026",
        })
        self.cajero.refresh_from_db()
        self.assertTrue(self.cajero.check_password("SafariNueva2026"))
        self.assertTrue(
            HistorialAccion.objects.filter(accion="Cambio de contraseña").exists()
        )

    def test_cu02_contrasena_actual_incorrecta_es_rechazada(self):
        respuesta = self.como(self.cajero).post(reverse("password_change"), {
            "old_password": "otra",
            "new_password1": "SafariNueva2026",
            "new_password2": "SafariNueva2026",
        })
        self.assertEqual(respuesta.status_code, 200)
        self.cajero.refresh_from_db()
        self.assertTrue(self.cajero.check_password("ClaveSegura123"))

    def test_cu04_administrador_crea_punto_de_venta(self):
        self.como(self.admin).post(reverse("crear_punto_venta"), {
            "codigo": "PV-09", "nombre": "Heladería", "ubicacion": "Entrada",
            "activo": "on",
        })
        self.assertTrue(PuntoVenta.objects.filter(codigo="PV-09").exists())
        self.assertTrue(
            HistorialAccion.objects.filter(accion="Alta de punto de venta").exists()
        )

    def test_cu08_cliente_interno_valido_y_rut_invalido(self):
        admin = self.como(self.admin)
        admin.post(reverse("crear_cliente_interno"), {
            "rut": "11.111.111-1", "nombre": "Ana Soto", "area": "Cocina",
            "activo": "on",
        })
        admin.post(reverse("crear_cliente_interno"), {
            "rut": "11.111.111-2", "nombre": "Rut Malo", "area": "Cocina",
            "activo": "on",
        })
        self.assertEqual(ClienteInterno.objects.count(), 1)

    def test_cu13_convenio_aplica_su_descuento(self):
        from .models import Convenio
        convenio = Convenio.objects.create(
            nombre="Colegio", empresa="Colegio X", descuento=10
        )
        self.como(self.cajero).post(reverse("nueva_venta"), {
            "punto_venta": self.punto.id, "tipo": "rapida",
            "medio_pago": "tarjeta", "monto_recibido": "0",
            "convenio": convenio.id,
            "carrito": self.carrito([{"id": self.producto.id, "cantidad": 2,
                                      "precio": 3000, "comentario": ""}]),
        })
        venta = Venta.objects.get()
        self.assertEqual(venta.descuento, 600)
        self.assertEqual(venta.total, 5400)

    def test_cu15_consumo_interno_requiere_trabajador(self):
        trabajador = ClienteInterno.objects.create(
            rut="11111111-1", nombre="Ana Soto", area="Cocina"
        )
        datos = {
            "punto_venta": self.punto.id, "tipo": "rapida",
            "medio_pago": "interno", "monto_recibido": "0",
            "carrito": self.carrito([{"id": self.producto.id, "cantidad": 1,
                                      "precio": 3000, "comentario": ""}]),
        }
        cajero = self.como(self.cajero)
        cajero.post(reverse("nueva_venta"), datos)
        self.assertFalse(Venta.objects.exists())
        cajero.post(reverse("nueva_venta"), {**datos, "cliente_interno": trabajador.id})
        self.assertEqual(Venta.objects.get().cliente_interno, trabajador)


class PruebasPedidoDeJornadaAnterior(BaseEvaluacion3):
    """Caso real: una jornada no se cerró y su pedido de mesa quedó abierto.

    Regla: un pedido de un día anterior no se cobra en la caja de hoy; el
    administrador lo anula con su motivo y luego cierra esa jornada.
    """

    def setUp(self):
        super().setUp()
        self.jornada_vieja = Jornada.objects.create(
            fecha=timezone.localdate() - timedelta(days=6),
            usuario_apertura=self.cajero,
        )
        self.mesa.ocupar()
        self.venta_vieja = Venta.objects.create(
            usuario=self.cajero, jornada=self.jornada_vieja, mesa=self.mesa,
            tipo="mesa", medio_pago="pendiente", estado="abierta", total=3000,
        )

    def anular(self):
        return self.como(self.admin).post(
            reverse("anular_venta", args=[self.venta_vieja.id]),
            {"motivo": "Cliente se retiró sin pagar"},
        )

    def test_pedido_anterior_aparece_en_pedidos_abiertos(self):
        respuesta = self.como(self.cajero).get(reverse("mesas"))
        self.assertIn(self.venta_vieja, respuesta.context["ventas_abiertas"])
        self.assertContains(respuesta, "Jornada anterior")

    def test_pedido_anterior_no_se_cobra_en_la_caja_de_hoy(self):
        self.como(self.cajero).post(
            reverse("cobrar_venta", args=[self.venta_vieja.id]),
            {"medio_pago": "efectivo", "monto_recibido": "5000"},
        )
        self.venta_vieja.refresh_from_db()
        self.assertEqual(self.venta_vieja.estado, "abierta")
        self.assertEqual(self.caja.efectivo_esperado(), 20000)

    def test_liberar_indica_que_el_pedido_se_debe_anular(self):
        respuesta = self.como(self.cajero).post(
            reverse("liberar_mesa", args=[self.mesa.id]), follow=True
        )
        self.assertContains(respuesta, self.venta_vieja.codigo)
        self.assertContains(respuesta, "lo anula al cerrar esa jornada")

    def test_anular_con_motivo_libera_la_mesa(self):
        self.anular()
        self.venta_vieja.refresh_from_db()
        self.mesa.refresh_from_db()
        self.assertEqual(self.venta_vieja.estado, "anulada")
        self.assertEqual(self.mesa.estado, "disponible")

    def test_no_se_abre_caja_con_una_jornada_anterior_abierta(self):
        Caja.objects.all().delete()
        Jornada.objects.filter(id=self.jornada.id).delete()
        self.como(self.cajero).post(reverse("abrir_caja"), {"monto_inicial": "10000"})
        self.assertFalse(Jornada.objects.filter(fecha=timezone.localdate()).exists())

    def test_cajero_cierra_su_caja_del_dia_anterior(self):
        caja_vieja = Caja.objects.create(
            usuario=self.cajero, jornada=self.jornada_vieja, monto_inicial=5000
        )
        self.como(self.cajero).post(reverse("cerrar_caja"), {
            "billetes_20000": 0, "billetes_10000": 0, "billetes_5000": 1,
            "billetes_1000": 0, "monedas_500": 0, "monedas_100": 0,
            "monedas_50": 0, "monedas_5": 0, "monedas_1": 0, "observacion": "",
        })
        caja_vieja.refresh_from_db()
        self.caja.refresh_from_db()
        self.assertFalse(caja_vieja.abierta)
        self.assertTrue(self.caja.abierta)

    def test_cerrar_la_jornada_anterior_no_libera_mesas_de_hoy(self):
        mesa_hoy = Mesa.objects.create(codigo="B1")
        self.vender("mesa", mesa_hoy)
        admin = self.como(self.admin)
        admin.post(reverse("cerrar_jornada"))          # bloqueada: pedido pendiente
        self.jornada_vieja.refresh_from_db()
        self.assertTrue(self.jornada_vieja.abierta)
        self.anular()
        admin.post(reverse("cerrar_jornada"))
        self.jornada_vieja.refresh_from_db()
        self.jornada.refresh_from_db()
        mesa_hoy.refresh_from_db()
        self.assertFalse(self.jornada_vieja.abierta)
        self.assertTrue(self.jornada.abierta)
        self.assertEqual(mesa_hoy.estado, "ocupada")

    def test_cajero_avisa_y_el_admin_ve_el_aviso(self):
        cajero = self.como(self.cajero)
        self.assertContains(cajero.get(reverse("inicio")), "Avisar al administrador")
        cajero.post(reverse("avisar_jornada_pendiente"))
        self.assertContains(cajero.get(reverse("inicio")), "Ya avisaste al administrador")
        self.assertContains(self.como(self.admin).get(reverse("inicio")), "avisó el")

    def test_admin_cierra_la_jornada_anterior_de_una_vez(self):
        caja_vieja = Caja.objects.create(
            usuario=self.cajero, jornada=self.jornada_vieja, monto_inicial=50000
        )
        self.como(self.admin).post(reverse("cerrar_jornada"), {
            "motivo": "Cliente se retiró sin pagar",
            f"contado_{caja_vieja.id}": "48.000",
        })
        self.jornada_vieja.refresh_from_db()
        self.venta_vieja.refresh_from_db()
        caja_vieja.refresh_from_db()
        self.mesa.refresh_from_db()
        self.assertFalse(self.jornada_vieja.abierta)
        self.assertEqual(self.venta_vieja.estado, "anulada")
        self.assertFalse(caja_vieja.abierta)
        self.assertEqual(caja_vieja.cierre.diferencia, -2000)
        self.assertEqual(self.mesa.estado, "disponible")
        self.assertNotContains(
            self.como(self.cajero).get(reverse("inicio")), "no se cerró"
        )

    def test_cierre_sin_efectivo_contado_no_cierra_la_jornada(self):
        Caja.objects.create(
            usuario=self.cajero, jornada=self.jornada_vieja, monto_inicial=50000
        )
        self.como(self.admin).post(reverse("cerrar_jornada"), {
            "motivo": "Cliente se retiró sin pagar",
        })
        self.jornada_vieja.refresh_from_db()
        self.venta_vieja.refresh_from_db()
        self.assertTrue(self.jornada_vieja.abierta)
        self.assertEqual(self.venta_vieja.estado, "abierta")


class PruebasCuentaDesactivada(BaseEvaluacion3):
    """¿Qué pasa si el administrador desactiva a un cajero con su caja abierta?"""

    def desactivar(self):
        return self.como(self.admin).post(
            reverse("cambiar_estado_usuario", args=[self.cajero.id]), follow=True
        )

    def test_cuenta_desactivada_sale_del_sistema_aunque_tenga_sesion(self):
        sesion_cajero = self.como(self.cajero)
        self.assertEqual(sesion_cajero.get(reverse("inicio")).status_code, 200)
        self.desactivar()
        respuesta = sesion_cajero.get(reverse("inicio"))
        self.assertEqual(respuesta.status_code, 302)
        self.assertIn(reverse("login"), respuesta["Location"])
        self.assertFalse(Client().login(username="cajero", password="ClaveSegura123"))

    def test_desactivar_cajero_con_caja_abierta_avisa_al_administrador(self):
        self.assertContains(self.desactivar(), "tenía su caja abierta")

    def test_admin_cierra_la_caja_del_desactivado_y_la_jornada_el_mismo_dia(self):
        self.desactivar()
        self.como(self.admin).post(
            reverse("cerrar_jornada"), {f"contado_{self.caja.id}": "19000"}
        )
        self.caja.refresh_from_db()
        self.jornada.refresh_from_db()
        self.assertFalse(self.caja.abierta)
        self.assertEqual(self.caja.cierre.diferencia, -1000)
        self.assertIn("desactivada", self.caja.cierre.observacion)
        self.assertFalse(self.jornada.abierta)

    def test_caja_de_un_cajero_activo_sigue_bloqueando_el_cierre(self):
        otro = User.objects.create_user(username="otro", password="x")
        otro.groups.add(Group.objects.get(name="Cajero"))
        Caja.objects.create(usuario=otro, jornada=self.jornada, monto_inicial=10000)
        self.desactivar()
        self.como(self.admin).post(
            reverse("cerrar_jornada"), {f"contado_{self.caja.id}": "20000"}
        )
        self.jornada.refresh_from_db()
        self.caja.refresh_from_db()
        self.assertFalse(self.caja.abierta)
        self.assertTrue(self.jornada.abierta)


class PruebasUnaCajaPorDia(BaseEvaluacion3):
    """¿Qué pasa si alguien intenta abrir caja otra vez el mismo día?"""

    def test_no_se_abre_otra_caja_despues_de_cerrarla(self):
        self.caja.abierta = False
        self.caja.save()
        respuesta = self.como(self.cajero).post(
            reverse("abrir_caja"), {"monto_inicial": "1000"}, follow=True
        )
        self.assertContains(respuesta, "Ya cerraste tu caja hoy")
        self.assertEqual(
            Caja.objects.filter(usuario=self.cajero, jornada=self.jornada).count(), 1
        )

    def test_no_se_abre_caja_con_la_jornada_de_hoy_cerrada(self):
        Caja.objects.update(abierta=False)
        self.jornada.abierta = False
        self.jornada.save()
        otro = User.objects.create_user(username="otro", password="x")
        otro.groups.add(Group.objects.get(name="Cajero"))
        respuesta = self.como(otro).post(
            reverse("abrir_caja"), {"monto_inicial": "1000"}, follow=True
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "ya fue cerrada por el administrador")
        self.assertFalse(Caja.objects.filter(usuario=otro).exists())

    def test_otro_cajero_si_puede_abrir_su_caja_el_mismo_dia(self):
        self.caja.abierta = False
        self.caja.save()
        otro = User.objects.create_user(username="otro", password="x")
        otro.groups.add(Group.objects.get(name="Cajero"))
        self.como(otro).post(reverse("abrir_caja"), {"monto_inicial": "1000"})
        self.assertTrue(Caja.objects.filter(usuario=otro, abierta=True).exists())


class PruebasMesaEnLaVenta(BaseEvaluacion3):
    """¿Qué pasa si la mesa elegida se deshabilita u ocupa antes de vender?"""

    def datos(self, mesa_texto, tipo="mesa"):
        return {
            "punto_venta": self.punto.id,
            "tipo": tipo,
            "medio_pago": "tarjeta",
            "monto_recibido": "0",
            "mesa": mesa_texto,
            "carrito": self.carrito(
                [{"id": self.producto.id, "cantidad": 2, "precio": 3000,
                  "comentario": ""}]
            ),
        }

    def test_mesa_deshabilitada_no_registra_la_venta_y_mantiene_en_mesa(self):
        self.mesa.habilitada = False
        self.mesa.estado = "deshabilitada"
        self.mesa.save()
        antes = Venta.objects.count()
        respuesta = self.como(self.cajero).post(
            reverse("nueva_venta"), self.datos(self.mesa.codigo)
        )
        self.assertEqual(Venta.objects.count(), antes)
        self.assertContains(respuesta, "está deshabilitada")
        self.assertContains(respuesta, 'id="tipo-mesa" value="mesa" checked')
        self.assertEqual(respuesta.context["carrito_inicial"],
                         self.datos("")["carrito"])

    def test_mesa_ocupada_no_registra_la_venta(self):
        self.mesa.ocupar()
        antes = Venta.objects.count()
        respuesta = self.como(self.cajero).post(
            reverse("nueva_venta"), self.datos(self.mesa.codigo)
        )
        self.assertEqual(Venta.objects.count(), antes)
        self.assertContains(respuesta, "está ocupada")

    def test_se_puede_escribir_la_mesa_a_mano(self):
        texto = " mesa " + self.mesa.codigo.lower()
        self.como(self.cajero).post(reverse("nueva_venta"), self.datos(texto))
        venta = Venta.objects.order_by("-id").first()
        self.assertEqual(venta.mesa, self.mesa)
        self.mesa.refresh_from_db()
        self.assertEqual(self.mesa.estado, "ocupada")

    def test_mesa_que_no_existe(self):
        antes = Venta.objects.count()
        respuesta = self.como(self.cajero).post(
            reverse("nueva_venta"), self.datos("Z9")
        )
        self.assertEqual(Venta.objects.count(), antes)
        self.assertContains(respuesta, "no existe")


class PruebasCobroSinEntregar(BaseEvaluacion3):
    """¿Qué pasa si se cobra un pedido de mesa que aún no se entrega?"""

    def test_avisa_y_propone_no_liberar_la_mesa(self):
        venta = self.vender("mesa", self.mesa)
        respuesta = self.como(self.cajero).get(
            reverse("cobrar_venta", args=[venta.id])
        )
        self.assertContains(respuesta, "aún no se entrega completo")
        self.assertContains(respuesta, self.producto.nombre)
        self.assertContains(respuesta, 'value="no" checked')

    def test_pedido_entregado_no_muestra_aviso(self):
        venta = self.vender("mesa", self.mesa)
        venta.detalles.update(entregado=True)
        venta.tickets.update(listo=True, atendido=True)
        respuesta = self.como(self.cajero).get(
            reverse("cobrar_venta", args=[venta.id])
        )
        self.assertNotContains(respuesta, "aún no se entrega completo")
        self.assertContains(respuesta, 'value="si" checked')


class PruebasAgregarAlPedido(BaseEvaluacion3):
    """¿Qué pasa si la mesa pide más productos después del primer pedido?"""

    def setUp(self):
        super().setUp()
        self.pedido = self.vender("mesa", self.mesa, cantidad=3, precio=3000)
        self.otro = Producto.objects.create(
            nombre="Papas fritas prueba", categoria=self.producto.categoria,
            precio=2000, tipo=self.producto.tipo, activo=True,
        )
        MenuProducto.objects.create(punto_venta=self.punto, producto=self.otro)

    def agregar(self, usuario=None, venta=None):
        venta = venta or self.pedido
        return self.como(usuario or self.cajero).post(
            reverse("nueva_venta"),
            {
                "punto_venta": self.punto.id,
                "agregar_a": venta.id,
                "carrito": self.carrito(
                    [{"id": self.otro.id, "cantidad": 3, "precio": 2000,
                      "comentario": ""}]
                ),
            },
            follow=True,
        )

    def test_suma_a_la_misma_cuenta_sin_crear_otra_venta(self):
        antes = Venta.objects.count()
        respuesta = self.agregar()
        self.assertEqual(Venta.objects.count(), antes)
        self.pedido.refresh_from_db()
        self.assertEqual(self.pedido.total, 9000 + 6000)
        self.assertEqual(self.pedido.detalles.count(), 2)
        self.assertContains(respuesta, "Nuevo total")

    def test_el_ticket_nuevo_solo_trae_lo_agregado(self):
        self.agregar()
        tickets = list(
            self.pedido.tickets.filter(tipo=self.pedido.tickets.exclude(
                tipo="cliente").first().tipo).order_by("id")
        )
        self.assertEqual(len(tickets), 2)
        self.assertEqual(
            [d.producto for d in tickets[0].productos()], [self.producto]
        )
        self.assertEqual(
            [d.producto for d in tickets[1].productos()], [self.otro]
        )
        self.assertEqual(self.pedido.tickets.filter(tipo="cliente").count(), 1)

    def test_el_mesero_tambien_puede_agregar(self):
        self.agregar(self.mesero)
        self.pedido.refresh_from_db()
        self.assertEqual(self.pedido.total, 15000)

    def test_no_se_agrega_a_un_pedido_cobrado(self):
        self.pedido.estado = "pagada"
        self.pedido.save()
        respuesta = self.agregar()
        self.assertContains(respuesta, "sin cobrar")
        self.assertEqual(self.pedido.detalles.count(), 1)

    def test_entregar_el_ticket_nuevo_no_marca_lo_anterior(self):
        self.agregar()
        nuevo = self.pedido.tickets.exclude(tipo="cliente").order_by("-id").first()
        nuevo.listo = True
        nuevo.save()
        self.como(self.admin).post(reverse("entregar_ticket", args=[nuevo.id]))
        self.assertTrue(self.pedido.detalles.get(producto=self.otro).entregado)
        self.assertFalse(self.pedido.detalles.get(producto=self.producto).entregado)


class PruebasPaginacionMantenedores(BaseEvaluacion3):
    """Las listas de los mantenedores se muestran por páginas."""

    def setUp(self):
        super().setUp()
        for i in range(1, 13):
            Mesa.objects.create(codigo=f"Z{i % 10}" if i < 10 else f"Y{i % 10}")

    def test_por_defecto_muestra_10_filas(self):
        respuesta = self.como(self.admin).get(reverse("administrar_mesas"))
        pagina = respuesta.context["mesas"]
        self.assertEqual(len(pagina.object_list), 10)
        self.assertContains(respuesta, "Filas por página")

    def test_se_elige_5_y_se_recuerda_en_otro_mantenedor(self):
        cliente = self.como(self.admin)
        respuesta = cliente.get(reverse("administrar_mesas") + "?por_pagina=5&pagina=2")
        self.assertEqual(len(respuesta.context["mesas"].object_list), 5)
        self.assertEqual(respuesta.context["mesas"].number, 2)
        otra = cliente.get(reverse("usuarios"))
        self.assertEqual(otra.context["usuarios"].paginator.per_page, 5)

    def test_pagina_fuera_de_rango_muestra_la_ultima(self):
        respuesta = self.como(self.admin).get(reverse("administrar_mesas") + "?pagina=99")
        pagina = respuesta.context["mesas"]
        self.assertEqual(pagina.number, pagina.paginator.num_pages)


class PruebasEsperadoAlCerrarJornada(BaseEvaluacion3):
    """El administrador ve cuánto debería haber en cada caja que cierra."""

    def test_muestra_lo_esperado_de_la_caja(self):
        venta = self.vender("rapida")
        Venta.objects.filter(id=venta.id).update(medio_pago="efectivo")
        self.como(self.admin).post(
            reverse("cambiar_estado_usuario", args=[self.cajero.id])
        )
        respuesta = self.como(self.admin).get(reverse("cerrar_jornada"))
        caja = respuesta.context["cajas_pendientes"][0]
        self.assertEqual(caja.esperado, self.caja.efectivo_esperado())
        self.assertGreater(caja.efectivo_ventas, 0)
        self.assertContains(respuesta, "Debería haber")
        self.assertContains(respuesta, f'data-esperado="{caja.esperado}"')


class PruebasFiltrosDelMenu(BaseEvaluacion3):
    """Cada categoría aparece una sola vez en los filtros del punto de venta."""

    def test_categorias_sin_repetir(self):
        otra = Categoria.objects.create(nombre="Zeta prueba")
        for posicion, (nombre, categoria) in enumerate(
            [("A1", otra), ("A2", self.producto.categoria), ("A3", otra)], start=5
        ):
            producto = Producto.objects.create(
                nombre=nombre, categoria=categoria, precio=1000, tipo="terminado"
            )
            MenuProducto.objects.create(
                punto_venta=self.punto, producto=producto, posicion=posicion
            )
        respuesta = self.como(self.cajero).get(
            reverse("nueva_venta") + f"?punto={self.punto.id}"
        )
        html = respuesta.content.decode()
        filtros = html.split('id="filtro-categorias"')[1].split("</div>")[0]
        self.assertEqual(filtros.count("Zeta prueba"), 1)


class PruebasPaginasResumidas(BaseEvaluacion3):
    """Con muchas páginas, la barra muestra solo las cercanas y puntos suspensivos."""

    def test_muchas_paginas_se_resumen(self):
        for i in range(60):
            Mesa.objects.create(codigo=f"Q{i:02d}"[:7])
        respuesta = self.como(self.admin).get(
            reverse("administrar_mesas") + "?por_pagina=5&pagina=6"
        )
        self.assertContains(respuesta, "…")
        self.assertNotContains(respuesta, "&amp;pagina=10\"")


class PruebasFiltroVentasDelDia(BaseEvaluacion3):
    """Ventas del día: filtros por estado y folio (aporte de Wayans Crespo)."""

    def test_filtra_por_estado_y_folio(self):
        pagada = self.vender()
        abierta = self.vender(tipo="mesa", mesa=Mesa.objects.create(codigo="H7"))
        self.assertEqual(abierta.estado, "abierta")
        cliente = self.como(self.cajero)
        url = reverse("ventas_jornada")

        respuesta = cliente.get(url + "?estado=abierta")
        self.assertContains(respuesta, "<strong>%s</strong>" % abierta.codigo)
        self.assertNotContains(respuesta, "<strong>%s</strong>" % pagada.codigo)

        respuesta = cliente.get(url + "?q=" + pagada.codigo)
        self.assertContains(respuesta, "<strong>%s</strong>" % pagada.codigo)
        self.assertNotContains(respuesta, "<strong>%s</strong>" % abierta.codigo)

        respuesta = cliente.get(url + "?q=NO-EXISTE")
        self.assertContains(respuesta, "No hay ventas que coincidan con el filtro.")

    def test_botones_por_estado_con_cantidad_filtran_con_un_toque(self):
        self.vender()
        self.vender(tipo="mesa", mesa=Mesa.objects.create(codigo="H6"))
        respuesta = self.como(self.cajero).get(reverse("ventas_jornada"))
        self.assertContains(respuesta, 'href="?estado=abierta"')
        self.assertContains(respuesta, 'href="?estado=anulada"')
        self.assertEqual(
            [(n, c) for _, n, c in respuesta.context["botones_estado"]],
            [("Todas", 2), ("Pagadas", 1), ("Por cobrar", 1), ("Anuladas", 0)],
        )

    def test_estado_invalido_no_filtra(self):
        venta = self.vender()
        respuesta = self.como(self.cajero).get(reverse("ventas_jornada") + "?estado=xyz")
        self.assertContains(respuesta, "<strong>%s</strong>" % venta.codigo)


class PruebasCarritoSeguro(TestCase):
    """El carrito descarta los decimales del descuento como el servidor y
    escapa el nombre del producto (aportes de Wayans Crespo)."""

    def test_pos_js_igual_al_servidor_y_escapa_html(self):
        from pathlib import Path
        from django.conf import settings
        codigo = (Path(settings.BASE_DIR) / "static" / "js" / "pos.js").read_text(encoding="utf-8")
        self.assertIn("Math.floor((subtotal * porcentaje) / 100)", codigo)
        self.assertNotIn("Math.round((subtotal * porcentaje) / 100)", codigo)
        self.assertIn("escaparHTML(linea.nombre)", codigo)
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
