// Panel del cajero: buscador de libros + venta actual. Los campos libro_id / cantidad se generan
// al enviar, así que el servidor recibe exactamente el mismo formulario de siempre.
(function () {
  "use strict";
  var datos = document.getElementById("venta-datos");
  if (!datos) return;
  var libros = JSON.parse(datos.textContent);
  var porId = {};
  libros.forEach(function (l) { l.busqueda = limpiar(l.titulo + " " + l.autor); porId[l.id] = l; });
  var carrito = {};   // id -> cantidad

  var $ = function (id) { return document.getElementById(id); };
  var buscar = $("venta-buscar"), resultados = $("venta-resultados"), lineas = $("venta-lineas");
  var vacio = $("venta-vacio"), campos = $("venta-campos"), confirmar = $("venta-confirmar");

  function limpiar(t) {
    return (t || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
  }
  function bs(n) { return n === null ? "Consultar precio" : "Bs. " + n.toFixed(2); }
  function el(tag, clase, texto) {
    var e = document.createElement(tag);
    if (clase) e.className = clase;
    if (texto !== undefined) e.textContent = texto;
    return e;
  }

  function anadir(id, cantidad) {
    var libro = porId[id];
    if (libro.stock <= 0 || libro.precio === null) return;
    var nueva = Math.min((carrito[id] || 0) + (cantidad || 1), libro.stock);
    carrito[id] = nueva;
    pintar();
  }
  function fijar(id, valor) {
    var n = parseInt(valor, 10);
    if (isNaN(n) || n < 1) n = 1;
    carrito[id] = Math.min(n, porId[id].stock);
    pintar();
  }
  function quitar(id) { delete carrito[id]; pintar(); }

  function pintarResultados() {
    var palabras = limpiar(buscar.value).split(/\s+/).filter(Boolean);
    resultados.textContent = "";
    if (buscar.value.trim().length < 2) {
      resultados.appendChild(el("li", "ayuda", "Escriba al menos 2 letras del título o del autor."));
      return;
    }
    var hallados = libros.filter(function (l) {
      return palabras.every(function (p) { return l.busqueda.indexOf(p) !== -1; });
    });
    if (!hallados.length) {
      resultados.appendChild(el("li", "ayuda", "No hay libros con ese nombre."));
      return;
    }
    hallados.slice(0, 8).forEach(function (l) {
      var li = el("li");
      var info = el("div");
      info.appendChild(el("div", "venta__nombre", l.titulo));
      info.appendChild(el("div", "venta__meta", (l.autor ? l.autor + " · " : "") + bs(l.precio) + " · stock " + l.stock));
      var boton = el("button", "boton boton--rojo boton--pequeno", "Añadir");
      boton.type = "button";
      if (l.stock <= 0) { boton.disabled = true; boton.textContent = "Agotado"; }
      else if (l.precio === null) { boton.disabled = true; boton.textContent = "Sin precio"; }
      else if ((carrito[l.id] || 0) >= l.stock) { boton.disabled = true; boton.textContent = "Máximo"; }
      boton.addEventListener("click", function () { anadir(l.id, 1); });
      li.appendChild(info); li.appendChild(boton);
      resultados.appendChild(li);
    });
    if (hallados.length > 8) resultados.appendChild(el("li", "ayuda", "Hay más resultados: escriba más letras para afinar."));
  }

  function pintar() {
    lineas.textContent = ""; campos.textContent = "";
    var total = 0, cantidad = 0, ids = Object.keys(carrito);
    ids.forEach(function (id) {
      var libro = porId[id], n = carrito[id], sub = libro.precio * n;
      total += sub; cantidad += n;
      var li = el("li");
      li.appendChild(el("div", "venta__nombre", libro.titulo));
      var quitarBtn = el("button", "venta__quitar", "×");
      quitarBtn.type = "button"; quitarBtn.setAttribute("aria-label", "Quitar " + libro.titulo);
      quitarBtn.addEventListener("click", function () { quitar(id); });
      li.appendChild(quitarBtn);

      var cant = el("div", "venta__cantidad");
      var menos = el("button", null, "−"); menos.type = "button"; menos.setAttribute("aria-label", "Una menos");
      var mas = el("button", null, "+"); mas.type = "button"; mas.setAttribute("aria-label", "Una más");
      var campo = el("input"); campo.type = "number"; campo.min = 1; campo.max = libro.stock; campo.value = n;
      campo.setAttribute("aria-label", "Cantidad de " + libro.titulo);
      menos.addEventListener("click", function () { n <= 1 ? quitar(id) : fijar(id, n - 1); });
      mas.addEventListener("click", function () { fijar(id, n + 1); });
      campo.addEventListener("change", function () { fijar(id, campo.value); });
      cant.appendChild(menos); cant.appendChild(campo); cant.appendChild(mas);
      cant.appendChild(el("span", "venta__meta", "× " + bs(libro.precio) + (n >= libro.stock ? " · máx. stock" : "")));
      li.appendChild(cant);
      li.appendChild(el("div", "venta__subtotal", bs(sub)));
      lineas.appendChild(li);

      [["libro_id", id], ["cantidad", n]].forEach(function (par) {
        var h = el("input"); h.type = "hidden"; h.name = par[0]; h.value = par[1]; campos.appendChild(h);
      });
    });
    vacio.hidden = ids.length > 0;
    confirmar.disabled = ids.length === 0;
    $("venta-cantidad").textContent = cantidad;
    $("venta-total").textContent = bs(total);
    pintarResultados();
  }

  buscar.addEventListener("input", pintarResultados);
  buscar.addEventListener("keydown", function (e) {
    if (e.key !== "Enter") return;
    e.preventDefault();
    var primero = resultados.querySelector("button:not([disabled])");
    if (primero) primero.click();
  });
  $("venta-vaciar").addEventListener("click", function () { carrito = {}; pintar(); });
  pintar();
})();
