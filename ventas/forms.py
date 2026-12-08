from datetime import timedelta

from django import forms
from django.contrib.auth.forms import AuthenticationForm
<<<<<<< HEAD
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.password_validation import validate_password
=======
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
from django.utils import timezone
from django.contrib.auth.models import Group
from django.contrib.auth.models import User
import re

from .models import Categoria
from .models import CierreCaja
from .models import ClienteInterno
from .models import ObservacionProducto
from .models import Convenio
from .models import MenuProducto
from .models import Mesa
from .models import PerfilUsuario
from .models import MovimientoCaja
from .models import Producto
from .models import PuntoImpresion
from .models import PuntoVenta

ESTILO = {"class": "form-control"}
ESTILO_SELECT = {"class": "form-select"}
ESTILO_CHECK = {"class": "form-check-input"}

MAX_INTENTOS = 5
MINUTOS_BLOQUEO = 15


def normalizar_rut(rut):
    """Deja el RUT sin puntos ni guion y en mayúscula (ej.: 123456785)."""
    return rut.replace(".", "").replace("-", "").upper().strip()


def formatear_rut(rut):
    """Devuelve el RUT con guion (ej.: 12345678-5)."""
    limpio = normalizar_rut(rut)
    return f"{limpio[:-1]}-{limpio[-1]}"


class CategoriaForm(forms.ModelForm):
    class Meta:
        model = Categoria
        fields = ["nombre", "activa"]
        labels = {
            "nombre": "Nombre",
            "activa": "Categoría activa",
        }
        widgets = {
            "nombre": forms.TextInput(attrs=ESTILO),
            "activa": forms.CheckboxInput(attrs=ESTILO_CHECK),
        }

    def clean_nombre(self):
        nombre = self.cleaned_data["nombre"].strip()
        if len(nombre) < 3:
            raise forms.ValidationError(
                "El nombre debe tener al menos 3 caracteres."
            )
        return nombre


class ProductoForm(forms.ModelForm):
    class Meta:
        model = Producto
        fields = [
            "codigo",
            "nombre",
            "categoria",
            "precio",
            "tipo",
            "activo",
        ]
        labels = {
            "codigo": "Código",
            "nombre": "Nombre",
            "categoria": "Categoría",
            "precio": "Precio ($)",
            "tipo": "Tipo de producto",
            "activo": "Producto activo",
        }
        widgets = {
            "codigo": forms.TextInput(attrs=ESTILO),
            "nombre": forms.TextInput(attrs=ESTILO),
            "categoria": forms.Select(attrs=ESTILO_SELECT),
            "precio": forms.NumberInput(attrs=ESTILO),
            "tipo": forms.Select(attrs=ESTILO_SELECT),
            "activo": forms.CheckboxInput(attrs=ESTILO_CHECK),
        }

    def clean_precio(self):
        precio = self.cleaned_data["precio"]
        if precio <= 0:
            raise forms.ValidationError(
                "El precio debe ser mayor que cero."
            )
        if precio > 1000000:
            raise forms.ValidationError(
                "El precio supera el máximo permitido."
            )
        return precio


class PuntoVentaForm(forms.ModelForm):
    class Meta:
        model = PuntoVenta
        fields = [
            "codigo",
            "nombre",
            "ubicacion",
            "usa_mesas",
            "activo",
        ]
        labels = {
            "codigo": "Código",
            "nombre": "Nombre",
            "ubicacion": "Ubicación",
            "usa_mesas": "Utiliza mesas",
            "activo": "Punto de venta activo",
        }
        widgets = {
            "codigo": forms.TextInput(attrs=ESTILO),
            "nombre": forms.TextInput(attrs=ESTILO),
            "ubicacion": forms.TextInput(attrs=ESTILO),
            "usa_mesas": forms.CheckboxInput(attrs=ESTILO_CHECK),
            "activo": forms.CheckboxInput(attrs=ESTILO_CHECK),
        }


