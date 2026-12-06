import logging

from django.contrib import messages
from django.contrib.auth.signals import user_logged_in
from django.contrib.auth.signals import user_logged_out
from django.contrib.auth.signals import user_login_failed
from django.dispatch import receiver

from .models import Caja
from .models import HistorialAccion

logger = logging.getLogger(__name__)


@receiver(user_logged_in)
def registrar_login(sender, request, user, **kwargs):
    HistorialAccion.registrar(user, "Inicio de sesión", "Acceso exitoso")
    logger.info("Inicio de sesión correcto: %s", user.username)


@receiver(user_login_failed)
def registrar_login_fallido(sender, credentials, request=None, **kwargs):
    logger.warning(
        "Intento de inicio de sesión fallido: %s",
        credentials.get("username", ""),
    )


@receiver(user_logged_out)
def recordar_caja_abierta(sender, request, user, **kwargs):
    """Al salir con la caja abierta, se recuerda cerrarla al final del turno."""
    if user is not None and Caja.activa_de(user):
        messages.warning(
            request,
            "Tu caja sigue abierta. Recuerda cerrarla antes de "
            "terminar tu turno.",
        )
