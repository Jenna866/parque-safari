"""Íconos SVG de la interfaz (línea simple) e ilustraciones de animales."""

from django import template
<<<<<<< HEAD
=======
from django.templatetags.static import static
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
from django.utils.html import format_html
from django.utils.safestring import mark_safe

register = template.Library()

ICONOS = {
    "inicio": '<path d="m3 11 9-8 9 8"/><path d="M5 10v10h14V10M9 20v-6h6v6"/>',
    "venta": '<path d="M4 5h2l2 10h9l2-7H7"/><circle cx="10" cy="19" r="1"/><circle cx="17" cy="19" r="1"/>',
    "mesas": '<path d="M4 7h16M6 7l-2 13M18 7l2 13M8 7V4h8v3"/>',
    "tickets": '<path d="M5 3h14v18l-3-2-4 2-4-2-3 2Z"/><path d="M9 8h6M9 12h6M9 16h4"/>',
    "grafico": '<path d="M4 20V9M10 20V4M16 20v-7M22 20H2"/>',
    "reportes": '<path d="M6 2h9l4 4v16H6Z"/><path d="M14 2v5h5M9 12h6M9 16h6"/>',
    "ajustes": '<circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M2 12h3M19 12h3M4.9 19.1 7 17M17 7l2.1-2.1"/>',
    "caja": '<rect x="3" y="6" width="18" height="13" rx="2"/><path d="M3 10h18M8 15h4"/>',
    "salir": '<path d="M10 5H4v14h6M14 8l4 4-4 4M8 12h10"/>',
    "menu": '<path d="M4 6h16M4 12h16M4 18h16"/>',
    "mas": '<path d="M12 5v14M5 12h14"/>',
    "menos": '<path d="M5 12h14"/>',
    "check": '<path d="m5 12 4 4L19 6"/>',
    "reloj": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    "usuarios": '<circle cx="9" cy="8" r="3"/><path d="M3 20v-2c0-3 2-5 6-5s6 2 6 5v2M16 5c3 0 4 2 4 4s-1 3-3 3M17 14c3 0 5 2 5 5v1"/>',
    "cubiertos": '<path d="M7 3v8M4 3v5c0 2 1 3 3 3s3-1 3-3V3M7 11v10M16 3v18M16 3c4 2 4 7 0 9"/>',
    "buscar": '<circle cx="10" cy="10" r="6"/><path d="m15 15 5 5"/>',
    "editar": '<path d="m4 16-1 5 5-1L19 9l-4-4Z"/><path d="m13 7 4 4"/>',
    "cerrar": '<path d="m6 6 12 12M18 6 6 18"/>',
    "historial": '<path d="M3 12a9 9 0 1 0 3-6.7L3 8"/><path d="M3 3v5h5M12 7v5l3 2"/>',
}

ANIMALES = {
    "leon": '<circle cx="24" cy="23" r="15" fill="currentColor" opacity=".18"/><circle cx="24" cy="23" r="10"/><path d="M17 15 13 10l7 3m11 2 4-5-7 3M20 23h.1M28 23h.1M21 28c2 2 4 2 6 0"/>',
    "jirafa": '<path d="M21 39V18c0-5 2-8 7-8 5 0 7 3 7 6 0 4-3 7-7 7h-2v16"/><path d="m23 10-2-5m10 5 2-5M14 39h22M18 18l-4 3M29 14h.1"/><circle cx="24" cy="27" r="1" fill="currentColor"/>',
    "elefante": '<path d="M9 28c0-10 6-16 15-16s15 5 15 14v11h-6V26c0-3-2-5-5-5v12c0 4-2 7-6 7-3 0-5-2-5-5"/><path d="M9 24c-5 0-6 8-2 10 3 1 6-2 7-5M32 13c4-4 9 1 6 5M16 38v4M34 37v5"/>',
    "cebra": '<path d="M10 39c1-12 2-22 11-25 8-3 17 1 18 10l-4 15M13 27h25M18 17l6 8m2-12 6 11m-19 8 7 7m5-11 8 10M17 39h21"/>',
    "mono": '<circle cx="24" cy="23" r="12"/><circle cx="11" cy="23" r="5"/><circle cx="37" cy="23" r="5"/><path d="M19 23c0-4 2-6 5-6s5 2 5 6v5c0 4-2 7-5 7s-5-3-5-7Z"/><path d="M21 28c2 1 4 1 6 0M20 20h.1M28 20h.1"/>',
}


