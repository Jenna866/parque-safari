/* ==================================================================
   Carrito de venta para la pantalla táctil (sin recargar la página)
   ================================================================== */

(function () {
    "use strict";

    const contenedor = document.getElementById("pos");
    if (!contenedor) {
        return;
    }

    const puedeCambiarPrecio =
        contenedor.dataset.puedeCambiarPrecio === "1";

    const carrito = new Map();

    // Comentarios rápidos de cada producto (definidos en Mantenedores).
    const datosComentarios = document.getElementById("comentarios-producto");
    const comentariosProducto = datosComentarios
        ? JSON.parse(datosComentarios.textContent)
        : {};

    const lista = document.getElementById("lista-carrito");
    const vacio = document.getElementById("carrito-vacio");
    const campoCarrito = document.getElementById("carrito");
    const campoTotal = document.getElementById("total-venta");
    const campoSubtotal = document.getElementById("subtotal-venta");
    const campoDescuento = document.getElementById("descuento-venta");
    const selectConvenio = document.getElementById("convenio");
    const selectPago = document.getElementById("medio_pago");
    const bloqueEfectivo = document.getElementById("bloque-efectivo");
    const bloqueInterno = document.getElementById("bloque-interno");
    const campoRecibido = document.getElementById("monto_recibido");
    const campoVuelto = document.getElementById("vuelto");
    const selectMesa = document.getElementById("mesa");
    const formulario = document.getElementById("form-venta");

<<<<<<< HEAD
    function formatoCLP(valor) {
        return "$" + Number(valor).toLocaleString("es-CL");
    }

=======
    // Evita que el nombre de un producto se interprete como HTML (XSS).
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
    function escaparHTML(texto) {
        return String(texto)
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/"/g, "&quot;")
            .replace(/'/g, "&#39;");
    }

<<<<<<< HEAD
=======
    function formatoCLP(valor) {
        return "$" + Number(valor).toLocaleString("es-CL");
    }

>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
    function descuentoActual(subtotal) {
        if (!selectConvenio || !selectConvenio.value) {
            return 0;
        }
        const opcion = selectConvenio.selectedOptions[0];
        const porcentaje = Number(opcion.dataset.descuento || 0);
<<<<<<< HEAD
=======
        // Igual que el servidor: los decimales del descuento se descartan.
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
        return Math.floor((subtotal * porcentaje) / 100);
    }

    function subtotalCarrito() {
        let total = 0;
        carrito.forEach(function (linea) {
            total += linea.precio * linea.cantidad;
        });
        return total;
    }

    function sincronizarCampo() {
        const datos = [];
        carrito.forEach(function (linea) {
            datos.push({
                id: linea.id,
                cantidad: linea.cantidad,
                precio: linea.precio,
                comentario: linea.comentario,
            });
        });
        campoCarrito.value = JSON.stringify(datos);
    }

    function actualizarTotales() {
        const subtotal = subtotalCarrito();
        const descuento = descuentoActual(subtotal);
        const total = subtotal - descuento;

        campoSubtotal.textContent = formatoCLP(subtotal);
        campoDescuento.textContent = "- " + formatoCLP(descuento);
        campoTotal.textContent = formatoCLP(total);

<<<<<<< HEAD
=======
        // Total repetido en el botón de confirmar y en la barra inferior
        // (pantallas angostas), para no tener que bajar hasta el detalle.
        document.querySelectorAll(".js-total-pedido").forEach(function (el) {
            el.textContent = formatoCLP(total);
        });
        let unidades = 0;
        carrito.forEach(function (linea) { unidades += linea.cantidad; });
        document.querySelectorAll(".js-unidades-pedido").forEach(function (el) {
            el.textContent = unidades + (unidades === 1 ? " producto" : " productos");
        });
        const barra = document.getElementById("barra-pedido");
        if (barra) {
            barra.classList.toggle("is-visible", unidades > 0);
        }

>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
        const recibido = Number(campoRecibido ? campoRecibido.value : 0);
        if (campoVuelto) {
            campoVuelto.textContent = formatoCLP(
                Math.max(recibido - total, 0)
            );
        }

        sincronizarCampo();
    }

    function pintar() {
        lista.innerHTML = "";

        if (carrito.size === 0) {
            vacio.classList.remove("d-none");
            actualizarTotales();
            return;
        }

        vacio.classList.add("d-none");

        carrito.forEach(function (linea, id) {
            const fila = document.createElement("div");
            fila.className = "linea-carrito";

            const precioEditable = puedeCambiarPrecio
                ? '<input type="number" class="form-control form-control-sm ' +
                  'precio-linea mt-1" min="1" step="50" value="' +
                  linea.precio +
                  '" data-id="' + id + '">'
                : '<div class="small text-muted">' +
                  formatoCLP(linea.precio) +
                  " c/u</div>";

            fila.innerHTML =
                '<div class="d-flex justify-content-between align-items-start">' +
                '<div class="flex-grow-1 pe-2">' +
                '<div class="fw-bold">' + escaparHTML(linea.nombre) + "</div>" +
                '<div class="small text-muted">' +
                formatoCLP(linea.precio * linea.cantidad) + "</div>" +
                precioEditable +
                "</div>" +
                '<div class="cantidad-control">' +
                '<button type="button" class="btn btn-outline-secondary btn-sm" ' +
                'data-accion="menos" data-id="' + id + '">&minus;</button>' +
                '<input type="number" class="form-control form-control-sm" ' +
                'value="' + linea.cantidad + '" min="1" max="99" ' +
                'data-accion="cantidad" data-id="' + id + '">' +
                '<button type="button" class="btn btn-outline-secondary btn-sm" ' +
                'data-accion="mas" data-id="' + id + '">+</button>' +
                "</div>" +
                "</div>";

            if (linea.tipo === "elaboracion") {
                const comentario = document.createElement("input");
                comentario.type = "text";
                comentario.className = "form-control form-control-sm mt-2";
                comentario.placeholder = "Observación (ej.: sin mayonesa)";
                comentario.value = linea.comentario || "";
                comentario.dataset.accion = "comentario";
                comentario.dataset.id = id;
                comentario.maxLength = 255;

                const rapidos = comentariosProducto[id] || [];
                if (rapidos.length) {
                    const chips = document.createElement("div");
                    chips.className = "comentarios-rapidos";
                    rapidos.forEach(function (texto) {
                        const chip = document.createElement("button");
                        chip.type = "button";
                        chip.className = "chip-comentario";
                        chip.textContent = texto;
                        chip.dataset.accion = "chip";
                        chip.dataset.id = id;
                        chip.dataset.texto = texto;
                        if ((linea.comentario || "").indexOf(texto) !== -1) {
                            chip.classList.add("is-active");
                        }
                        chips.appendChild(chip);
                    });
                    fila.appendChild(chips);
                }

                fila.appendChild(comentario);
            }

            const quitar = document.createElement("button");
            quitar.type = "button";
            quitar.className = "btn btn-link btn-sm text-danger p-0 mt-1";
            quitar.textContent = "Quitar";
            quitar.dataset.accion = "quitar";
            quitar.dataset.id = id;
            fila.appendChild(quitar);

            lista.appendChild(fila);
        });

        actualizarTotales();
    }

    function agregar(boton) {
        const id = boton.dataset.id;
        const existente = carrito.get(id);

        if (existente) {
            if (existente.cantidad < 99) {
                existente.cantidad += 1;
            }
        } else {
            carrito.set(id, {
                id: id,
                nombre: boton.dataset.nombre,
                precio: Number(boton.dataset.precio),
                tipo: boton.dataset.tipo,
                cantidad: 1,
                comentario: "",
            });
        }

        pintar();
    }

    contenedor.addEventListener("click", function (evento) {
        const producto = evento.target.closest(".btn-producto");
        if (producto) {
            agregar(producto);
            return;
        }

        const accion = evento.target.dataset.accion;
        if (!accion) {
            return;
        }

        const id = evento.target.dataset.id;
        const linea = carrito.get(id);
        if (!linea) {
            return;
        }

        if (accion === "mas" && linea.cantidad < 99) {
            linea.cantidad += 1;
        }

        if (accion === "menos") {
            linea.cantidad -= 1;
            if (linea.cantidad < 1) {
                carrito.delete(id);
            }
        }

        if (accion === "quitar") {
            carrito.delete(id);
        }

        if (accion === "chip") {
            // Agrega o quita el comentario rápido del producto.
            const texto = evento.target.dataset.texto;
            let partes = (linea.comentario || "")
                .split(",")
                .map(function (p) { return p.trim(); })
                .filter(function (p) { return p; });
            if (partes.indexOf(texto) === -1) {
                partes.push(texto);
            } else {
                partes = partes.filter(function (p) { return p !== texto; });
            }
            linea.comentario = partes.join(", ").slice(0, 255);
        }

        pintar();
    });

    contenedor.addEventListener("input", function (evento) {
        const accion = evento.target.dataset.accion;
        const id = evento.target.dataset.id;
        const linea = carrito.get(id);

        if (!linea) {
            return;
        }

        if (accion === "cantidad") {
            let cantidad = parseInt(evento.target.value, 10);
            if (isNaN(cantidad) || cantidad < 1) {
                cantidad = 1;
            }
            if (cantidad > 99) {
                cantidad = 99;
            }
            linea.cantidad = cantidad;
            actualizarTotales();
        }

        if (accion === "comentario") {
            linea.comentario = evento.target.value.slice(0, 255);
            sincronizarCampo();
        }

        if (evento.target.classList.contains("precio-linea")) {
            let precio = parseInt(evento.target.value, 10);
            if (isNaN(precio) || precio < 1) {
                precio = 1;
            }
            linea.precio = precio;
            actualizarTotales();
        }
    });

    contenedor.addEventListener("change", function (evento) {
        if (evento.target.classList.contains("precio-linea")) {
            pintar();
        }
    });

    if (selectConvenio) {
        selectConvenio.addEventListener("change", actualizarTotales);
    }

    if (campoRecibido) {
        campoRecibido.addEventListener("input", actualizarTotales);
    }

    function ajustarBloquesPago() {
        const valor = selectPago ? selectPago.value : "efectivo";

        if (bloqueEfectivo) {
            bloqueEfectivo.classList.toggle(
                "d-none",
                valor !== "efectivo"
            );
        }

        if (bloqueInterno) {
            bloqueInterno.classList.toggle(
                "d-none",
                valor !== "interno"
            );
        }
    }

    if (selectPago) {
        selectPago.addEventListener("change", ajustarBloquesPago);
        ajustarBloquesPago();
    }

    if (formulario) {
        formulario.addEventListener("submit", function (evento) {
            if (carrito.size === 0) {
                evento.preventDefault();
                window.alert("Agrega al menos un producto a la venta.");
                return;
            }

            const tipoMesa = document.querySelector(
<<<<<<< HEAD
                'input[name="tipo"]:checked'
            );

            if (tipoMesa && tipoMesa.value === "mesa" &&
                (!selectMesa || !selectMesa.value)) {
                evento.preventDefault();
                window.alert("Selecciona la mesa del pedido.");
=======
                'input[name="tipo"]:checked, input[name="tipo"][type="hidden"]'
            );

            // Al agregar a un pedido abierto, la mesa ya está definida.
            const agregando = formulario.querySelector('[name="agregar_a"]');

            if (!agregando && tipoMesa && tipoMesa.value === "mesa" &&
                (!selectMesa || !selectMesa.value)) {
                evento.preventDefault();
                window.alert("Escribe o elige la mesa del pedido.");
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
            }
        });
    }

<<<<<<< HEAD
    pintar();
})();
=======
    // Si el servidor rechazó la venta (por ejemplo, la mesa ya no estaba
    // libre), se recupera el carrito para no tener que armarlo de nuevo.
    const datosIniciales = document.getElementById("carrito-inicial");
    if (datosIniciales) {
        try {
            let lineas = JSON.parse(datosIniciales.textContent);
            if (typeof lineas === "string") {
                lineas = JSON.parse(lineas);
            }
            (Array.isArray(lineas) ? lineas : []).forEach(function (linea) {
                const boton = contenedor.querySelector(
                    '.btn-producto[data-id="' + String(linea.id) + '"]'
                );
                if (!boton) {
                    return;
                }
                carrito.set(String(linea.id), {
                    id: String(linea.id),
                    nombre: boton.dataset.nombre,
                    precio: Number(linea.precio) || Number(boton.dataset.precio),
                    tipo: boton.dataset.tipo,
                    cantidad: Math.min(99, Math.max(1, Number(linea.cantidad) || 1)),
                    comentario: linea.comentario || "",
                });
            });
        } catch (error) {
            /* carrito vacío */
        }
    }

    // La barra inferior se mueve al <body>: dentro de la página animada,
    // «position: fixed» quedaría relativo al contenedor y no a la ventana.
    const barraPedido = document.getElementById("barra-pedido");
    if (barraPedido) {
        document.body.appendChild(barraPedido);
    }

    pintar();
})();
>>>>>>> a43aa4377ce1510f3fe21045374ed08047fd832a
