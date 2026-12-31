/* Juegos artificiales de la portada "Feliz 2027".
   Suben, explotan y caen. Solo corren mientras esa portada está a la vista;
   el 4 de enero la portada desaparece (js/promo.js) y esto no hace nada.
   Quien pide menos movimiento en su equipo no los ve. */
(function () {
  function iniciar() {
    var slide = document.querySelector(".slide-anio");
    if (!slide || window.VELOCE_ANIO === "fin") return;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    var media = slide.querySelector(".slide-media");
    var cv = document.createElement("canvas");
    cv.className = "fuegos";
    cv.setAttribute("aria-hidden", "true");
    media.insertAdjacentElement("afterend", cv);
    var c = cv.getContext("2d");
    if (!c) return;

    var W = 0, H = 0, M = null, chico = false;
    var cohetes = [], chispas = [], destellos = [];
    var cuadro = 0, antes = 0, proximo = 0, turno = 0, enPantalla = true;

    // Dorado, blanco y los colores de la bandera de Veloce.
    var COLORES = ["255,205,96", "255,255,255", "255,72,84", "64,224,130", "255,205,96", "120,190,255"];
    // Dónde explota cada uno (fracción de la foto), para que no caigan juntos.
    var SITIOS = [[0.62, 0.2], [0.3, 0.3], [0.84, 0.34], [0.48, 0.14], [0.74, 0.16], [0.24, 0.17], [0.56, 0.36]];

    var brillos = {};
    function brillo(color) {
      if (brillos[color]) return brillos[color];
      var s = document.createElement("canvas"); s.width = s.height = 64;
      var g = s.getContext("2d"), r = g.createRadialGradient(32, 32, 0, 32, 32, 32);
      r.addColorStop(0, "rgba(255,255,255,1)");
      r.addColorStop(0.18, "rgba(" + color + ",.85)");
      r.addColorStop(0.5, "rgba(" + color + ",.22)");
      r.addColorStop(1, "rgba(" + color + ",0)");
      g.fillStyle = r; g.fillRect(0, 0, 64, 64);
      return (brillos[color] = s);
    }

    function medir() {
      var a = slide.getBoundingClientRect(), b = media.getBoundingClientRect();
      if (!a.width || !a.height) return;
      var d = Math.min(window.devicePixelRatio || 1, 1.75);
      W = a.width; H = a.height; chico = W < 900;
      M = { x: b.left - a.left, y: b.top - a.top, w: b.width, h: b.height };
      cv.width = Math.round(W * d); cv.height = Math.round(H * d);
      c.setTransform(d, 0, 0, d, 0, 0);
    }

    function lanzar() {
      var s = SITIOS[turno % SITIOS.length], color = COLORES[turno % COLORES.length];
      turno++;
      var x = M.x + M.w * (s[0] + (Math.random() - 0.5) * 0.08);
      var y = M.y + M.h * (s[1] + (chico ? 0.1 : 0.04) + (Math.random() - 0.5) * 0.05);
      var y0 = M.y + M.h * (chico ? 0.66 : 0.74);
      cohetes.push({
        x0: x + (Math.random() - 0.5) * M.w * 0.1, y0: y0, x1: x, y1: y,
        t: 0, dura: 0.85 + Math.random() * 0.2, color: color, tipo: turno % 3
      });
    }

    function explotar(k) {
      var R = Math.min(M.w * (chico ? 0.3 : 0.29), M.h * (chico ? 0.42 : 0.4)) * (0.85 + Math.random() * 0.3);
      var n = chico ? 68 : 120;
      destellos.push({ x: k.x1, y: k.y1, r: R * 0.95, t: 0, dura: 0.45, color: k.color });
      var otro = k.tipo === 1 ? "255,255,255" : k.color;
      for (var j = 0; j < n; j++) {
        var ang = (j / n) * Math.PI * 2 + Math.random() * 0.12;
        // tipo 2: aro doble. Los demás: esfera llena.
        var f = k.tipo === 2 ? (j % 2 ? 1 : 0.55) : Math.sqrt(0.08 + 0.92 * Math.random());
        var v = R * 2.5 * f;
        chispas.push({
          x: k.x1, y: k.y1, vx: Math.cos(ang) * v, vy: Math.sin(ang) * v,
          t: 0, dura: (k.tipo === 0 ? 1.9 : 1.45) * (0.75 + Math.random() * 0.4),
          peso: (k.tipo === 0 ? 0.62 : 0.4) * R, color: j % 3 ? k.color : otro,
          g: chico ? 1.5 : 2, titila: Math.random() * 6.28
        });
      }
    }

    function pintar(ahora) {
      cuadro = requestAnimationFrame(pintar);
      var dt = Math.min((ahora - antes) / 1000, 0.05); antes = ahora;
      if (!M) { medir(); if (!M) return; }
      c.clearRect(0, 0, W, H);
      c.globalCompositeOperation = "lighter";
      c.lineCap = "round";

      if (ahora > proximo) {
        lanzar();
        if (turno % 4 === 0) lanzar(); // de vez en cuando suben dos
        proximo = ahora + (chico ? 760 : 620) + Math.random() * 420;
      }

      for (var i = cohetes.length - 1; i >= 0; i--) {
        var k = cohetes[i]; k.t += dt;
        var p = Math.min(k.t / k.dura, 1), e = 1 - Math.pow(1 - p, 2.1);
        var q = Math.max(0, p - 0.13), e0 = 1 - Math.pow(1 - q, 2.1);
        var x = k.x0 + (k.x1 - k.x0) * e, y = k.y0 + (k.y1 - k.y0) * e;
        var xa = k.x0 + (k.x1 - k.x0) * e0, ya = k.y0 + (k.y1 - k.y0) * e0;
        var gr = c.createLinearGradient(xa, ya, x, y);
        gr.addColorStop(0, "rgba(255,214,130,0)"); gr.addColorStop(1, "rgba(255,236,190,.95)");
        c.globalAlpha = 1; c.strokeStyle = gr; c.lineWidth = chico ? 2 : 2.6;
        c.beginPath(); c.moveTo(xa, ya); c.lineTo(x, y); c.stroke();
        c.drawImage(brillo("255,214,130"), x - 9, y - 9, 18, 18);
        if (p >= 1) { cohetes.splice(i, 1); explotar(k); }
      }

      for (i = destellos.length - 1; i >= 0; i--) {
        var d = destellos[i]; d.t += dt;
        var a = 1 - d.t / d.dura;
        if (a <= 0) { destellos.splice(i, 1); continue; }
        c.globalAlpha = a * a * 0.55;
        c.drawImage(brillo(d.color), d.x - d.r, d.y - d.r, d.r * 2, d.r * 2);
      }

      var freno = Math.exp(-2.5 * dt);
      for (i = chispas.length - 1; i >= 0; i--) {
        var s = chispas[i]; s.t += dt;
        var vida = 1 - s.t / s.dura;
        if (vida <= 0) { chispas[i] = chispas[chispas.length - 1]; chispas.pop(); continue; }
        s.vx *= freno; s.vy = s.vy * freno + s.peso * dt;
        s.x += s.vx * dt; s.y += s.vy * dt;
        var al = Math.min(1, vida * 1.6);
        if (vida < 0.45) al *= 0.65 + 0.35 * Math.sin(s.t * 22 + s.titila);
        c.globalAlpha = al * 0.9;
        c.strokeStyle = "rgb(" + s.color + ")"; c.lineWidth = s.g * (0.5 + vida * 0.5);
        c.beginPath(); c.moveTo(s.x - s.vx * 0.12, s.y - s.vy * 0.12); c.lineTo(s.x, s.y); c.stroke();
        var t = s.g * 4.2;
        c.drawImage(brillo(s.color), s.x - t / 2, s.y - t / 2, t, t);
      }
      c.globalAlpha = 1;
    }

    function andar() {
      if (cuadro || document.hidden || !enPantalla || !slide.classList.contains("on")) return;
      medir(); antes = performance.now(); proximo = antes + 150;
      cuadro = requestAnimationFrame(pintar);
    }
    function parar() {
      cancelAnimationFrame(cuadro); cuadro = 0;
      cohetes = []; chispas = []; destellos = [];
      c.clearRect(0, 0, W, H);
    }
    function revisar() {
      if (slide.classList.contains("on") && !document.hidden && enPantalla) andar();
      // Al pasar de foto se deja terminar el desvanecido antes de apagar.
      else setTimeout(function () {
        if (!slide.classList.contains("on") || document.hidden || !enPantalla) parar();
      }, 800);
    }
    new MutationObserver(revisar).observe(slide, { attributes: true, attributeFilter: ["class"] });
    document.addEventListener("visibilitychange", revisar);
    window.addEventListener("resize", function () { if (cuadro) medir(); });
    if ("IntersectionObserver" in window) {
      new IntersectionObserver(function (v) { enPantalla = v[v.length - 1].isIntersecting; revisar(); },
        { threshold: 0.1 }).observe(slide);
    }
    andar();
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", iniciar);
  else iniciar();
})();