@register.simple_tag
def icono(nombre, tamano=22):
    trazo = ICONOS.get(nombre, "")
    return format_html(
        '<svg width="{}" height="{}" viewBox="0 0 24 24" fill="none" '
        'stroke="currentColor" stroke-width="1.8" stroke-linecap="round" '
        'stroke-linejoin="round" aria-hidden="true">{}</svg>',
        tamano,
        tamano,
        mark_safe(trazo),
    )


@register.simple_tag
def animal(nombre):
    trazo = ANIMALES.get(nombre, "")
    return format_html(
        '<svg viewBox="0 0 48 48" class="animal-icon" fill="none" '
        'stroke="currentColor" stroke-width="2.3" stroke-linecap="round" '
        'stroke-linejoin="round" aria-hidden="true">{}</svg>',
        mark_safe(trazo),
    )


@register.simple_tag
def logo_leon():
    return mark_safe(
        '<svg class="brand__mark" viewBox="0 0 64 64" aria-hidden="true">'
        '<path class="mane" d="M14 47c-6-8-5-23 2-31C23 8 37 6 46 12c-6 1-10 4-12 8 '
        "7-1 13 2 16 7-5-1-8 0-10 2 5 2 8 6 9 11-6-2-11-1-14 3 4 1 7 4 8 8-8-2-14-1-18 "
        '4-1-5-5-7-11-8Z"/>'
        '<path class="face-profile" d="M25 18c6-3 14-1 18 4l-3 6 8 5-7 5c-1 7-6 11-13 '
        '11-5 0-9-2-12-6 7-2 10-7 9-13Z"/>'
        '<path d="M37 25h.1M39 37c-3 1-5 0-7-2" class="feature"/></svg>'
    )


# ---------------------------------------------------------------------
# Ilustraciones a color de los productos (estilo plano) y león principal
# ---------------------------------------------------------------------
import unicodedata