class MesaForm(forms.ModelForm):
    class Meta:
        model = Mesa
        fields = ["codigo", "estado", "habilitada"]
        labels = {
            "codigo": "Código de mesa",
            "estado": "Estado",
            "habilitada": "Mesa habilitada",
        }
        widgets = {
            "codigo": forms.TextInput(
                attrs={**ESTILO, "maxlength": 2, "placeholder": "A1"}
            ),
            "estado": forms.Select(attrs=ESTILO_SELECT),
            "habilitada": forms.CheckboxInput(attrs=ESTILO_CHECK),
        }

    def clean_codigo(self):
        codigo = self.cleaned_data["codigo"].strip().upper()
        letras_validas = "ABCDEFGH"
        if len(codigo) != 2:
            raise forms.ValidationError(
                "El código debe tener una letra y un número (ej.: A1)."
            )
        letra, numero = codigo[0], codigo[1]
        if letra not in letras_validas:
            raise forms.ValidationError(
                "La letra debe estar entre A y H."
            )
        if numero not in "1234567":
            raise forms.ValidationError(
                "El número debe estar entre 1 y 7."
            )
        return codigo


class MenuProductoForm(forms.ModelForm):
    class Meta:
        model = MenuProducto
        fields = ["punto_venta", "producto", "posicion"]
        labels = {
            "punto_venta": "Punto de venta",
            "producto": "Producto",
            "posicion": "Posición en el menú",
        }
        widgets = {
            "punto_venta": forms.Select(attrs=ESTILO_SELECT),
            "producto": forms.Select(attrs=ESTILO_SELECT),
            "posicion": forms.NumberInput(attrs=ESTILO),
        }

    def clean_posicion(self):
        posicion = self.cleaned_data["posicion"]
        if posicion <= 0:
            raise forms.ValidationError(
                "La posición debe ser mayor que cero."
            )
        return posicion


class UsuarioForm(forms.Form):
    """Alta de usuarios con su rol (REQ-1)."""

    username = forms.CharField(
        label="Nombre de usuario",
        max_length=150,
        widget=forms.TextInput(attrs=ESTILO),
    )
    first_name = forms.CharField(
        label="Nombre",
        max_length=150,
        widget=forms.TextInput(attrs=ESTILO),
    )
    last_name = forms.CharField(
        label="Apellidos",
        max_length=150,
        widget=forms.TextInput(attrs=ESTILO),
    )
    rut = forms.CharField(
        label="RUT",
        max_length=12,
        widget=forms.TextInput(
            attrs={**ESTILO, "placeholder": "12.345.678-5"}
        ),
    )
    email = forms.EmailField(
        label="Correo",
        widget=forms.EmailInput(attrs=ESTILO),
    )
    grupo = forms.ModelChoiceField(
        label="Rol",
        queryset=Group.objects.all().order_by("name"),
        widget=forms.Select(attrs=ESTILO_SELECT),
    )
    password1 = forms.CharField(
        label="Contraseña",
        widget=forms.PasswordInput(attrs=ESTILO),
    )
    password2 = forms.CharField(
        label="Repetir contraseña",
        widget=forms.PasswordInput(attrs=ESTILO),
    )

    def clean_username(self):
        username = self.cleaned_data["username"].strip()
        if not re.fullmatch(r"[A-Za-z0-9._-]{3,30}", username):
            raise forms.ValidationError(
                "Use entre 3 y 30 caracteres: letras, números, punto, guion o guion bajo."
            )
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError(
                "Ya existe un usuario con ese nombre."
            )
        return username

    def clean(self):
        datos = super().clean()
        clave1 = datos.get("password1")
        clave2 = datos.get("password2")
        if clave1 and clave2 and clave1 != clave2:
            self.add_error(
                "password2",
                "Las contraseñas no coinciden.",
            )
<<<<<<< HEAD
        if clave1:
            usuario_tmp = User(
                username=datos.get("username", ""),
                first_name=datos.get("first_name", ""),
                last_name=datos.get("last_name", ""),
                email=datos.get("email", ""),
            )
            try:
                validate_password(clave1, user=usuario_tmp)
            except forms.ValidationError as exc:
                for mensaje in exc.messages:
                    self.add_error("password1", mensaje)
