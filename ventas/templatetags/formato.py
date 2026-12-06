from django import template

register = template.Library()


@register.filter
def pesos(valor):
    """Formatea un monto en pesos chilenos: 1200 -> $1.200."""
    try:
        numero = int(valor)
    except (TypeError, ValueError):
        return valor
    signo = "-" if numero < 0 else ""
    return f"{signo}${abs(numero):,}".replace(",", ".")
