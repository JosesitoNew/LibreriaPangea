// Mejoras pequeñas de la interfaz. El sitio funciona completo sin JavaScript.
(function () {
  "use strict";

  // Pide confirmación antes de acciones que desactivan algo (atributo data-confirmar).
  document.querySelectorAll("button[data-confirmar]").forEach(function (boton) {
    var mensaje = boton.getAttribute("data-confirmar");
    if (!mensaje) return;
    boton.closest("form").addEventListener("submit", function (evento) {
      if (!window.confirm(mensaje)) evento.preventDefault();
    });
  });

  // Oculta los avisos después de 8 segundos, sin quitar los de error.
  document.querySelectorAll(".alerta--exito, .alerta--aviso").forEach(function (aviso) {
    setTimeout(function () { aviso.style.transition = "opacity .4s"; aviso.style.opacity = "0"; }, 8000);
  });

  // Listas largas: un campo de búsqueda (data-filtrar-select="id-del-select") filtra las opciones al escribir.
  function sinTildes(t) { return (t || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase(); }
  document.querySelectorAll("input[data-filtrar-select]").forEach(function (campo) {
    var lista = document.getElementById(campo.getAttribute("data-filtrar-select"));
    if (!lista) return;
    var opciones = Array.prototype.slice.call(lista.options);
    var info = campo.parentNode.querySelector("[data-filtrar-info]");
    function filtrar() {
      var palabras = sinTildes(campo.value).split(/\s+/).filter(Boolean);
      var previo = lista.value;
      var hallados = opciones.filter(function (o) {
        var t = sinTildes(o.textContent);
        return palabras.every(function (p) { return t.indexOf(p) !== -1; });
      });
      lista.textContent = "";
      if (!hallados.length) {
        var vacio = document.createElement("option");
        vacio.value = ""; vacio.textContent = "No hay libros con ese nombre";
        lista.appendChild(vacio);
      } else {
        hallados.forEach(function (o) { lista.appendChild(o); });
        var igual = hallados.filter(function (o) { return o.value === previo; })[0];
        lista.value = igual ? previo : hallados[0].value;
      }
      if (info) info.textContent = hallados.length + " de " + opciones.length + " libros";
    }
    campo.addEventListener("input", filtrar);
    campo.addEventListener("keydown", function (e) { if (e.key === "Enter") e.preventDefault(); });
  });
})();