=======
        if clave1 and len(clave1) < 8:
            self.add_error(
                "password1",
                "La contraseña debe tener al menos 8 caracteres.",
            )
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
        return datos

    def _limpiar_nombre(self, campo):
        valor = self.cleaned_data[campo].strip()
        if not re.fullmatch(r"[A-Za-zÁÉÍÓÚáéíóúÑñÜü ]{2,80}", valor):
            raise forms.ValidationError(
                "Solo se permiten letras y espacios; debe tener entre 2 y 80 caracteres."
            )
        return re.sub(r"\s+", " ", valor)

    def clean_rut(self):
        return validar_rut_usuario(self.cleaned_data["rut"])

    def clean_first_name(self):
        return self._limpiar_nombre("first_name")

    def clean_last_name(self):
        return self._limpiar_nombre("last_name")


def rut_valido(rut):
    limpio = (
        rut.replace(".", "")
        .replace("-", "")
        .upper()
        .strip()
    )
    if len(limpio) < 2:
        return False
    cuerpo = limpio[:-1]
    verificador = limpio[-1]
    if not cuerpo.isdigit():
        return False
    total = 0
    multiplicador = 2
    for digito in reversed(cuerpo):
        total += int(digito) * multiplicador
        multiplicador = 2 if multiplicador == 7 else multiplicador + 1
    resto = 11 - (total % 11)
    esperado = "0" if resto == 11 else "K" if resto == 10 else str(resto)
    return verificador == esperado



def validar_rut_usuario(rut, usuario_actual=None):
    """Valida formato, dígito verificador y que el RUT no esté repetido."""
    if not rut_valido(rut):
        raise forms.ValidationError("El RUT no es válido.")
    rut = formatear_rut(rut)
    repetidos = PerfilUsuario.objects.filter(rut=rut)
    if usuario_actual is not None:
        repetidos = repetidos.exclude(usuario=usuario_actual)
    if repetidos.exists():
        raise forms.ValidationError("Ya existe un usuario con ese RUT.")
    return rut


class UsuarioEditarForm(forms.Form):
    """Edición de los datos de un usuario existente (HU-03)."""

    first_name = forms.CharField(
        label="Nombre",
        max_length=150,
        widget=forms.TextInput(attrs=ESTILO),
    )
    last_name = forms.CharField(
        label="Apellidos",
        max_length=150,
        widget=forms.TextInput(attrs=ESTILO),
    )
    rut = forms.CharField(
        label="RUT",
        max_length=12,
        widget=forms.TextInput(
            attrs={**ESTILO, "placeholder": "12.345.678-5"}
        ),
    )
    email = forms.EmailField(
        label="Correo",
        widget=forms.EmailInput(attrs=ESTILO),
    )

    def __init__(self, *args, usuario=None, **kwargs):
        self.usuario = usuario
        super().__init__(*args, **kwargs)

    _limpiar_nombre = UsuarioForm._limpiar_nombre

    def clean_first_name(self):
        return self._limpiar_nombre("first_name")

    def clean_last_name(self):
        return self._limpiar_nombre("last_name")

    def clean_rut(self):
        return validar_rut_usuario(
            self.cleaned_data["rut"],
            usuario_actual=self.usuario,
        )