ILUSTRACIONES = {
 "safari": """<ellipse cx="32" cy="59" rx="27" ry="3" fill="#000" opacity=".08"/>
<path d="M4 38h41l4-9h8l3 9v13H4Z" fill="#2f6b4f"/>
<path d="M7 29h36v9H7Z" fill="none" stroke="#1f4d39" stroke-width="2.4"/>
<path d="M18 29v9M30 29v9" stroke="#1f4d39" stroke-width="2.4"/>
<path d="M49 31h6l2 7h-8Z" fill="#9fd3e6"/>
<path d="M4 44h56" stroke="#c88b2d" stroke-width="2.4"/>
<circle cx="16" cy="52" r="6" fill="#1d2924"/><circle cx="16" cy="52" r="2.4" fill="#c9cfcb"/>
<circle cx="47" cy="52" r="6" fill="#1d2924"/><circle cx="47" cy="52" r="2.4" fill="#c9cfcb"/>
<polygon points="30.0,2.0 33.0,6.9 38.1,4.4 37.9,10.1 43.6,10.8 40.4,15.5 44.8,19.1 39.6,21.4 41.3,26.8 35.7,25.8 34.2,31.4 30.0,27.5 25.8,31.4 24.3,25.8 18.7,26.8 20.4,21.4 15.2,19.1 19.6,15.5 16.4,10.8 22.1,10.1 21.9,4.4 27.0,6.9" fill="#7a3f14"/>
<polygon points="33.5,5.5 34.9,9.9 39.4,9.3 38.2,13.8 42.4,15.7 38.9,18.8 41.4,22.7 36.8,23.4 36.8,28.0 32.5,26.1 30.0,30.0 27.5,26.1 23.2,28.0 23.2,23.4 18.6,22.7 21.1,18.8 17.6,15.7 21.8,13.8 20.6,9.3 25.1,9.9 26.5,5.5 30.0,8.5" fill="#a8581c"/>
<path d="M30 8c6 0 9 4 9 9 0 6-4 10-9 10s-9-4-9-10c0-5 3-9 9-9Z" fill="#e2a24c"/>
<path d="M24 16l4 1.2M36 16l-4 1.2" stroke="#4a260c" stroke-width="1.8" stroke-linecap="round"/>
<circle cx="26.6" cy="18.2" r="1.1" fill="#1d1208"/><circle cx="33.4" cy="18.2" r="1.1" fill="#1d1208"/>
<path d="M26.5 23c2-1.5 5-1.5 7 0l-3.5 2.5Z" fill="#f6dcaa"/>
<path d="M28 21.2h4l-2 2Z" fill="#3a1d0a"/>""",
 "tirolesa": """<ellipse cx="32" cy="58" rx="14" ry="3" fill="#000" opacity=".07"/>
<path d="M4 10l56 16" stroke="#5b3a24" stroke-width="2.6" stroke-linecap="round"/>
<path d="M33 19l-3 10M36 20l3 9" stroke="#3c4642" stroke-width="2.4" stroke-linecap="round"/>
<circle cx="34.5" cy="18.5" r="3" fill="#d9473a"/>
<circle cx="34" cy="33" r="5.5" fill="#f2c06b"/>
<path d="M28 31c0-5 3-8 6-8s6 3 6 8Z" fill="#d9473a"/>
<path d="M30 38h8l2 10h-12Z" fill="#2f8f6a"/>
<path d="M29 41l-6-5M39 41l6-5M31 48l-3 7M37 48l3 7" stroke="#2f8f6a" stroke-width="3" stroke-linecap="round"/>
<path d="M8 46c4-6 10-6 14 0M44 50c3-4 8-4 11 0" stroke="#7fae4e" stroke-width="3" fill="none" stroke-linecap="round"/>""",
 "completo": "<ellipse cx=\"32\" cy=\"46\" rx=\"26\" ry=\"7\" fill=\"#000\" opacity=\".07\"/>\n<path d=\"M6 36c0-6 5-9 11-9h30c6 0 11 3 11 9 0 6-5 9-11 9H17c-6 0-11-3-11-9Z\" fill=\"#e3a24f\"/>\n<rect x=\"5\" y=\"27\" width=\"54\" height=\"8\" rx=\"4\" fill=\"#b54a32\"/>\n<path d=\"M9 27c3-5 6-5 9 0 3-5 6-5 9 0 3-5 6-5 9 0 3-5 6-5 9 0 3-5 6-5 9 0\" fill=\"#7fae4e\"/>\n<circle cx=\"15\" cy=\"23\" r=\"3.2\" fill=\"#d9473a\"/><circle cx=\"28\" cy=\"22\" r=\"3.2\" fill=\"#d9473a\"/><circle cx=\"41\" cy=\"23\" r=\"3.2\" fill=\"#d9473a\"/>\n<path d=\"M10 21c4-3 8 3 12 0s8 3 12 0 8 3 12 0 6 2 8 1\" stroke=\"#f6ecd2\" stroke-width=\"2.6\" fill=\"none\" stroke-linecap=\"round\"/>",
 "churrasco": "<ellipse cx=\"32\" cy=\"52\" rx=\"24\" ry=\"5\" fill=\"#000\" opacity=\".07\"/>\n<path d=\"M8 28c0-10 11-17 24-17s24 7 24 17Z\" fill=\"#e3a24f\"/>\n<path d=\"M20 17h.1M30 15h.1M40 17h.1M25 22h.1M36 21h.1\" stroke=\"#f6ecd2\" stroke-width=\"2.4\" stroke-linecap=\"round\"/>\n<path d=\"M6 31c4-4 6 2 10-1s6 2 10-1 6 2 10-1 6 2 10-1 6 2 12 0v3H6Z\" fill=\"#8cc152\"/>\n<rect x=\"7\" y=\"33\" width=\"50\" height=\"7\" rx=\"3.5\" fill=\"#7a3e24\"/>\n<rect x=\"9\" y=\"39\" width=\"46\" height=\"3\" rx=\"1.5\" fill=\"#d9473a\"/>\n<path d=\"M8 43h48c0 5-4 8-9 8H17c-5 0-9-3-9-8Z\" fill=\"#c9822f\"/>",
 "papas": "<ellipse cx=\"32\" cy=\"56\" rx=\"18\" ry=\"4\" fill=\"#000\" opacity=\".07\"/>\n<path d=\"M22 24l-3-14 4-1 3 15ZM28 24l-1-17h4l1 17ZM34 24l1-15h4l-1 15ZM39 25l4-13 4 1-4 13Z\" fill=\"#f2c14e\"/>\n<path d=\"M17 24h30l-4 30H21Z\" fill=\"#d9473a\"/>\n<path d=\"M24 36c5 4 11 4 16 0\" stroke=\"#fff\" stroke-width=\"2.6\" fill=\"none\" stroke-linecap=\"round\"/>\n<circle cx=\"26\" cy=\"31\" r=\"1.6\" fill=\"#fff\"/><circle cx=\"38\" cy=\"31\" r=\"1.6\" fill=\"#fff\"/>",
 "bebida": "<ellipse cx=\"32\" cy=\"57\" rx=\"14\" ry=\"3.5\" fill=\"#000\" opacity=\".07\"/>\n<path d=\"M19 17h26l-3 38H22Z\" fill=\"#2f8f6a\"/>\n<rect x=\"17\" y=\"13\" width=\"30\" height=\"6\" rx=\"3\" fill=\"#e9eee9\"/>\n<path d=\"M36 13l4-10\" stroke=\"#d9473a\" stroke-width=\"3.4\" stroke-linecap=\"round\"/>\n<path d=\"M21 30h22l-1 9H22Z\" fill=\"#fff\" opacity=\".9\"/>\n<path d=\"M26 34.5h12\" stroke=\"#2f8f6a\" stroke-width=\"2.4\" stroke-linecap=\"round\"/>",
 "agua": "<ellipse cx=\"32\" cy=\"58\" rx=\"12\" ry=\"3\" fill=\"#000\" opacity=\".07\"/>\n<rect x=\"27\" y=\"4\" width=\"10\" height=\"7\" rx=\"2\" fill=\"#2f6fb0\"/>\n<path d=\"M27 11c-5 3-7 7-7 12v29c0 3 3 5 5 5h14c2 0 5-2 5-5V23c0-5-2-9-7-12Z\" fill=\"#9fd3e6\"/>\n<path d=\"M20 28h24v12H20Z\" fill=\"#fff\" opacity=\".9\"/>\n<path d=\"M32 31c3 3 3 6 0 6s-3-3 0-6Z\" fill=\"#2f6fb0\"/>\n<path d=\"M24 46v6\" stroke=\"#fff\" stroke-width=\"2.4\" stroke-linecap=\"round\" opacity=\".8\"/>",
 "jugo": "<ellipse cx=\"30\" cy=\"57\" rx=\"13\" ry=\"3.5\" fill=\"#000\" opacity=\".07\"/>\n<path d=\"M18 20h24l-3 35H21Z\" fill=\"#fff\" stroke=\"#d9dcd5\" stroke-width=\"2\"/>\n<path d=\"M19.5 28h21l-2.3 25H21.8Z\" fill=\"#f29b38\"/>\n<path d=\"M27 20l-4-15\" stroke=\"#2f8f6a\" stroke-width=\"3.2\" stroke-linecap=\"round\"/>\n<circle cx=\"43\" cy=\"19\" r=\"9\" fill=\"#f29b38\"/><circle cx=\"43\" cy=\"19\" r=\"6.4\" fill=\"#fbd08a\"/>\n<path d=\"M43 12.6v12.8M36.6 19h12.8M38.5 14.5l9 9M47.5 14.5l-9 9\" stroke=\"#f29b38\" stroke-width=\"1.4\"/>",
 "galleton": "<ellipse cx=\"32\" cy=\"55\" rx=\"20\" ry=\"4\" fill=\"#000\" opacity=\".07\"/>\n<circle cx=\"32\" cy=\"31\" r=\"22\" fill=\"#d49a57\"/>\n<circle cx=\"32\" cy=\"31\" r=\"22\" fill=\"none\" stroke=\"#b47a3d\" stroke-width=\"2\"/>\n<g fill=\"#5b3a24\"><circle cx=\"23\" cy=\"22\" r=\"3\"/><circle cx=\"37\" cy=\"19\" r=\"2.6\"/><circle cx=\"42\" cy=\"32\" r=\"3\"/><circle cx=\"24\" cy=\"38\" r=\"2.8\"/><circle cx=\"33\" cy=\"31\" r=\"2.4\"/><circle cx=\"34\" cy=\"43\" r=\"2.4\"/></g>",
 "helado": "<ellipse cx=\"32\" cy=\"59\" rx=\"9\" ry=\"2.5\" fill=\"#000\" opacity=\".07\"/>\n<path d=\"M20 30l12 28 12-28Z\" fill=\"#d8a25b\"/>\n<path d=\"M23 36l14 12M27 31l12 11M37 36l-12 12M41 31l-12 11\" stroke=\"#b98445\" stroke-width=\"1.6\"/>\n<circle cx=\"24\" cy=\"25\" r=\"9\" fill=\"#ef8fa3\"/><circle cx=\"40\" cy=\"25\" r=\"9\" fill=\"#f4d9b0\"/>\n<circle cx=\"32\" cy=\"17\" r=\"10\" fill=\"#5b3a24\"/>\n<circle cx=\"23\" cy=\"9\" r=\"4\" fill=\"#5b3a24\"/><circle cx=\"41\" cy=\"9\" r=\"4\" fill=\"#5b3a24\"/>\n<circle cx=\"28.5\" cy=\"16\" r=\"1.4\" fill=\"#fff\"/><circle cx=\"35.5\" cy=\"16\" r=\"1.4\" fill=\"#fff\"/>\n<path d=\"M30 20c1.3 1.2 2.7 1.2 4 0\" stroke=\"#fff\" stroke-width=\"1.4\" fill=\"none\" stroke-linecap=\"round\"/>",
 "karts": "<ellipse cx=\"32\" cy=\"52\" rx=\"26\" ry=\"4\" fill=\"#000\" opacity=\".07\"/>\n<path d=\"M6 41h52l-4-10H40l-4-9H25l-3 9H10Z\" fill=\"#d9473a\"/>\n<circle cx=\"29\" cy=\"17\" r=\"6\" fill=\"#f2c14e\"/><path d=\"M23 17h12\" stroke=\"#3c4642\" stroke-width=\"2.6\"/>\n<circle cx=\"16\" cy=\"45\" r=\"7\" fill=\"#3c4642\"/><circle cx=\"16\" cy=\"45\" r=\"2.6\" fill=\"#d6dad6\"/>\n<circle cx=\"47\" cy=\"45\" r=\"7\" fill=\"#3c4642\"/><circle cx=\"47\" cy=\"45\" r=\"2.6\" fill=\"#d6dad6\"/>\n<path d=\"M44 31h10\" stroke=\"#fff\" stroke-width=\"2.4\" stroke-linecap=\"round\"/>",
 "jirafa": "<ellipse cx=\"32\" cy=\"58\" rx=\"16\" ry=\"3.5\" fill=\"#000\" opacity=\".07\"/>\n<path d=\"M24 56V30c0-6 3-9 8-9h2v35Z\" fill=\"#efc15a\"/>\n<rect x=\"18\" y=\"40\" width=\"26\" height=\"16\" rx=\"8\" fill=\"#efc15a\"/>\n<ellipse cx=\"37\" cy=\"16\" rx=\"11\" ry=\"8\" fill=\"#efc15a\"/>\n<ellipse cx=\"44\" cy=\"19\" rx=\"5\" ry=\"4\" fill=\"#f5d98f\"/>\n<path d=\"M31 9l-2-6M37 8l1-6\" stroke=\"#a8662a\" stroke-width=\"2.6\" stroke-linecap=\"round\"/>\n<circle cx=\"29\" cy=\"3\" r=\"2\" fill=\"#a8662a\"/><circle cx=\"38\" cy=\"2\" r=\"2\" fill=\"#a8662a\"/>\n<circle cx=\"36\" cy=\"14\" r=\"1.8\" fill=\"#1d2924\"/>\n<g fill=\"#a8662a\"><circle cx=\"28\" cy=\"30\" r=\"2.4\"/><circle cx=\"31\" cy=\"38\" r=\"2\"/><circle cx=\"24\" cy=\"46\" r=\"2.6\"/><circle cx=\"34\" cy=\"50\" r=\"2.2\"/><circle cx=\"40\" cy=\"45\" r=\"2\"/></g>",
 "ticket": "<ellipse cx=\"32\" cy=\"52\" rx=\"24\" ry=\"4\" fill=\"#000\" opacity=\".07\"/>\n<path d=\"M8 18h48v8a6 6 0 0 0 0 12v8H8v-8a6 6 0 0 0 0-12Z\" fill=\"#f2c14e\"/>\n<path d=\"M22 18v28\" stroke=\"#c98b2d\" stroke-width=\"2\" stroke-dasharray=\"3 3\"/>\n<path d=\"M38 24l2.4 5 5.4.8-3.9 3.8.9 5.4-4.8-2.6-4.8 2.6.9-5.4-3.9-3.8 5.4-.8Z\" fill=\"#d9473a\"/>",
 "generico": "<ellipse cx=\"32\" cy=\"57\" rx=\"18\" ry=\"3.5\" fill=\"#000\" opacity=\".07\"/>\n<path d=\"M14 22h36l-3 33H17Z\" fill=\"#c98b5a\"/>\n<path d=\"M24 22c0-6 4-10 8-10s8 4 8 10\" stroke=\"#7a4a24\" stroke-width=\"3\" fill=\"none\" stroke-linecap=\"round\"/>\n<g fill=\"#7a4a24\"><ellipse cx=\"32\" cy=\"42\" rx=\"5\" ry=\"4.2\"/><circle cx=\"25.5\" cy=\"35.5\" r=\"2.4\"/><circle cx=\"30\" cy=\"32\" r=\"2.4\"/><circle cx=\"35\" cy=\"32\" r=\"2.4\"/><circle cx=\"39\" cy=\"35.5\" r=\"2.4\"/></g>"
}

