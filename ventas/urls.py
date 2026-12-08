from django.urls import path

from . import views

urlpatterns = [
    # ---------------------------------------------------------------
    # Inicio
    # ---------------------------------------------------------------
    path("", views.inicio, name="inicio"),
<<<<<<< HEAD
    path("health/", views.health_check, name="health_check"),
    # ---------------------------------------------------------------
    # Perfil y contraseña (HU-02)
    # ---------------------------------------------------------------
    path("perfil/", views.mi_perfil, name="mi_perfil"),
    path(
        "perfil/contrasena/",
        views.cambiar_contrasena,
        name="cambiar_contrasena",
    ),
=======
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
    # ---------------------------------------------------------------
    # Jornada y caja
    # ---------------------------------------------------------------
    path("abrir-caja/", views.abrir_caja, name="abrir_caja"),
    path("cerrar-caja/", views.cerrar_caja, name="cerrar_caja"),
    path(
<<<<<<< HEAD
=======
        "jornada/avisar/",
        views.avisar_jornada_pendiente,
        name="avisar_jornada_pendiente",
    ),
    path(
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
        "cerrar-caja/<int:cierre_id>/comprobante/",
        views.comprobante_cierre,
        name="comprobante_cierre",
    ),
    path(
        "movimiento-caja/",
        views.movimiento_caja,
        name="movimiento_caja",
    ),
    path(
        "cerrar-jornada/",
        views.cerrar_jornada,
        name="cerrar_jornada",
    ),
    # ---------------------------------------------------------------
    # Ventas
    # ---------------------------------------------------------------
    path("venta/nueva/", views.nueva_venta, name="nueva_venta"),
    path(
        "venta/<int:venta_id>/comprobante/",
        views.comprobante,
        name="comprobante",
    ),
    path(
        "venta/<int:venta_id>/cobrar/",
        views.cobrar_venta,
        name="cobrar_venta",
    ),
    path(
        "venta/<int:venta_id>/anular/",
        views.anular_venta,
        name="anular_venta",
    ),
    path("ventas/", views.ventas_jornada, name="ventas_jornada"),
    # ---------------------------------------------------------------
    # Tickets
    # ---------------------------------------------------------------
    path("tickets/", views.tickets, name="tickets"),
    path(
<<<<<<< HEAD
=======
        "tickets/<int:ticket_id>/listo/",
        views.marcar_listo,
        name="marcar_listo",
    ),
    path(
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
        "tickets/<int:ticket_id>/entregar/",
        views.entregar_ticket,
        name="entregar_ticket",
    ),
    # ---------------------------------------------------------------
    # Mesas
    # ---------------------------------------------------------------
    path("mesas/", views.mesas, name="mesas"),
    path(
        "mesas/<int:mesa_id>/liberar/",
        views.liberar_mesa,
        name="liberar_mesa",
    ),
    path(
        "mesas/trasladar/<int:venta_id>/",
        views.trasladar_venta,
        name="trasladar_venta",
    ),
    # ---------------------------------------------------------------
    # Reportes y auditoría
    # ---------------------------------------------------------------
    path("reportes/", views.reportes, name="reportes"),
<<<<<<< HEAD
    path(
        "reportes/exportar-csv/",
        views.exportar_reporte_csv,
        name="exportar_reporte_csv",
    ),
=======
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
    path("historial/", views.historial, name="historial"),
    # ---------------------------------------------------------------
    # Mantenedor: categorías
    # ---------------------------------------------------------------
    path("gestion/categorias/", views.categorias, name="categorias"),
    path(
        "gestion/categorias/crear/",
        views.crear_categoria,
        name="crear_categoria",
    ),
    path(
        "gestion/categorias/<int:categoria_id>/editar/",
        views.editar_categoria,
        name="editar_categoria",
    ),
    path(
        "gestion/categorias/<int:categoria_id>/desactivar/",
        views.desactivar_categoria,
        name="desactivar_categoria",
    ),
    # ---------------------------------------------------------------
    # Mantenedor: productos
    # ---------------------------------------------------------------
    path(
        "gestion/productos/",
        views.administrar_productos,
        name="administrar_productos",
    ),
    path(
        "gestion/productos/crear/",
        views.crear_producto,
        name="crear_producto",
    ),
    path(
        "gestion/productos/<int:producto_id>/editar/",
        views.editar_producto,
        name="editar_producto",
    ),
    path(
        "gestion/productos/<int:producto_id>/desactivar/",
        views.desactivar_producto,
        name="desactivar_producto",
    ),
    # ---------------------------------------------------------------
    # Mantenedor: puntos de venta
    # ---------------------------------------------------------------
    path(
        "gestion/puntos-venta/",
        views.puntos_venta,
        name="puntos_venta",
    ),
    path(
        "gestion/puntos-venta/crear/",
        views.crear_punto_venta,
        name="crear_punto_venta",
    ),
    path(
        "gestion/puntos-venta/<int:punto_id>/editar/",
        views.editar_punto_venta,
        name="editar_punto_venta",
    ),
    path(
        "gestion/puntos-venta/<int:punto_id>/desactivar/",
        views.desactivar_punto_venta,
        name="desactivar_punto_venta",
    ),
    # ---------------------------------------------------------------
    # Mantenedor: mesas
    # ---------------------------------------------------------------
    path(
        "gestion/mesas/",
        views.administrar_mesas,
        name="administrar_mesas",
    ),
    path(
        "gestion/mesas/crear/",
        views.crear_mesa,
        name="crear_mesa",
    ),
    path(
        "gestion/mesas/<int:mesa_id>/editar/",
        views.editar_mesa,
        name="editar_mesa",
    ),
    path(
        "gestion/mesas/<int:mesa_id>/deshabilitar/",
        views.deshabilitar_mesa,
        name="deshabilitar_mesa",
    ),
    # ---------------------------------------------------------------
    # Mantenedor: menús por punto de venta
    # ---------------------------------------------------------------
    path("gestion/menus/", views.menus, name="menus"),
    path(
        "gestion/menus/crear/",
        views.crear_menu_producto,
        name="crear_menu_producto",
    ),
    path(
        "gestion/menus/<int:item_id>/eliminar/",
        views.eliminar_menu_producto,
        name="eliminar_menu_producto",
    ),
    # ---------------------------------------------------------------
    # Mantenedor: usuarios
    # ---------------------------------------------------------------
    path("gestion/usuarios/", views.usuarios, name="usuarios"),
    path(
        "gestion/usuarios/crear/",
        views.crear_usuario,
        name="crear_usuario",
    ),
    path(
        "gestion/usuarios/<int:usuario_id>/editar/",
        views.editar_usuario,
        name="editar_usuario",
    ),
    path(
        "gestion/usuarios/<int:usuario_id>/estado/",
        views.cambiar_estado_usuario,
        name="cambiar_estado_usuario",
    ),
    path(
        "gestion/usuarios/<int:usuario_id>/rol/",
        views.asignar_rol,
        name="asignar_rol",
    ),
    # ---------------------------------------------------------------
    # Mantenedor: clientes internos
    # ---------------------------------------------------------------
    path(
        "gestion/clientes-internos/",
        views.clientes_internos,
        name="clientes_internos",
    ),
    path(
        "gestion/clientes-internos/crear/",
        views.crear_cliente_interno,
        name="crear_cliente_interno",
    ),
    # ---------------------------------------------------------------
    # Mantenedor: convenios
    # ---------------------------------------------------------------
    path("gestion/convenios/", views.convenios, name="convenios"),
    path(
        "gestion/convenios/crear/",
        views.crear_convenio,
        name="crear_convenio",
    ),
    # ---------------------------------------------------------------
    # Mantenedor: comentarios predefinidos
    # ---------------------------------------------------------------
    path(
        "gestion/comentarios/",
        views.comentarios,
        name="comentarios",
    ),
    path(
        "gestion/comentarios/crear/",
        views.crear_comentario,
        name="crear_comentario",
    ),
    # ---------------------------------------------------------------
    # Mantenedor: puntos de impresión
    # ---------------------------------------------------------------
    path(
        "gestion/impresoras/",
        views.impresoras,
        name="impresoras",
    ),
    path(
        "gestion/impresoras/crear/",
        views.crear_impresora,
        name="crear_impresora",
    ),
    path("gestion/clientes/<int:cliente_id>/editar/", views.editar_cliente_interno, name="editar_cliente_interno"),
    path("gestion/clientes/<int:cliente_id>/desactivar/", views.desactivar_cliente_interno, name="desactivar_cliente_interno"),
    path("gestion/convenios/<int:convenio_id>/editar/", views.editar_convenio, name="editar_convenio"),
    path("gestion/convenios/<int:convenio_id>/desactivar/", views.desactivar_convenio, name="desactivar_convenio"),
    path("gestion/comentarios/<int:comentario_id>/editar/", views.editar_comentario, name="editar_comentario"),
    path("gestion/comentarios/<int:comentario_id>/desactivar/", views.desactivar_comentario, name="desactivar_comentario"),
    path("gestion/impresoras/<int:impresora_id>/editar/", views.editar_impresora, name="editar_impresora"),
    path("gestion/impresoras/<int:impresora_id>/desactivar/", views.desactivar_impresora, name="desactivar_impresora"),
<<<<<<< HEAD
]
=======
]
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
