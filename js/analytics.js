/* Google Analytics 4 + Google Ads + Píxel de Meta · Veloce */
window.dataLayer = window.dataLayer || [];
function gtag(){dataLayer.push(arguments);}
gtag('js', new Date());
/* Tráfico interno: abrir la web una vez con ?interno=1 marca ese celular/computador
   como del equipo Veloce (no cuenta en los reportes). ?interno=0 lo desmarca. */
var interno = false;
try {
  var q = location.search;
  if (/[?&]interno=1/.test(q)) localStorage.setItem('veloce_interno', '1');
  if (/[?&]interno=0/.test(q)) localStorage.removeItem('veloce_interno');
  interno = localStorage.getItem('veloce_interno') === '1';
} catch (e) {}
gtag('config', 'G-BCTKZM82SJ', interno ? { traffic_type: 'internal' } : {});
gtag('config', 'AW-11029871865'); /* Google Ads */

/* Píxel de Meta (VELOCE - Píxel de Meta). No se carga en los equipos marcados como internos.
   autoConfig en false: solo se envían los eventos de este archivo, sin leer botones ni formularios. */
if (!interno) {
  !function(f,b,e,v,n,t,s){if(f.fbq)return;n=f.fbq=function(){n.callMethod?
  n.callMethod.apply(n,arguments):n.queue.push(arguments)};if(!f._fbq)f._fbq=n;
  n.push=n;n.loaded=!0;n.version='2.0';n.queue=[];t=b.createElement(e);t.async=!0;
  t.src=v;s=b.getElementsByTagName(e)[0];s.parentNode.insertBefore(t,s)}(window,
  document,'script','https://connect.facebook.net/en_US/fbevents.js');
  fbq('set', 'autoConfig', false, '3356781577918789');
  fbq('init', '3356781577918789');
  fbq('track', 'PageView');
}
function metaEvento(nombre, datos) {
  try { if (window.fbq) fbq('track', nombre, datos); } catch (e) {}
}
/* Página de producto: avisa a Meta qué producto se vio y su precio */
document.addEventListener('DOMContentLoaded', function () {
  if (location.pathname.indexOf('/producto/') !== 0) return;
  var h = document.querySelector('.pp h1') || document.querySelector('h1');
  if (!h) return;
  var datos = { content_name: h.textContent.replace(/\s+/g, ' ').trim(), content_type: 'product' };
  try {
    var ld = [].concat(JSON.parse(document.querySelector('script[type="application/ld+json"]').textContent));
    var pr = ld.filter(function (x) { return x['@type'] === 'Product'; })[0];
    if (pr) {
      datos.content_name = pr.name;
      if (pr.category) datos.content_category = pr.category;
      var valor = Number(pr.offers && (pr.offers.price || pr.offers.lowPrice));
      if (valor > 0) { datos.value = valor; datos.currency = 'COP'; }
    }
  } catch (e) {}
  metaEvento('ViewContent', datos);
});

/* Mide cada clic a WhatsApp con el producto o la sección de donde viene */
document.addEventListener('click', function (e) {
  var a = e.target.closest && e.target.closest('a[href*="wa.me"]');
  if (a) {
    var card = a.closest('.prod, .dcard'), modal = a.closest('.m-box, .pp'), slide = a.closest('.slide'), feature = a.closest('.feature');
    var producto = '', marca = '', origen = '';
    if (card) {
      marca = (card.querySelector('.prod-brand') || {}).textContent || '';
      producto = (card.querySelector('.prod-name') || {}).textContent || '';
      origen = a.closest('#navidad') ? 'navidad' : 'tarjeta_producto';
    } else if (modal) {
      marca = ((modal.querySelector('.prod-brand') || {}).textContent || '').split('·')[0];
      producto = (modal.querySelector('h1, h3') || {}).textContent || '';
      origen = 'detalle_producto';
    } else if (slide) {
      origen = 'banner_' + (((slide.querySelector('.slide-tag') || {}).textContent || 'principal').split('·')[0].trim().toLowerCase());
    } else if (feature) {
      origen = 'servicio_' + (((feature.querySelector('h3') || {}).textContent || '').replace(/\s+/g, ' ').trim().toLowerCase());
    } else if (a.classList.contains('wa')) {
      origen = 'boton_flotante';
    } else {
      origen = 'otro';
    }
    if (!producto && location.pathname.indexOf('/producto/') === 0) { var h = document.querySelector('h1'); producto = h ? h.textContent.trim() : ''; if (origen === 'otro') origen = 'pagina_producto'; }
    gtag('event', 'generate_lead', {
      metodo: 'whatsapp',
      producto: (marca + ' ' + producto).trim() || '(sin producto)',
      marca: marca.trim() || '(sin marca)',
      origen: origen,
      pagina: location.pathname
    });
    metaEvento('Contact', {
      content_name: (producto.trim().indexOf(marca.trim()) === 0 ? producto : marca + ' ' + producto).replace(/\s+/g, ' ').trim() || '(sin producto)',
      content_category: origen
    });
    return;
  }
  /* Clics a Llamar y a Cómo llegar (Google Maps / Waze) */
  var t = e.target.closest && e.target.closest('a[href^="tel:"], a[href*="google.com/maps"], a[href*="maps.app"], a[href*="waze.com"]');
  if (t) {
    var esTel = t.getAttribute('href').indexOf('tel:') === 0;
    var pr = t.closest('.prod, .m-box, .pp');
    var nom = pr ? ((((pr.querySelector('.prod-brand') || {}).textContent || '').split('·')[0] + ' ' + ((pr.querySelector('.prod-name, h1, h3') || {}).textContent || '')).trim()) : '';
    gtag('event', esTel ? 'llamar' : 'como_llegar', {
      metodo: esTel ? 'llamada' : 'mapa',
      producto: nom || (document.querySelector('.pp h1') ? document.querySelector('.pp h1').textContent.trim() : '(sin producto)'),
      pagina: location.pathname
    });
    if (esTel) gtag('event', 'generate_lead', { metodo: 'llamada', pagina: location.pathname });
    return;
  }
  var det = e.target.closest && e.target.closest('.prod-more');
  if (det) {
    var c = det.closest('.prod');
    if (c) gtag('event', 'select_item', {
      item_name: (((c.querySelector('.prod-brand') || {}).textContent || '') + ' ' + ((c.querySelector('.prod-name') || {}).textContent || '')).trim()
    });
  }
});