LEON_RUDO = """<svg viewBox="0 0 200 210" class="leon-rudo">
<ellipse cx="100" cy="200" rx="64" ry="7" fill="#000" opacity=".14"/>
<polygon points="100.0,8.0 115.1,37.7 141.7,17.5 142.4,50.8 175.1,44.1 161.3,74.5 193.6,82.6 168.0,104.0 193.6,125.4 161.3,133.5 175.1,163.9 142.4,157.2 141.7,190.5 115.1,170.3 100.0,200.0 84.9,170.3 58.3,190.5 57.6,157.2 24.9,163.9 38.7,133.5 6.4,125.4 32.0,104.0 6.4,82.6 38.7,74.5 24.9,44.1 57.6,50.8 58.3,17.5 84.9,37.7" fill="#7a3f14"/>
<polygon points="117.8,28.0 125.2,53.7 149.9,43.5 145.3,69.8 172.1,71.3 156.5,93.1 180.0,106.0 156.5,118.9 172.1,140.7 145.3,142.2 149.9,168.5 125.2,158.3 117.8,184.0 100.0,164.0 82.2,184.0 74.8,158.3 50.1,168.5 54.7,142.2 27.9,140.7 43.5,118.9 20.0,106.0 43.5,93.1 27.9,71.3 54.7,69.8 50.1,43.5 74.8,53.7 82.2,28.0 100.0,48.0" fill="#a8581c"/>
<path d="M56 62l-6-22 22 12Z M144 62l6-22-22 12Z" fill="#d18a32"/>
<path d="M58 58l-3-11 11 6Z M142 58l3-11-11 6Z" fill="#7a3f14"/>
<path d="M100 48c26 0 46 16 48 42 1 14-4 26-10 36-7 12-20 26-38 30-18-4-31-18-38-30-6-10-11-22-10-36 2-26 22-42 48-42Z" fill="#e2a24c"/>
<path d="M100 48c-10 0-19 3-26 8l26 36 26-36c-7-5-16-8-26-8Z" fill="#c98632" opacity=".55"/>
<path d="M100 100c16 0 30 10 30 26 0 14-14 28-30 30-16-2-30-16-30-30 0-16 14-26 30-26Z" fill="#f6dcaa"/>
<path d="M66 86l26 6" stroke="#4a260c" stroke-width="5" stroke-linecap="round"/>
<path d="M134 86l-26 6" stroke="#4a260c" stroke-width="5" stroke-linecap="round"/>
<path d="M72 96c6-4 13-4 19 1-6 3-13 3-19-1Z" fill="#1d1208"/>
<path d="M128 96c-6-4-13-4-19 1 6 3 13 3 19-1Z" fill="#1d1208"/>
<circle cx="84" cy="96" r="2.2" fill="#f2c94c"/><circle cx="116" cy="96" r="2.2" fill="#f2c94c"/>
<path d="M100 92v14" stroke="#c98632" stroke-width="3" stroke-linecap="round"/>
<path d="M86 112h28l-8 11h-12Z" fill="#3a1d0a"/>
<path d="M100 123v7M100 130c-6 6-14 7-20 3M100 130c6 6 14 7 20 3" stroke="#3a1d0a" stroke-width="3.2" fill="none" stroke-linecap="round"/>
<g fill="#b77a3c"><circle cx="80" cy="124" r="1.8"/><circle cx="74" cy="118" r="1.8"/><circle cx="120" cy="124" r="1.8"/><circle cx="126" cy="118" r="1.8"/></g>
<path d="M72 128l-22 4M72 134l-20 9M128 128l22 4M128 134l20 9" stroke="#fbe6bd" stroke-width="1.6" stroke-linecap="round" opacity=".9"/>
</svg>"""

