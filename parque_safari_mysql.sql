-- =====================================================================
-- Parque Safari - Sistema de ventas y control de jornada
-- Modelo físico: script de creación de la base de datos
-- Motor: MySQL 8.4 LTS (InnoDB, utf8mb4)
-- Generado a partir de los modelos Django del prototipo (app "ventas").
-- Orden: 1) creación de tablas, 2) restricciones UNIQUE, índices y
--        llaves foráneas (integridad referencial).
-- =====================================================================

CREATE DATABASE IF NOT EXISTS parque_safari
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE parque_safari;

SET FOREIGN_KEY_CHECKS = 0;

-- ---------------------------------------------------------------------
-- TABLAS DE AUTENTICACIÓN Y SESIONES (Django)
-- ---------------------------------------------------------------------

-- Tipos de contenido de Django (uso interno del framework).
CREATE TABLE `django_content_type` (
    `id` integer AUTO_INCREMENT NOT NULL PRIMARY KEY,
    `app_label` varchar(100) NOT NULL,
    `model` varchar(100) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Permisos del sistema (Django).
CREATE TABLE `auth_permission` (
    `id` integer AUTO_INCREMENT NOT NULL PRIMARY KEY,
    `name` varchar(255) NOT NULL,
    `content_type_id` integer NOT NULL,
    `codename` varchar(100) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Roles del sistema: Administrador, Cajero, Mesero y Cocina.
CREATE TABLE `auth_group` (
    `id` integer AUTO_INCREMENT NOT NULL PRIMARY KEY,
    `name` varchar(150) NOT NULL UNIQUE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Relación entre roles y permisos.
CREATE TABLE `auth_group_permissions` (
    `id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY,
    `group_id` integer NOT NULL,
    `permission_id` integer NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Usuarios del sistema. La contraseña se guarda cifrada (PBKDF2).
CREATE TABLE `auth_user` (
    `id` integer AUTO_INCREMENT NOT NULL PRIMARY KEY,
    `password` varchar(128) NOT NULL,
    `last_login` datetime(6) NULL,
    `is_superuser` bool NOT NULL,
    `username` varchar(150) NOT NULL UNIQUE,
    `first_name` varchar(150) NOT NULL,
    `last_name` varchar(150) NOT NULL,
    `email` varchar(254) NOT NULL,
    `is_staff` bool NOT NULL,
    `is_active` bool NOT NULL,
    `date_joined` datetime(6) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Rol asignado a cada usuario.
CREATE TABLE `auth_user_groups` (
    `id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY,
    `user_id` integer NOT NULL,
    `group_id` integer NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Permisos individuales de usuario (Django).
CREATE TABLE `auth_user_user_permissions` (
    `id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY,
    `user_id` integer NOT NULL,
    `permission_id` integer NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Registro de cambios hechos desde el panel de administración de Django.
CREATE TABLE `django_admin_log` (
    `id` integer AUTO_INCREMENT NOT NULL PRIMARY KEY,
    `action_time` datetime(6) NOT NULL,
    `user_id` integer NOT NULL,
    `content_type_id` integer NULL,
    `object_id` longtext NULL,
    `object_repr` varchar(200) NOT NULL,
    `action_flag` smallint UNSIGNED NOT NULL CHECK (`action_flag` >= 0),
    `change_message` longtext NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Sesiones activas de los usuarios.
CREATE TABLE `django_session` (
    `session_key` varchar(40) NOT NULL PRIMARY KEY,
    `session_data` longtext NOT NULL,
    `expire_date` datetime(6) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ---------------------------------------------------------------------
-- TABLAS DEL SISTEMA DE VENTAS
-- ---------------------------------------------------------------------

-- Categorías de productos (Bebidas, Completos y sándwiches, Helados, etc.).
CREATE TABLE `ventas_categoria` (
    `id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY,
    `nombre` varchar(100) NOT NULL UNIQUE,
    `activa` bool NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Puntos de venta del parque (Restaurante, Barra, Heladería, etc.).
CREATE TABLE `ventas_puntoventa` (
    `id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY,
    `codigo` varchar(20) NOT NULL UNIQUE,
    `nombre` varchar(100) NOT NULL,
    `ubicacion` varchar(150) NOT NULL,
    `usa_mesas` bool NOT NULL,
    `activo` bool NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Puntos de impresión de tickets: cocina, barra y comprobante de cliente (REQ-11).
CREATE TABLE `ventas_puntoimpresion` (
    `id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY,
    `nombre` varchar(80) NOT NULL,
    `tipo` varchar(20) NOT NULL,
    `punto_venta_id` bigint NULL,
    `activo` bool NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Productos a la venta, con precio, categoría y tipo.
CREATE TABLE `ventas_producto` (
    `id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY,
    `codigo` varchar(30) NULL UNIQUE,
    `nombre` varchar(100) NOT NULL,
    `categoria_id` bigint NULL,
    `precio` integer UNSIGNED NOT NULL CHECK (`precio` >= 0),
    `tipo` varchar(20) NOT NULL,
    `activo` bool NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Productos que ofrece cada punto de venta y su posición en el menú (REQ-6).
CREATE TABLE `ventas_menuproducto` (
    `id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY,
    `punto_venta_id` bigint NOT NULL,
    `producto_id` bigint NOT NULL,
    `posicion` integer UNSIGNED NOT NULL CHECK (`posicion` >= 0),
    CONSTRAINT `producto_unico_por_punto_venta` UNIQUE (`punto_venta_id`, `producto_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Comentarios rápidos de cada producto de elaboración propia (REQ-14), por ejemplo "Sin palta" para el completo.
CREATE TABLE `ventas_observacionproducto` (
    `id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY,
    `producto_id` bigint NULL,
    `texto` varchar(120) NOT NULL,
    `activo` bool NOT NULL,
    CONSTRAINT `comentario_unico_por_producto` UNIQUE (`producto_id`, `texto`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Convenios con empresas que autorizan un descuento (REQ-13).
CREATE TABLE `ventas_convenio` (
    `id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY,
    `nombre` varchar(100) NOT NULL UNIQUE,
    `empresa` varchar(120) NOT NULL,
    `descuento` smallint UNSIGNED NOT NULL CHECK (`descuento` >= 0),
    `activo` bool NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Mesas del restaurante, códigos A1 a H7 (REQ-7).
CREATE TABLE `ventas_mesa` (
    `id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY,
    `codigo` varchar(2) NOT NULL UNIQUE,
    `estado` varchar(20) NOT NULL,
    `habilitada` bool NOT NULL,
    `fecha_ocupacion` datetime(6) NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Jornada de ventas del día (REQ-9).
CREATE TABLE `ventas_jornada` (
    `id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY,
    `fecha` date NOT NULL UNIQUE,
    `abierta` bool NOT NULL,
    `fecha_apertura` datetime(6) NOT NULL,
    `fecha_cierre` datetime(6) NULL,
    `usuario_apertura_id` integer NULL,
    `usuario_cierre_id` integer NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Caja individual de cada cajero dentro de una jornada (REQ-10).
CREATE TABLE `ventas_caja` (
    `id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY,
    `usuario_id` integer NOT NULL,
    `jornada_id` bigint NOT NULL,
    `monto_inicial` integer UNSIGNED NOT NULL CHECK (`monto_inicial` >= 0),
    `abierta` bool NOT NULL,
    `fecha_apertura` datetime(6) NOT NULL,
    `fecha_cierre` datetime(6) NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Ingresos y retiros de dinero de una caja.
CREATE TABLE `ventas_movimientocaja` (
    `id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY,
    `caja_id` bigint NOT NULL,
    `tipo` varchar(20) NOT NULL,
    `monto` integer UNSIGNED NOT NULL CHECK (`monto` >= 0),
    `motivo` varchar(255) NOT NULL,
    `fecha` datetime(6) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Cuadratura de caja con conteo de billetes y monedas (REQ-11).
CREATE TABLE `ventas_cierrecaja` (
    `id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY,
    `caja_id` bigint NOT NULL UNIQUE,
    `billetes_20000` integer UNSIGNED NOT NULL CHECK (`billetes_20000` >= 0),
    `billetes_10000` integer UNSIGNED NOT NULL CHECK (`billetes_10000` >= 0),
    `billetes_5000` integer UNSIGNED NOT NULL CHECK (`billetes_5000` >= 0),
    `billetes_1000` integer UNSIGNED NOT NULL CHECK (`billetes_1000` >= 0),
    `monedas_500` integer UNSIGNED NOT NULL CHECK (`monedas_500` >= 0),
    `monedas_100` integer UNSIGNED NOT NULL CHECK (`monedas_100` >= 0),
    `monedas_50` integer UNSIGNED NOT NULL CHECK (`monedas_50` >= 0),
    `monedas_5` integer UNSIGNED NOT NULL CHECK (`monedas_5` >= 0),
    `monedas_1` integer UNSIGNED NOT NULL CHECK (`monedas_1` >= 0),
    `monto_contado` integer UNSIGNED NOT NULL CHECK (`monto_contado` >= 0),
    `monto_esperado` integer UNSIGNED NOT NULL CHECK (`monto_esperado` >= 0),
    `diferencia` integer NOT NULL,
    `observacion` longtext NOT NULL,
    `fecha` datetime(6) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Trabajadores que registran consumo interno (REQ-15).
CREATE TABLE `ventas_clienteinterno` (
    `id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY,
    `rut` varchar(12) NOT NULL UNIQUE,
    `nombre` varchar(150) NOT NULL,
    `area` varchar(100) NOT NULL,
    `activo` bool NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Encabezado de cada venta: usuario, jornada, caja, mesa, convenio y totales.
CREATE TABLE `ventas_venta` (
    `id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY,
    `codigo` varchar(20) NULL UNIQUE,
    `usuario_id` integer NOT NULL,
    `jornada_id` bigint NOT NULL,
    `caja_id` bigint NULL,
    `punto_venta_id` bigint NULL,
    `mesa_id` bigint NULL,
    `cliente_interno_id` bigint NULL,
    `convenio_id` bigint NULL,
    `tipo` varchar(10) NOT NULL,
    `medio_pago` varchar(20) NOT NULL,
    `subtotal` integer UNSIGNED NOT NULL CHECK (`subtotal` >= 0),
    `descuento` integer UNSIGNED NOT NULL CHECK (`descuento` >= 0),
    `total` integer UNSIGNED NOT NULL CHECK (`total` >= 0),
    `observacion` varchar(255) NOT NULL,
    `estado` varchar(20) NOT NULL,
    `fecha` datetime(6) NOT NULL,
    `anulada` bool NOT NULL,
    `motivo_anulacion` longtext NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Productos de cada venta, con cantidad, precio y comentario.
CREATE TABLE `ventas_detalleventa` (
    `id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY,
    `venta_id` bigint NOT NULL,
    `producto_id` bigint NOT NULL,
    `cantidad` integer UNSIGNED NOT NULL CHECK (`cantidad` >= 0),
    `precio` integer UNSIGNED NOT NULL CHECK (`precio` >= 0),
    `precio_original` integer UNSIGNED NOT NULL CHECK (`precio_original` >= 0),
    `comentario` varchar(255) NOT NULL,
    `entregado` bool NOT NULL,
<<<<<<< HEAD
    `fecha_entrega` datetime(6) NULL
=======
    `fecha_entrega` datetime(6) NULL,
    `ticket_id` bigint NULL
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Pago de una venta: medio de pago, monto recibido y vuelto.
CREATE TABLE `ventas_pago` (
    `id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY,
    `venta_id` bigint NOT NULL UNIQUE,
    `medio` varchar(20) NOT NULL,
    `monto_recibido` integer UNSIGNED NOT NULL CHECK (`monto_recibido` >= 0),
    `vuelto` integer UNSIGNED NOT NULL CHECK (`vuelto` >= 0),
    `fecha` datetime(6) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Tickets generados por cada venta para cocina, barra o cliente (REQ-17).
<<<<<<< HEAD
=======
-- Dos pasos: cocina o barra lo marca listo (fecha_listo) y luego el mesero
-- o el cajero lo marca entregado (fecha_atencion) (REQ-18, REQ-21, REQ-23).
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
CREATE TABLE `ventas_ticket` (
    `id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY,
    `venta_id` bigint NOT NULL,
    `tipo` varchar(20) NOT NULL,
    `punto_impresion_id` bigint NULL,
    `generado_en` datetime(6) NOT NULL,
<<<<<<< HEAD
=======
    `listo` bool NOT NULL,
    `fecha_listo` datetime(6) NULL,
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
    `atendido` bool NOT NULL,
    `fecha_atencion` datetime(6) NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

<<<<<<< HEAD
=======
-- Cada uso de una mesa, desde que se ocupa hasta que se libera (REQ-19).
CREATE TABLE `ventas_ocupacionmesa` (
    `id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY,
    `mesa_id` bigint NOT NULL,
    `inicio` datetime(6) NOT NULL,
    `fin` datetime(6) NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
-- Datos adicionales del usuario: RUT único y control de intentos fallidos de inicio de sesión (bloqueo de 15 minutos tras 5 intentos).
CREATE TABLE `ventas_perfilusuario` (
    `id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY,
    `usuario_id` integer NOT NULL UNIQUE,
    `rut` varchar(12) NULL UNIQUE,
    `intentos_fallidos` smallint UNSIGNED NOT NULL CHECK (`intentos_fallidos` >= 0),
    `bloqueado_hasta` datetime(6) NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Registro de las acciones de los usuarios para auditoría (REQ-25).
CREATE TABLE `ventas_historialaccion` (
    `id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY,
    `usuario_id` integer NOT NULL,
    `accion` varchar(100) NOT NULL,
    `detalle` longtext NOT NULL,
    `fecha` datetime(6) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ---------------------------------------------------------------------
-- RESTRICCIONES ÚNICAS E ÍNDICES
-- ---------------------------------------------------------------------

ALTER TABLE `django_content_type` ADD CONSTRAINT `django_content_type_app_label_model_76bd3d3b_uniq` UNIQUE (`app_label`, `model`);
ALTER TABLE `auth_permission` ADD CONSTRAINT `auth_permission_content_type_id_codename_01ab375a_uniq` UNIQUE (`content_type_id`, `codename`);
ALTER TABLE `auth_group_permissions` ADD CONSTRAINT `auth_group_permissions_group_id_permission_id_0cd325b0_uniq` UNIQUE (`group_id`, `permission_id`);
ALTER TABLE `auth_user_groups` ADD CONSTRAINT `auth_user_groups_user_id_group_id_94350c0c_uniq` UNIQUE (`user_id`, `group_id`);
ALTER TABLE `auth_user_user_permissions` ADD CONSTRAINT `auth_user_user_permissions_user_id_permission_id_14a6b632_uniq` UNIQUE (`user_id`, `permission_id`);
CREATE INDEX `django_session_expire_date_a5c62663` ON `django_session` (`expire_date`);
<<<<<<< HEAD
=======
-- Índices por fecha: aceleran los reportes, que filtran por día o rango.
CREATE INDEX `ventas_venta_fecha_f446e05a` ON `ventas_venta` (`fecha`);
CREATE INDEX `ventas_ticket_generado_en_86b988ff` ON `ventas_ticket` (`generado_en`);
CREATE INDEX `ventas_ocupacionmesa_inicio_d91fa675` ON `ventas_ocupacionmesa` (`inicio`);
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a

-- ---------------------------------------------------------------------
-- LLAVES FORÁNEAS (integridad referencial)
-- ---------------------------------------------------------------------


-- auth_permission
ALTER TABLE `auth_permission`
    ADD CONSTRAINT `auth_permission_content_type_id_2f476e4b_fk_django_co`
    FOREIGN KEY (`content_type_id`)
    REFERENCES `django_content_type` (`id`);

-- auth_group_permissions
ALTER TABLE `auth_group_permissions`
    ADD CONSTRAINT `auth_group_permissions_group_id_b120cbf9_fk_auth_group_id`
    FOREIGN KEY (`group_id`)
    REFERENCES `auth_group` (`id`);
ALTER TABLE `auth_group_permissions`
    ADD CONSTRAINT `auth_group_permissio_permission_id_84c5c92e_fk_auth_perm`
    FOREIGN KEY (`permission_id`)
    REFERENCES `auth_permission` (`id`);

-- auth_user_groups
ALTER TABLE `auth_user_groups`
    ADD CONSTRAINT `auth_user_groups_user_id_6a12ed8b_fk_auth_user_id`
    FOREIGN KEY (`user_id`)
    REFERENCES `auth_user` (`id`);
ALTER TABLE `auth_user_groups`
    ADD CONSTRAINT `auth_user_groups_group_id_97559544_fk_auth_group_id`
    FOREIGN KEY (`group_id`)
    REFERENCES `auth_group` (`id`);

-- auth_user_user_permissions
ALTER TABLE `auth_user_user_permissions`
    ADD CONSTRAINT `auth_user_user_permissions_user_id_a95ead1b_fk_auth_user_id`
    FOREIGN KEY (`user_id`)
    REFERENCES `auth_user` (`id`);
ALTER TABLE `auth_user_user_permissions`
    ADD CONSTRAINT `auth_user_user_permi_permission_id_1fbb5f2c_fk_auth_perm`
    FOREIGN KEY (`permission_id`)
    REFERENCES `auth_permission` (`id`);

-- django_admin_log
ALTER TABLE `django_admin_log`
    ADD CONSTRAINT `django_admin_log_user_id_c564eba6_fk_auth_user_id`
    FOREIGN KEY (`user_id`)
    REFERENCES `auth_user` (`id`);
ALTER TABLE `django_admin_log`
    ADD CONSTRAINT `django_admin_log_content_type_id_c4bce8eb_fk_django_co`
    FOREIGN KEY (`content_type_id`)
    REFERENCES `django_content_type` (`id`);

-- ventas_puntoimpresion
ALTER TABLE `ventas_puntoimpresion`
    ADD CONSTRAINT `ventas_puntoimpresio_punto_venta_id_63cf20a9_fk_ventas_pu`
    FOREIGN KEY (`punto_venta_id`)
    REFERENCES `ventas_puntoventa` (`id`);

-- ventas_producto
ALTER TABLE `ventas_producto`
    ADD CONSTRAINT `ventas_producto_categoria_id_8d465d20_fk_ventas_categoria_id`
    FOREIGN KEY (`categoria_id`)
    REFERENCES `ventas_categoria` (`id`);

-- ventas_menuproducto
ALTER TABLE `ventas_menuproducto`
    ADD CONSTRAINT `ventas_menuproducto_punto_venta_id_9ee4169f_fk_ventas_pu`
    FOREIGN KEY (`punto_venta_id`)
    REFERENCES `ventas_puntoventa` (`id`);
ALTER TABLE `ventas_menuproducto`
    ADD CONSTRAINT `ventas_menuproducto_producto_id_9df2abfa_fk_ventas_producto_id`
    FOREIGN KEY (`producto_id`)
    REFERENCES `ventas_producto` (`id`);

-- ventas_observacionproducto
ALTER TABLE `ventas_observacionproducto`
    ADD CONSTRAINT `ventas_observacionpr_producto_id_820c9d66_fk_ventas_pr`
    FOREIGN KEY (`producto_id`)
    REFERENCES `ventas_producto` (`id`);

-- ventas_jornada
ALTER TABLE `ventas_jornada`
    ADD CONSTRAINT `ventas_jornada_usuario_apertura_id_eb65d5e2_fk_auth_user_id`
    FOREIGN KEY (`usuario_apertura_id`)
    REFERENCES `auth_user` (`id`);
ALTER TABLE `ventas_jornada`
    ADD CONSTRAINT `ventas_jornada_usuario_cierre_id_5c40378d_fk_auth_user_id`
    FOREIGN KEY (`usuario_cierre_id`)
    REFERENCES `auth_user` (`id`);

-- ventas_caja
ALTER TABLE `ventas_caja`
    ADD CONSTRAINT `ventas_caja_usuario_id_14c8c160_fk_auth_user_id`
    FOREIGN KEY (`usuario_id`)
    REFERENCES `auth_user` (`id`);
ALTER TABLE `ventas_caja`
    ADD CONSTRAINT `ventas_caja_jornada_id_a11f06e4_fk_ventas_jornada_id`
    FOREIGN KEY (`jornada_id`)
    REFERENCES `ventas_jornada` (`id`);

-- ventas_movimientocaja
ALTER TABLE `ventas_movimientocaja`
    ADD CONSTRAINT `ventas_movimientocaja_caja_id_04133d7a_fk_ventas_caja_id`
    FOREIGN KEY (`caja_id`)
    REFERENCES `ventas_caja` (`id`);

-- ventas_cierrecaja
ALTER TABLE `ventas_cierrecaja`
    ADD CONSTRAINT `ventas_cierrecaja_caja_id_280ff099_fk_ventas_caja_id`
    FOREIGN KEY (`caja_id`)
    REFERENCES `ventas_caja` (`id`);

-- ventas_venta
ALTER TABLE `ventas_venta`
    ADD CONSTRAINT `ventas_venta_usuario_id_a710a973_fk_auth_user_id`
    FOREIGN KEY (`usuario_id`)
    REFERENCES `auth_user` (`id`);
ALTER TABLE `ventas_venta`
    ADD CONSTRAINT `ventas_venta_jornada_id_5b47cc77_fk_ventas_jornada_id`
    FOREIGN KEY (`jornada_id`)
    REFERENCES `ventas_jornada` (`id`);
ALTER TABLE `ventas_venta`
    ADD CONSTRAINT `ventas_venta_caja_id_01793f7d_fk_ventas_caja_id`
    FOREIGN KEY (`caja_id`)
    REFERENCES `ventas_caja` (`id`);
ALTER TABLE `ventas_venta`
    ADD CONSTRAINT `ventas_venta_punto_venta_id_5b4cba04_fk_ventas_puntoventa_id`
    FOREIGN KEY (`punto_venta_id`)
    REFERENCES `ventas_puntoventa` (`id`);
ALTER TABLE `ventas_venta`
    ADD CONSTRAINT `ventas_venta_mesa_id_e52d256b_fk_ventas_mesa_id`
    FOREIGN KEY (`mesa_id`)
    REFERENCES `ventas_mesa` (`id`);
ALTER TABLE `ventas_venta`
    ADD CONSTRAINT `ventas_venta_cliente_interno_id_d7e6c5bf_fk_ventas_cl`
    FOREIGN KEY (`cliente_interno_id`)
    REFERENCES `ventas_clienteinterno` (`id`);
ALTER TABLE `ventas_venta`
    ADD CONSTRAINT `ventas_venta_convenio_id_dc550421_fk_ventas_convenio_id`
    FOREIGN KEY (`convenio_id`)
    REFERENCES `ventas_convenio` (`id`);

-- ventas_detalleventa
ALTER TABLE `ventas_detalleventa`
    ADD CONSTRAINT `ventas_detalleventa_venta_id_c370bcd7_fk_ventas_venta_id`
    FOREIGN KEY (`venta_id`)
    REFERENCES `ventas_venta` (`id`);
ALTER TABLE `ventas_detalleventa`
    ADD CONSTRAINT `ventas_detalleventa_producto_id_a820c807_fk_ventas_producto_id`
    FOREIGN KEY (`producto_id`)
    REFERENCES `ventas_producto` (`id`);
<<<<<<< HEAD
=======
ALTER TABLE `ventas_detalleventa`
    ADD CONSTRAINT `ventas_detalleventa_ticket_id_5e5b8218_fk_ventas_ticket_id`
    FOREIGN KEY (`ticket_id`)
    REFERENCES `ventas_ticket` (`id`);
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a

-- ventas_pago
ALTER TABLE `ventas_pago`
    ADD CONSTRAINT `ventas_pago_venta_id_7c1fb503_fk_ventas_venta_id`
    FOREIGN KEY (`venta_id`)
    REFERENCES `ventas_venta` (`id`);

<<<<<<< HEAD
=======
-- ventas_ocupacionmesa
ALTER TABLE `ventas_ocupacionmesa`
    ADD CONSTRAINT `ventas_ocupacionmesa_mesa_id_f4312920_fk_ventas_mesa_id`
    FOREIGN KEY (`mesa_id`)
    REFERENCES `ventas_mesa` (`id`);

>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
-- ventas_ticket
ALTER TABLE `ventas_ticket`
    ADD CONSTRAINT `ventas_ticket_venta_id_22da0968_fk_ventas_venta_id`
    FOREIGN KEY (`venta_id`)
    REFERENCES `ventas_venta` (`id`);
ALTER TABLE `ventas_ticket`
    ADD CONSTRAINT `ventas_ticket_punto_impresion_id_f6daefef_fk_ventas_pu`
    FOREIGN KEY (`punto_impresion_id`)
    REFERENCES `ventas_puntoimpresion` (`id`);

-- ventas_perfilusuario
ALTER TABLE `ventas_perfilusuario`
    ADD CONSTRAINT `ventas_perfilusuario_usuario_id_b111a3d1_fk_auth_user_id`
    FOREIGN KEY (`usuario_id`)
    REFERENCES `auth_user` (`id`);

-- ventas_historialaccion
ALTER TABLE `ventas_historialaccion`
    ADD CONSTRAINT `ventas_historialaccion_usuario_id_fa20b52d_fk_auth_user_id`
    FOREIGN KEY (`usuario_id`)
    REFERENCES `auth_user` (`id`);

SET FOREIGN_KEY_CHECKS = 1;
