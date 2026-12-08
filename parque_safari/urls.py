from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include
from django.urls import path

from ventas import views
from ventas.forms import LoginSeguroForm

urlpatterns = [
    path("admin/", admin.site.urls),
    path(
        "login/",
        auth_views.LoginView.as_view(
            authentication_form=LoginSeguroForm,
        ),
        name="login",
    ),
<<<<<<< HEAD
=======
    path(
        "password_change/",
        views.CambiarContrasenaView.as_view(),
        name="password_change",
    ),
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
    path("", include("django.contrib.auth.urls")),
    path("", include("ventas.urls")),
]

# Páginas de error personalizadas (REQ de personalización de errores)
handler403 = "ventas.views.error_403"
handler404 = "ventas.views.error_404"
handler500 = "ventas.views.error_500"