# Palabras del nombre del producto -> ilustración
PALABRAS = [
    (("safari", "camion"), "safari"),
    (("completo", "hot dog", "vienesa"), "completo"),
    (("churrasco", "hamburg", "sandwich", "lomito", "barros", "chacarero"), "churrasco"),
    (("papa",), "papas"),
    (("agua",), "agua"),
    (("jugo", "limonada", "batido"), "jugo"),
    (("bebida", "gaseosa", "cafe", "te ", "refresco"), "bebida"),
    (("galle", "kuchen", "queque", "snack"), "galleton"),
    (("helado", "paleta", "cono", "sundae"), "helado"),
    (("kart",), "karts"),
    (("tirolesa", "canopy", "zipline"), "tirolesa"),
    (("peluche", "jirafa", "recuerdo"), "jirafa"),
    (("entrada", "ticket", "pase", "juego", "tirolesa"), "ticket"),
]

# Si el nombre no coincide, se usa la categoría y después el tipo
CATEGORIAS = {
    "bebida": "bebida", "helado": "helado", "snack": "galleton",
    "juego": "ticket", "recuerdo": "jirafa", "completo": "completo",
}
TIPOS = {"elaboracion": "churrasco", "juego": "ticket"}


def _normalizar(texto):
    texto = unicodedata.normalize("NFKD", str(texto or "").lower())
    return "".join(c for c in texto if not unicodedata.combining(c))