class LoginSeguroForm(AuthenticationForm):
    """Inicio de sesión con bloqueo tras 5 intentos fallidos (9.4, PU-03)."""

    error_messages = {
        **AuthenticationForm.error_messages,
        "bloqueado": (
            "La cuenta está bloqueada por intentos fallidos. "
            "Intenta nuevamente en %(minutos)s minutos."
        ),
    }

    def _perfil(self, username):
        usuario = User.objects.filter(username__iexact=username).first()
        if usuario is None:
            return None
        perfil, _ = PerfilUsuario.objects.get_or_create(usuario=usuario)
        return perfil

    def clean(self):
        username = self.cleaned_data.get("username", "")
        perfil = self._perfil(username) if username else None

        if perfil and perfil.esta_bloqueado:
            restante = perfil.bloqueado_hasta - timezone.now()
            minutos = max(1, int(restante.total_seconds() // 60) + 1)
            raise forms.ValidationError(
                self.error_messages["bloqueado"],
                code="bloqueado",
                params={"minutos": minutos},
            )

        try:
            datos = super().clean()
        except forms.ValidationError:
            if perfil:
                perfil.intentos_fallidos += 1
                if perfil.intentos_fallidos >= MAX_INTENTOS:
                    perfil.bloqueado_hasta = timezone.now() + timedelta(
                        minutes=MINUTOS_BLOQUEO
                    )
                    perfil.intentos_fallidos = 0
                perfil.save(
                    update_fields=["intentos_fallidos", "bloqueado_hasta"]
                )
            raise

        if perfil:
            perfil.intentos_fallidos = 0
            perfil.bloqueado_hasta = None
            perfil.save(
                update_fields=["intentos_fallidos", "bloqueado_hasta"]
            )
        return datos

class ClienteInternoForm(forms.ModelForm):
    class Meta:
        model = ClienteInterno
        fields = ["rut", "nombre", "area", "activo"]
        labels = {
            "rut": "RUT",
            "nombre": "Nombre",
            "area": "Área o cargo",
            "activo": "Cliente interno activo",
        }
        widgets = {
            "rut": forms.TextInput(
                attrs={
                    **ESTILO,
                    "placeholder": "12.345.678-5",
                    "maxlength": 12,
                }
            ),
            "nombre": forms.TextInput(attrs=ESTILO),
            "area": forms.TextInput(attrs=ESTILO),
            "activo": forms.CheckboxInput(attrs=ESTILO_CHECK),
        }

    def clean_rut(self):
        rut = self.cleaned_data["rut"]
        rut = (
            rut.replace(".", "")
            .replace("-", "")
            .upper()
            .strip()
        )
        if not rut_valido(rut):
            raise forms.ValidationError("El RUT no es válido.")
        return f"{rut[:-1]}-{rut[-1]}"


class ConvenioForm(forms.ModelForm):
    class Meta:
        model = Convenio
        fields = ["nombre", "empresa", "descuento", "activo"]
        labels = {
            "nombre": "Nombre del convenio",
            "empresa": "Empresa",
            "descuento": "Descuento (%)",
            "activo": "Convenio activo",
        }
        widgets = {
            "nombre": forms.TextInput(attrs=ESTILO),
            "empresa": forms.TextInput(attrs=ESTILO),
            "descuento": forms.NumberInput(attrs=ESTILO),
            "activo": forms.CheckboxInput(attrs=ESTILO_CHECK),
        }

    def clean_descuento(self):
        descuento = self.cleaned_data["descuento"]
        if descuento > 100:
            raise forms.ValidationError(
                "El descuento no puede superar el 100%."
            )
        return descuento


class ObservacionProductoForm(forms.ModelForm):
    class Meta:
        model = ObservacionProducto
        fields = ["producto", "texto", "activo"]
        labels = {
            "producto": "Producto",
            "texto": "Texto del comentario",
            "activo": "Disponible",
        }
        widgets = {
            "producto": forms.Select(attrs=ESTILO_SELECT),
            "texto": forms.TextInput(attrs=ESTILO),
            "activo": forms.CheckboxInput(attrs=ESTILO_CHECK),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Solo los productos que se preparan en cocina llevan comentarios.
        self.fields["producto"].required = True
        self.fields["producto"].queryset = Producto.objects.filter(
            tipo="elaboracion",
            activo=True,
        ).order_by("nombre")

    def clean(self):
        datos = super().clean()
        producto = datos.get("producto")
        texto = (datos.get("texto") or "").strip()
        repetido = ObservacionProducto.objects.filter(
            producto=producto,
            texto__iexact=texto,
        ).exclude(pk=self.instance.pk)
        if producto and texto and repetido.exists():
            self.add_error(
                "texto",
                "Ese comentario ya existe para este producto.",
            )
        return datos


class PuntoImpresionForm(forms.ModelForm):
    class Meta:
        model = PuntoImpresion
        fields = ["nombre", "tipo", "punto_venta", "activo"]
        labels = {
            "nombre": "Nombre",
            "tipo": "Tipo de documento",
            "punto_venta": "Punto de venta",
            "activo": "Activo",
        }
        widgets = {
            "nombre": forms.TextInput(attrs=ESTILO),
            "tipo": forms.Select(attrs=ESTILO_SELECT),
            "punto_venta": forms.Select(attrs=ESTILO_SELECT),
            "activo": forms.CheckboxInput(attrs=ESTILO_CHECK),
        }


class MovimientoCajaForm(forms.ModelForm):
    class Meta:
        model = MovimientoCaja
        fields = ["tipo", "monto", "motivo"]
        labels = {
            "tipo": "Tipo de movimiento",
            "monto": "Monto ($)",
            "motivo": "Motivo",
        }
        widgets = {
            "tipo": forms.Select(attrs=ESTILO_SELECT),
            "monto": forms.NumberInput(attrs=ESTILO),
            "motivo": forms.TextInput(attrs=ESTILO),
        }

    def clean_monto(self):
        monto = self.cleaned_data["monto"]
        if monto <= 0:
            raise forms.ValidationError(
                "El monto debe ser mayor que cero."
            )
        return monto


class CierreCajaForm(forms.ModelForm):
    """Conteo de billetes y monedas para la cuadratura (REQ-4)."""

    class Meta:
        model = CierreCaja
        fields = [
            "billetes_20000",
            "billetes_10000",
            "billetes_5000",
            "billetes_1000",
            "monedas_500",
            "monedas_100",
            "monedas_50",
            "monedas_5",
            "monedas_1",
            "observacion",
        ]
        labels = {
            "billetes_20000": "Billetes de $20.000",
            "billetes_10000": "Billetes de $10.000",
            "billetes_5000": "Billetes de $5.000",
            "billetes_1000": "Billetes de $1.000",
            "monedas_500": "Monedas de $500",
            "monedas_100": "Monedas de $100",
            "monedas_50": "Monedas de $50",
            "monedas_5": "Monedas de $5",
            "monedas_1": "Monedas de $1",
            "observacion": "Observaciones",
        }
        widgets = {
            "billetes_20000": forms.NumberInput(
                attrs={**ESTILO, "min": 0, "class": "form-control conteo"}
            ),
            "billetes_10000": forms.NumberInput(
                attrs={**ESTILO, "min": 0, "class": "form-control conteo"}
            ),
            "billetes_5000": forms.NumberInput(
                attrs={**ESTILO, "min": 0, "class": "form-control conteo"}
            ),
            "billetes_1000": forms.NumberInput(
                attrs={**ESTILO, "min": 0, "class": "form-control conteo"}
            ),
            "monedas_500": forms.NumberInput(
                attrs={**ESTILO, "min": 0, "class": "form-control conteo"}
            ),
            "monedas_100": forms.NumberInput(
                attrs={**ESTILO, "min": 0, "class": "form-control conteo"}
            ),
            "monedas_50": forms.NumberInput(
                attrs={**ESTILO, "min": 0, "class": "form-control conteo"}
            ),
            "monedas_5": forms.NumberInput(
                attrs={**ESTILO, "min": 0, "class": "form-control conteo"}
            ),
            "monedas_1": forms.NumberInput(
                attrs={**ESTILO, "min": 0, "class": "form-control conteo"}
            ),
            "observacion": forms.Textarea(
                attrs={**ESTILO, "rows": 2}
            ),
<<<<<<< HEAD
        }

    MAX_UNIDADES_DENOMINACION = 10000

    def clean(self):
        datos = super().clean()
        campos_conteo = [
            "billetes_20000",
            "billetes_10000",
            "billetes_5000",
            "billetes_1000",
            "monedas_500",
            "monedas_100",
            "monedas_50",
            "monedas_5",
            "monedas_1",
        ]
        for campo in campos_conteo:
            valor = datos.get(campo)
            if valor is not None and valor > self.MAX_UNIDADES_DENOMINACION:
                self.add_error(
                    campo,
                    "La cantidad supera el máximo permitido por denominación.",
                )
        return datos


class CambioContrasenaSeguroForm(PasswordChangeForm):
    """Cambio de contraseña del propio usuario (HU-02, NIST SP 800-63B)."""

    old_password = forms.CharField(
        label="Contraseña actual",
        strip=False,
        widget=forms.PasswordInput(
            attrs={**ESTILO, "autocomplete": "current-password"}
        ),
    )
    new_password1 = forms.CharField(
        label="Nueva contraseña",
        strip=False,
        widget=forms.PasswordInput(
            attrs={**ESTILO, "autocomplete": "new-password"}
        ),
        help_text=(
            "Mínimo 8 caracteres. No uses contraseñas comunes ni solo números."
        ),
    )
    new_password2 = forms.CharField(
        label="Confirmar nueva contraseña",
        strip=False,
        widget=forms.PasswordInput(
            attrs={**ESTILO, "autocomplete": "new-password"}
        ),
    )
=======
        }
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
