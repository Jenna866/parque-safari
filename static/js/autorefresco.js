/*
 * Recarga automática de pantallas de seguimiento (Tickets y Mesas).
 * Así cocina ve los pedidos nuevos y el cajero ve las mesas ocupadas sin
 * tocar nada. No recarga si la pestaña está oculta o si hay un campo en uso.
 * Uso: <script src="autorefresco.js" data-segundos="10"></script>
 */
(function () {
    var script = document.currentScript;
    var segundos = parseInt((script && script.dataset.segundos) || "10", 10);

    function hayCampoEnUso() {
        var activo = document.activeElement;
        if (!activo) return false;
        var tag = activo.tagName;
        return tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT";
    }

    setInterval(function () {
        if (document.visibilityState !== "visible" || hayCampoEnUso()) {
            return;
        }
        window.location.reload();
    }, segundos * 1000);
})();