<<<<<<< HEAD
=======
# Ilustraciones de productos: Fluent Emoji Flat (Microsoft, licencia MIT),
# guardadas en static/img/productos. Se elige por palabras del nombre (las
# más específicas primero) y, si no hay coincidencia, por la categoría.
EMOJIS = [
    (('mini hamburguesa', 'hamburguesa'), "1f354"),
    (('pizza',), "1f355"),
    (('lasana',), "1f958"),
    (('spaghetti', 'tallarin'), "1f35d"),
    (('cazuela',), "1f372"),
    (('pastel de choclo', 'kuchen'), "1f967"),
    (('lomo a lo pobre',), "1f969"),
    (('costillar',), "1f356"),
    (('pescado',), "1f41f"),
    (('tabla',), "1f9c0"),
    (('pollo asado', 'pollo apanado', 'nuggets'), "1f357"),
    (('fajita', 'wrap'), "1f32f"),
    (('quesadilla',), "1fad3"),
    (('ensalada chilena',), "1f345"),
    (('ensalada',), "1f957"),
    (('empanada',), "1f95f"),
    (('papas fritas en bolsa',), "1f954"),
    (('papas fritas', 'salchipapa'), "1f35f"),
    (('completo', 'vienesa', 'hot dog'), "1f32d"),
    (('churrasco', 'barros', 'chacarero', 'lomito', 'sandwich'), "1f96a"),
    (('croissant', 'medialuna'), "1f950"),
    (('torta',), "1f370"),
    (('brownie',), "1f36b"),
    (('mote',), "1f351"),
    (('galle',), "1f36a"),
    (('mani',), "1f95c"),
    (('cabritas',), "1f37f"),
    (('algodon',), "1f36d"),
    (('banana split', 'chocobanana'), "1f34c"),
    (('milkshake',), "1f95b"),
    (('waffle',), "1f9c7"),
    (('granizado', 'paleta'), "1f367"),
    (('sundae', 'copa', 'helado artesanal'), "1f368"),
    (('te helado',), "1f9cb"),
    (('helado de frutilla',), "1f353"),
    (('menta',), "1f33f"),
    (('helado de manjar',), "1f36f"),
    (('helado de pina',), "1f34d"),
    (('frambuesa',), "1f352"),
    (('chocolate amargo',), "1f36b"),
    (('helado',), "1f366"),
    (('cafe', 'capuchino', 'chocolate caliente', 'taza'), "2615"),
    (('infusion',), "1fad6"),
    (('limonada',), "1f34b"),
    (('jugo de frutilla',), "1f353"),
    (('batido',), "1f34c"),
    (('smoothie',), "1f96d"),
    (('jugo',), "1f9c3"),
    (('agua con gas',), "1fae7"),
    (('agua',), "1f4a7"),
    (('lata',), "1f96b"),
    (('1,5',), "1f37e"),
    (('bebida',), "1f964"),
    (('mochila',), "1f392"),
    (('jirafa',), "1f992"),
    (('leon',), "1f981"),
    (('elefante',), "1f418"),
    (('cebra',), "1f993"),
    (('mono',), "1f412"),
    (('tigre',), "1f405"),
    (('hipopotamo',), "1f99b"),
    (('rinoceronte',), "1f98f"),
    (('llavero',), "1f511"),
    (('gorro',), "1f452"),
    (('gorra',), "1f9e2"),
    (('polera',), "1f455"),
    (('iman',), "1f9f2"),
    (('lapiz',), "270f"),
    (('botella',), "1f9f4"),
    (('binocular',), "1f52d"),
    (('colorear', 'libro'), "1f58d"),
    (('postal',), "1f5bc"),
    (('set de animales', 'peluche'), "1f9f8"),
    (('pulsera',), "1f4ff"),
    (('kart',), "1f3ce"),
    (('tirolesa', 'canopy'), "1fa82"),
    (('safari', 'camion'), "1f699"),
]
EMOJIS_CATEGORIA = {
    "helado": "1f366",
    "bebida": "1f964",
    "jugo": "1f9c3",
    "snack": "1f36a",
    "recuerdo": "1f9f8",
    "juego": "1f39f",
    "postre": "1f370",
    "hamburgues": "1f354",
    "pizza": "1f355",
    "ensalada": "1f957",
    "completo": "1f32d",
    "plato": "1f372",
    "infantil": "1f357",
}


