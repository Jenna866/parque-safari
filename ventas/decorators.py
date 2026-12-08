from functools import wraps

from django.contrib import messages
from django.contrib.auth.views import redirect_to_login
from django.shortcuts import redirect


def requiere_grupo(nombre_grupo):
    def decorador(vista_original):
        @wraps(vista_original)
        def vista_protegida(request, *args, **kwargs):
            usuario = request.user

            if not usuario.is_authenticated:
                return redirect_to_login(
                    request.get_full_path()
                )

            if usuario.is_superuser:
                return vista_original(
                    request,
                    *args,
                    **kwargs,
                )

            pertenece_al_grupo = usuario.groups.filter(
                name=nombre_grupo
            ).exists()

            if not pertenece_al_grupo:
                messages.error(
                    request,
                    "No tienes permisos para acceder a esta página.",
                )
                return redirect("inicio")

            return vista_original(
                request,
                *args,
                **kwargs,
            )

        return vista_protegida

    return decorador


def requiere_cualquier_grupo(*nombres_grupo):
    def decorador(vista_original):
        @wraps(vista_original)
        def vista_protegida(request, *args, **kwargs):
            usuario = request.user

            if not usuario.is_authenticated:
                return redirect_to_login(
                    request.get_full_path()
                )

            if usuario.is_superuser:
                return vista_original(
                    request,
                    *args,
                    **kwargs,
                )

            pertenece = usuario.groups.filter(
                name__in=nombres_grupo
            ).exists()

            if not pertenece:
                messages.error(
                    request,
                    "No tienes permisos para acceder a esta página.",
                )
                return redirect("inicio")

            return vista_original(
                request,
                *args,
                **kwargs,
            )

        return vista_protegida

    return decorador