def _emoji_producto(producto):
    nombre = " " + _normalizar(producto.nombre) + " "
    for palabras, codigo in EMOJIS:
        if any(p in nombre for p in palabras):
            return codigo
    categoria = _normalizar(getattr(producto.categoria, "nombre", ""))
    for parte, codigo in EMOJIS_CATEGORIA.items():
        if parte in categoria:
            return codigo
    return None


>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
def _clave_producto(producto):
    nombre = _normalizar(producto.nombre) + " "
    for palabras, clave in PALABRAS:
        if any(p in nombre for p in palabras):
            return clave
    categoria = _normalizar(getattr(producto.categoria, "nombre", ""))
    for parte, clave in CATEGORIAS.items():
        if parte in categoria:
            return clave
    return TIPOS.get(producto.tipo, "generico")


@register.simple_tag
def ilustracion(producto):
<<<<<<< HEAD
=======
    codigo = _emoji_producto(producto)
    if codigo:
        return format_html(
            '<img src="{}" class="ilustracion" alt="" loading="lazy">',
            static(f"img/productos/{codigo}.svg"),
        )
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
    trazo = ILUSTRACIONES[_clave_producto(producto)]
    return mark_safe(
        '<svg viewBox="0 0 64 64" class="ilustracion" aria-hidden="true">'
        + trazo
        + "</svg>"
    )


@register.simple_tag
def leon_principal():
    return mark_safe(LEON_RUDO)
