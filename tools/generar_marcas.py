"""Genera las páginas por marca (Colnago, Pinarello, Kask, KOO, Sidi) con los productos de index.html.
Uso (desde la carpeta del sitio): python3 tools/generar_marcas.py
Vuelve a correrlo cada vez que agregues o cambies productos en index.html.
"""
import json, re, subprocess, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from generar_paginas import HEADER, FOOTER, WA_FLOAT, FONTS, NEGOCIO, SITE, wa

productos = json.loads(subprocess.check_output(["node", "tools/productos.js", "index.html"]))

import unicodedata
def slug_prod(p):
    """Mismo slug que usa index.html: marca + nombre, sin tildes, en minúsculas y con guiones."""
    t = unicodedata.normalize("NFD", f'{p["marca"]} {p["nombre"]}')
    t = "".join(c for c in t if not unicodedata.combining(c)).lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")

def url_prod(p):
    return f"/producto/{slug_prod(p)}"

def valor(precio):
    d = re.sub(r"\D", "", precio or "")
    return int(d) if d else None

def tarjeta(p):
    nombre = f'{p["marca"]} {p["nombre"]}'
    foto = p.get("foto", "")
    badges = '<span class="prod-cat">%s</span>' % p["cat"]
    if p.get("outlet"): badges += '<span class="prod-oferta">Outlet</span>'
    elif p.get("antes"): badges += '<span class="prod-oferta">Oferta</span>'
    if p.get("test"): badges += '<span class="prod-test">Test ride</span>'
    if p.get("fit"): badges += '<span class="prod-fit">+ Bike fit gratis</span>'
    if p.get("ref"): badges += '<span class="prod-ref">*Imagen de referencia</span>'
    precio = p.get("precio") or ""
    precio_html = (f'<s>{p["antes"]}</s> ' if p.get("antes") else "") + (precio or "Precio según configuración")
    colores = (f'<p class="prod-res">{len(p["variantes"])} colores disponibles</p>' if len(p["variantes"]) > 1 else f'<p class="prod-res">Color {p["variantes"][0]["color"].lower()}</p>') if p.get("variantes") else ""
    tallas = (f'<p class="prod-res">Tallas {p["tallas"][0]} a {p["tallas"][-1]}</p>' if len(p["tallas"]) > 1 else '<p class="prod-res">Talla única</p>') if p.get("tallas") else ""
    msg = p.get("wa") or (f"Hola Veloce, me interesa: {nombre}" + (f" ({precio})" if precio else ". ¿Qué configuraciones tienen?"))
    test = (f'<a class="btn btn-test" href="{wa(f"Hola Veloce, quiero agendar un test ride de la {nombre}. ¿Qué días tienen disponibles?")}">Agendar test ride</a>'
            if p.get("test") else "")
    bf = f' data-bf="{p["bf"]}" data-normal="{p.get("antes") or p.get("precio")}"{" data-bf-sigue" if p.get("bfSigue") else ""}' if p.get("bf") else ""
    return f"""<article class="prod">
      <a class="prod-img" href="{url_prod(p)}" aria-label="Ver {nombre}"><img src="/{foto}" alt="{nombre} en Veloce Medellín" loading="lazy">{badges}{AGO_B if p.get("agotado") else ""}</a>
      <div class="prod-body">
        <div class="prod-brand">{p["marca"]}</div>
        <h3 class="prod-name"><a href="{url_prod(p)}">{p["nombre"]}</a></h3>
        {f'<p class="prod-res">{p["resumen"]}</p>' if p.get("resumen") else ""}{colores}{tallas}
        <div class="prod-price {'' if precio else 'consultar'}"{bf}>{precio_html}</div>{AGO if p.get("agotado") else ""}
        <a class="prod-more" href="{url_prod(p)}">Ver detalles</a>
        <a class="btn btn-solid" href="{wa(msg)}">{'Avísame cuando llegue' if p.get("agotado") else 'Comprar por WhatsApp' if precio else 'Cotizar por WhatsApp'}</a>
        {test}
      </div></article>"""

AGO = '<div class="prod-agotado-txt">Agotado por ahora · te avisamos cuando llegue</div>'
AGO_B = '<span class="prod-agotado">Agotado</span>'

def ld_producto(p, url):
    lo, hi = valor(p.get("precio")), valor(p.get("hasta"))
    desde = (p.get("precio") or "").lower().startswith("desde")
    extra = {"hasMerchantReturnPolicy": {"@type": "MerchantReturnPolicy", "applicableCountry": "CO",
        "returnPolicyCategory": "https://schema.org/MerchantReturnFiniteReturnWindow", "merchantReturnDays": 10,
        "returnMethod": ["https://schema.org/ReturnInStore", "https://schema.org/ReturnByMail"],
        "returnFees": "https://schema.org/ReturnFeesCustomerResponsibility",
        "merchantReturnLink": f"{SITE}/envios-y-devoluciones"}}
    if lo and lo >= 399000:
        extra["shippingDetails"] = {"@type": "OfferShippingDetails",
            "shippingRate": {"@type": "MonetaryAmount", "value": 0, "currency": "COP"},
            "shippingDestination": {"@type": "DefinedRegion", "addressCountry": "CO"},
            "deliveryTime": {"@type": "ShippingDeliveryTime",
                "handlingTime": {"@type": "QuantitativeValue", "minValue": 0, "maxValue": 1, "unitCode": "DAY"},
                "transitTime": {"@type": "QuantitativeValue", "minValue": 2, "maxValue": 6, "unitCode": "DAY"}}}
    if desde and hi:
        offers = {"@type": "AggregateOffer", "lowPrice": lo, "highPrice": hi, "offerCount": len(p.get("variantes") or [1]),
                  "priceCurrency": "COP", "availability": "https://schema.org/OutOfStock" if p.get("agotado") else "https://schema.org/InStock"}
    else:
        offers = {"@type": "Offer", "price": lo, "priceCurrency": "COP", "availability": "https://schema.org/OutOfStock" if p.get("agotado") else "https://schema.org/InStock",
                  "itemCondition": "https://schema.org/NewCondition", "url": url,
                  "seller": {"@type": "BicycleStore", "name": "Veloce"}}
    offers.update(extra)
    return {"@type": "Product", "name": f'{p["marca"]} {p["nombre"]}', "brand": {"@type": "Brand", "name": p["marca"]},
            "category": p["cat"], "image": f'{SITE}/{p.get("foto","")}', "description": p.get("resumen") or p.get("desc", ""),
            "url": url, "offers": offers}

def detalle_modelos(m, prods):
    """Un bloque de texto por modelo, con sus datos clave y enlace a su página."""
    if not prods: return ""
    out = [f'      <h2>{m["titulo_det"]}</h2>']
    for p in prods:
        precio = p.get("precio") or ""
        linea = (f'<b>{precio}</b>' + (f' (antes {p["antes"]})' if p.get("antes") else "")) if precio else "Precio según la configuración que elijas"
        datos = "".join(f"<li>{x}</li>" for x in (p.get("specs") or [])[:3])
        extras = []
        if p.get("variantes"): extras.append(f'{len(p["variantes"])} colores')
        if p.get("tallas"): extras.append(f'tallas {p["tallas"][0]} a {p["tallas"][-1]}')
        if p.get("test"): extras.append("disponible para test ride")
        if p.get("fit"): extras.append("incluye bike fit Retül gratis")
        extra = (" · " + ", ".join(extras)) if extras else ""
        out.append(f"""      <h3><a href="{url_prod(p)}">{p["marca"]} {p["nombre"]}</a></h3>
      <p>{p.get("resumen","")} {linea}{extra}.</p>
      <ul>{datos}</ul>
      <p><a href="{url_prod(p)}">Ver fotos, características y disponibilidad: {p["marca"]} {p["nombre"]} →</a></p>""")
    return "\n".join(out)

def faqs_precio(prods):
    out = []
    for p in prods:
        if not valor(p.get("precio")): continue
        r = f'{p["marca"]} {p["nombre"]}: {p["precio"]}' + (f' (antes {p["antes"]})' if p.get("antes") else "") + " en Veloce, Medellín."
        if (valor(p["precio"]) or 0) >= 399000: r += " Envío gratis a toda Colombia."
        out.append((f'¿Cuánto cuesta {p["marca"]} {p["nombre"]} en Colombia?', r))
    return out

def pagina(m):
    prods = [p for p in productos if (p.get(m["filtro"]) if m.get("filtro") else (p["marca"] == m["marca"] or p["marca"] in m.get("extra_marcas", [])))]
    m = dict(m, faqs=list(m["faqs"]) + faqs_precio(prods))
    ETQ = {"Ruta": "Ruta", "Gravel": "Gravel", "MTB": "Montaña", "E-MTB": "Eléctricas", "E-Ruta": "Eléctricas", "Infantil": "Infantiles",
           "Casco": "Cascos", "Casco aero": "Cascos aero", "Ciclocomputador": "Ciclocomputadores", "Sensor VC": "Sensores", "Sensor": "Sensores",
           "Simulador": "Simuladores", "Smart bike": "Simuladores", "Marco simulador": "Simuladores", "Potenciómetro": "Potenciómetros"}
    ORDEN = ["Ruta", "Gravel", "Montaña", "Eléctricas", "Infantiles", "Cascos", "Cascos aero", "Zapatillas de ruta", "Zapatillas de montaña"]
    def gk(p):
        if p["cat"] == "Zapatillas":
            return "Zapatillas de montaña" if p["nombre"].upper().startswith("MTB") else "Zapatillas de ruta"
        return ETQ.get(p["cat"], p["cat"])
    orden_orig = []
    for p in prods:
        k = gk(p)
        if k not in orden_orig: orden_orig.append(k)
    prods = sorted(prods, key=lambda p: (valor(p.get("precio")) is None, valor(p.get("precio")) or 0))
    grupos = {k: [] for k in orden_orig}
    for p in prods:
        grupos.setdefault(gk(p), []).append(p)
    if len(grupos) > 1:
        claves = [k for k in ORDEN if k in grupos] + [k for k in grupos if k not in ORDEN]
        grid_html = "".join(f'<h3 class="grupo-tit">{k}</h3><div class="prod-grid">{"".join(tarjeta(p) for p in grupos[k])}</div>' for k in claves)
    else:
        grid_html = f'<div class="prod-grid">{"".join(tarjeta(p) for p in prods)}</div>'
    if prods:
        bloque_prod = f"""<div class="sec-head"><div><div class="tri"><i></i><i></i><i></i></div><h2 class="display">{m["titulo_prod"]}</h2></div>
      <p>Precios en pesos colombianos. Escríbenos por WhatsApp para confirmar disponibilidad, tallas y colores.</p></div>
    {grid_html}"""
    else:
        bloque_prod = f"""<div class="sec-head"><div><div class="tri"><i></i><i></i><i></i></div><h2 class="display">{m["titulo_prod"]}</h2></div></div>
    <div class="side-card" style="position:static;max-width:640px"><h3>Cotiza tu {m["marca"]}</h3><p>{m["sin_prod"]}</p>
      <a class="btn btn-solid" href="{wa(m['cta_msg'])}">Cotizar por WhatsApp</a></div>"""
    faq_html = "".join(f"<details><summary>{q}</summary><p>{a}</p></details>" for q, a in m["faqs"])
    ld = [{"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
              {"@type": "ListItem", "position": 1, "name": "Inicio", "item": SITE + "/"},
              {"@type": "ListItem", "position": 2, "name": m["miga"], "item": f'{SITE}/{m["slug"]}'}]},
          {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
              {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": re.sub("<[^>]+>", "", a)}} for q, a in m["faqs"]]}]
    con_precio = [p for p in prods if valor(p.get("precio"))]
    if con_precio:
        ld.append({"@context": "https://schema.org", "@type": "ItemList", "name": m["miga"],
                   "itemListElement": [{"@type": "ListItem", "position": k + 1, "item": ld_producto(p, SITE + url_prod(p))} for k, p in enumerate(con_precio)]})
    hero = "" if m.get("sin_foto") else f'<img class="ph-img" src="/{m["og"]}" alt="{m["miga"]} en Veloce, Medellín" style="object-fit:contain;object-position:center;background:#fff">'
    otras = "".join(f'<a href="/{o["slug"]}"><b>{o["miga"]}</b><span>{o["corto"]}</span></a>' for o in MARCAS if o["slug"] != m["slug"])
    return f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">

<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{m["title"]}</title>
<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="icon" type="image/png" sizes="32x32" href="/img/favicon-32.png">
<link rel="apple-touch-icon" href="/img/apple-touch-icon.png">
<script async src="https://www.googletagmanager.com/gtag/js?id=G-BCTKZM82SJ"></script>
<script src="/js/analytics.js"></script>
<script src="/js/promo.js"></script>
<meta name="description" content="{m["desc"]}">
<link rel="canonical" href="{SITE}/{m["slug"]}">
<meta property="og:type" content="website">
<meta property="og:title" content="{m["title"]}">
<meta property="og:description" content="{m["desc"]}">
<meta property="og:url" content="{SITE}/{m["slug"]}">
<meta property="og:image" content="{SITE}/{m["og"]}">
<meta property="og:locale" content="es_CO">
{FONTS}
<link rel="stylesheet" href="/css/estilos.css">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
</head>
<body>
{HEADER}

<section class="page-hero">{hero}
  <div class="wrap">
    <div class="crumbs"><a href="/">Inicio</a> / {'' if m.get("filtro") else '<a href="/#marcas">Marcas</a> / '}{m["miga"]}</div>
    <div class="tri on-dark"><i></i><i></i><i></i></div>
    <h1 class="display">{m["h1"]}</h1>
    <p>{m["intro"]}</p>
    <div class="hero-ctas"><a class="btn btn-light" href="{wa(m['cta_msg'])}">{m["cta"]}</a><a class="btn btn-ghost" href="#modelos">Ver modelos y precios</a></div>
  </div>
</section>

<section id="modelos">
  <div class="wrap">
    {bloque_prod}
  </div>
</section>

<section style="padding-top:0">
  <div class="wrap page-grid">
    <article class="prose">
{m["cuerpo"]}
{detalle_modelos(m, prods)}
      <h2>¿Por qué comprar en Veloce?</h2>
      <ul>
{m["porque"]}
        <li><b>Asesoría de ciclistas:</b> te ayudamos a elegir según cómo y dónde montas.</li>
        <li><b>Taller propio</b> en la misma tienda para el armado, ajustes y mantenimiento.</li>
        <li><b>Tienda física en El Poblado</b>, en el Mall Campestre Drive Inn: ven a ver y probar antes de comprar.</li>
        <li><b>Paga como prefieras:</b> efectivo, transferencia y tarjetas de crédito o débito.</li>
        <li><b>Envío gratis a toda Colombia</b> en compras desde $399.000. <a href="/envios-y-devoluciones">Ver envíos y devoluciones</a>.</li>
      </ul>
      <h2>Preguntas frecuentes</h2>
      <div class="faq">{faq_html}</div>
    </article>
    <aside class="side-card">
      <h3>{m["cta"]}</h3>
      <p>Te respondemos por WhatsApp con disponibilidad y precio.</p>
      <p><b>Dirección:</b> Calle 16A Sur #32B-38, Local 101, Mall Campestre Drive Inn, El Poblado, Medellín.</p>
      <p><b>Tienda:</b> lunes a viernes 10:00 AM – 7:00 PM · sábados 11:00 AM – 5:00 PM.</p>
      <a class="btn btn-solid" href="{wa(m['cta_msg'])}">{m["cta"]} · WhatsApp</a>
      <a class="btn btn-outline" href="https://www.google.com/maps/search/?api=1&query=Veloce+Mall+Campestre+Drive+Inn+Calle+16A+Sur+32B-38+Medell%C3%ADn">Abrir en Google Maps</a>
    </aside>
  </div>
</section>

<section style="padding-top:0">
  <div class="wrap">
    <div class="sec-head"><div><div class="tri"><i></i><i></i><i></i></div><h2 class="display">Más marcas en Veloce.</h2></div></div>
    <div class="more-links">{otras}</div>
  </div>
</section>

{FOOTER}
{WA_FLOAT}
<script>
  document.querySelectorAll('#menu a').forEach(a=>a.addEventListener('click',()=>document.getElementById('menu').classList.remove('open')));
</script>
</body>
</html>
"""

FIT_BICI = '        <li><b>Bike fit Retül gratis</b> con tu bicicleta de más de $8.000.000: tu bici nueva queda ajustada a tu cuerpo desde el primer día. <a href="/bike-fit-retul-medellin">Ver cómo funciona</a>.</li>'
FIT_EQUIPO = '        <li><b>Pruébatelo en la tienda:</b> ven y elige la talla correcta antes de comprar.</li>'

MARCAS = [
  dict(slug="colnago-medellin", marca="Colnago", miga="Colnago", corto="Bicicletas de ruta italianas.",
       title="Bicicletas Colnago en Medellín · V5Rs, Y1Rs y V3 | Veloce",
       desc="Bicicletas de ruta Colnago en Medellín: V5Rs, Y1Rs y V3 con precios en pesos. Bike fit Retül gratis con tu bici. Tienda en El Poblado. Cotiza por WhatsApp.",
       h1="Bicicletas Colnago<br>en Medellín.", og="img/productos/v5rs-3.jpg",
       intro="La marca italiana con la que Tadej Pogačar ha ganado el Tour de Francia. Ven a conocer la V5Rs, la Y1Rs y la V3 en nuestra tienda de El Poblado.",
       cta="Cotizar mi Colnago", cta_msg="Hola Veloce, quiero cotizar una bicicleta Colnago",
       titulo_prod="Modelos Colnago.", titulo_det="Las Colnago que tenemos, una por una",
       cuerpo="""      <h2>Colnago: el ciclismo a la italiana</h2>
      <p>Colnago nació en 1954 en Cambiago, cerca de Milán, de la mano de Ernesto Colnago. Desde entonces sus bicicletas han ganado Grandes Vueltas, clásicas y campeonatos del mundo, y hoy son la bici de Tadej Pogačar y del UAE Team Emirates.</p>
      <h3>¿Qué Colnago es para ti?</h3>
      <ul>
        <li><b>V5Rs:</b> la Colnago de competencia más liviana, para quien quiere lo máximo en montaña y en carrera.</li>
        <li><b>Y1Rs:</b> la aero de Colnago, hecha para ir rápido en el plano y en los finales.</li>
        <li><b>V3:</b> una Colnago de carbono para entrenar y hacer gran fondos, con un precio más accesible.</li>
      </ul>
      <p>Si no sabes cuál te conviene, escríbenos o ven a la tienda: te asesoramos según cómo montas, y con el bike fit Retül elegimos la talla exacta.</p>
      <h3>¿V5Rs o Y1Rs?</h3>
      <p>Las dos son bicis de WorldTour, pero buscan cosas distintas. La <b>V5Rs</b> es la todoterreno: tiene el cuadro más liviano que ha hecho Colnago, de unos 685 g sin pintar, y por eso es la que más rinde cuando la ruta tiene mucha montaña, como casi todas las de Antioquia. La <b>Y1Rs</b> es la aero: necesita unos 20 vatios menos que la V4Rs para rodar a 50 km/h, y se nota en el plano, en los relevos y en los finales rápidos.</p>
      <h3>Colnago V3: tu primera Colnago de carbono</h3>
      <p>La V3 lleva un cuadro y una horquilla de carbono monocasco con la geometría de la serie V, pero a un precio mucho más cercano. En Veloce la tenemos en dos montajes: con Shimano 105 Di2 de 12 velocidades y con Shimano Ultegra Di2 en la Black Edition, de manubrio integrado. Las dos llevan cambios electrónicos y frenos de disco.</p>
      <h3>Una Colnago para subir en Antioquia</h3>
      <p>Las Palmas, Santa Elena, el Alto de Minas o La Unión: aquí se monta subiendo. Por eso al cotizar tu Colnago miramos contigo la relación de cambios, las ruedas y las llantas que mejor le van a las rutas que haces, y no solo el modelo.</p>""",
       porque=FIT_BICI, sin_prod="",
       faqs=[("¿Dónde comprar una Colnago en Medellín?", "En Veloce, en el Mall Campestre Drive Inn, El Poblado (Calle 16A Sur #32B-38, Local 101). Escríbenos por WhatsApp al +57 305 245 1204."),
             ("¿Cuánto cuesta una Colnago en Colombia?", "Depende del modelo y la configuración. En esta página ves los precios de los modelos que tenemos; para la V5Rs y la Y1Rs te cotizamos según el grupo y las ruedas que quieras."),
             ("¿La bicicleta incluye bike fit?", "Sí. Toda bicicleta de más de $8.000.000 que compres en Veloce incluye bike fit Retül gratis."),
             ("¿Qué talla de Colnago necesito?", "Con el bike fit Retül medimos tu cuerpo y tu posición para elegir la talla exacta antes de comprar."),
             ("¿Cuál es la diferencia entre la Colnago V5Rs y la Y1Rs?", "La V5Rs es la todoterreno liviana, con el cuadro más liviano de Colnago, ideal para rutas con mucha montaña. La Y1Rs es la aerodinámica, hecha para ir más rápido en el plano y en los finales."),
             ("¿Puedo ver las Colnago en la tienda?", "Sí. Ven a Veloce, en el Mall Campestre Drive Inn de El Poblado, de lunes a viernes de 10:00 AM a 7:00 PM y los sábados de 11:00 AM a 5:00 PM."),
             ("¿Envían bicicletas Colnago a otras ciudades?", "Sí. Hacemos envíos a toda Colombia, gratis en compras desde $399.000.")]),
  dict(slug="pinarello-medellin", marca="Pinarello", miga="Pinarello", corto="Bicicletas de ruta de Treviso.",
       title="Bicicletas Pinarello en Medellín · Precios | Veloce",
       desc="Bicicletas Pinarello en Medellín: X1, X3, F5, F7, Grevil y Nytro con precios en pesos. Bike fit Retül gratis con tu bici. Tienda en El Poblado.",
       h1="Bicicletas Pinarello<br>en Medellín.", og="img/productos/pinarello-f7-roja-1.jpg",
       intro="Desde Treviso, Italia, las bicicletas que han ganado las carreras más grandes del mundo. Llévate la F7 Ultegra Di2 con $10 millones de descuento o la Grevil de gravel con Campagnolo Record 13v en nuestra tienda de El Poblado.",
       cta="Cotizar mi Pinarello", cta_msg="Hola Veloce, quiero cotizar una bicicleta Pinarello",
       titulo_prod="Modelos Pinarello.", titulo_det="Las Pinarello que tenemos, una por una",
       sin_prod="Te cotizamos el modelo y la configuración de Pinarello que quieras, desde la Dogma hasta las opciones de gravel. Escríbenos y te contamos disponibilidad, tiempos de entrega y precio.",
       cuerpo="""      <h2>Pinarello: diseño y velocidad desde 1952</h2>
      <p>Pinarello nació en Treviso, Italia, en 1952, fundada por Giovanni Pinarello. Sus bicicletas han ganado el Tour de Francia muchas veces y su modelo insignia, la Dogma, es una de las bicis de ruta más reconocidas del mundo.</p>
      <p>Una Pinarello se distingue por su diseño asimétrico, su rigidez y su manejo preciso en las bajadas. Es una bici para quien quiere sentir el ciclismo de alto nivel en cada salida.</p>
      <h3>Pinarello F7: el ADN de la Dogma</h3>
      <p>La F7 hereda de la Dogma F el diseño asimétrico, la geometría de competencia y la horquilla Onda. Con cuadro de carbono T900, Shimano Ultegra Di2 de 12 velocidades y frenos de disco, es la forma más directa de tener una Pinarello de carreras, y ahora está a <b>$24.900.000</b> (antes $34.900.000) en rojo y negro, azul y negro o negro mate.</p>
      <h3>Pinarello Grevil: gravel de carreras</h3>
      <p>La Grevil es la bici de gravel de Pinarello, para destapado rápido, aventura y fondos largos. Cuadro de carbono TorayCa T700, horquilla Onda Grevil, el nuevo Campagnolo Record de 13 velocidades con frenos hidráulicos, rines de carbono Princeton Grit 4540 y cockpit MOST con cables ocultos. Está a <b>$29.990.000</b>.</p>
      <h3>¿F7 de ruta o Grevil de gravel?</h3>
      <p>Si tu plan es el asfalto, los puertos y rodar rápido en grupo, la <b>F7</b> es tu Pinarello. Si quieres mezclar carretera con destapado, vías terciarias y aventuras de todo el día, la <b>Grevil</b> te da espacio para llantas anchas y una posición pensada para el terreno suelto, sin perder el carácter de carreras de la marca.</p>
      <h3>Te ayudamos a elegir</h3>
      <p>Cuéntanos cómo montas, qué rutas haces y qué presupuesto tienes, y te recomendamos el modelo y la configuración. Con el bike fit Retül elegimos la talla exacta antes de pedirla.</p>""",
       porque=FIT_BICI,
       faqs=[("¿Dónde comprar una Pinarello en Medellín?", "En Veloce, en el Mall Campestre Drive Inn, El Poblado (Calle 16A Sur #32B-38, Local 101). Escríbenos por WhatsApp al +57 305 245 1204."),
             ("¿Cuánto cuesta una Pinarello en Colombia?", "Depende del modelo y la configuración. La Pinarello F7 Ultegra Di2 está en $24.900.000 (antes $34.900.000) y la Grevil Record 13v de gravel en $29.990.000. Para otros modelos, escríbenos y te cotizamos."),
             ("¿La bicicleta incluye bike fit?", "Sí. Toda bicicleta de más de $8.000.000 que compres en Veloce incluye bike fit Retül gratis."),
             ("¿Qué talla de Pinarello necesito?", "Con el bike fit Retül medimos tu cuerpo y tu posición para elegir la talla exacta antes de pedir tu bici."),
             ("¿Tienen la Pinarello Dogma?", "Te cotizamos la Dogma y otros modelos de Pinarello según la configuración que quieras. Escríbenos por WhatsApp y te contamos disponibilidad, tiempos de entrega y precio."),
             ("¿Envían bicicletas Pinarello a otras ciudades?", "Sí. Hacemos envíos a toda Colombia, gratis en compras desde $399.000.")]),
  dict(slug="cascos-kask-medellin", marca="Kask", miga="Cascos Kask", corto="Cascos italianos de ruta y aero.",
       title="Cascos Kask en Medellín · Protone Icon y Elemento | Veloce",
       desc="Cascos Kask en Medellín con precios en pesos: Protone Icon, Elemento, Mojito³, Sintesi y Utopia Y. Varios colores y tallas. Tienda en El Poblado.",
       h1="Cascos Kask<br>en Medellín.", og="img/productos/kask-protone-1.jpg",
       intro="Los cascos italianos que usa el INEOS Grenadiers. Protone Icon, Elemento, Mojito³, Sintesi, Utopia Y y el Bambino Pro Evo de contrarreloj.",
       cta="Pedir mi casco Kask", cta_msg="Hola Veloce, me interesa un casco Kask. ¿Qué modelos, colores y tallas tienen?",
       titulo_prod="Cascos Kask.", titulo_det="Cada casco Kask en detalle", sin_prod="",
       cuerpo="""      <h2>¿Por qué un casco de bicicleta Kask?</h2>
      <p>Kask es una marca italiana de cascos que trabaja de la mano con equipos profesionales como el INEOS Grenadiers. Sus cascos combinan seguridad, ventilación y su ajuste Octo Fit, que se adapta a casi cualquier forma de cabeza.</p>
      <h3>¿Cuál elegir?</h3>
      <ul>
        <li><b>Protone Icon:</b> aero y ventilado a la vez, el casco todoterreno de los profesionales.</li>
        <li><b>Elemento:</b> el tope de gama de Kask, el más liviano y avanzado.</li>
        <li><b>Mojito³:</b> liviano, fresco y versátil para ruta, gravel o el día a día.</li>
        <li><b>Sintesi:</b> un Kask de calidad a un precio de entrada.</li>
        <li><b>Utopia Y:</b> el casco aerodinámico para ir lo más rápido posible.</li>
        <li><b>Bambino Pro Evo:</b> el casco de contrarreloj y triatlón con visor magnético, el mismo con el que Filippo Ganna batió el récord de la hora.</li>
      </ul>
      <h3>Elige según cómo montas</h3>
      <ul>
        <li><b>Subes mucho y hace calor:</b> Protone Icon, Elemento o Mojito³, los más ventilados.</li>
        <li><b>Ruedas rápido en el plano o compites:</b> Utopia Y, el aero de ruta.</li>
        <li><b>Contrarreloj o triatlón:</b> Bambino Pro Evo.</li>
        <li><b>Un solo casco para ruta, gravel y ciudad:</b> Sintesi o Mojito³.</li>
      </ul>
      <h3>Seguridad</h3>
      <p>Los cascos Kask cumplen el protocolo WG11 de impactos rotacionales, que evalúa cómo protege el casco en una caída con giro. Recuerda que un casco se debe cambiar después de un golpe fuerte, aunque por fuera se vea bien.</p>
      <h3>Combínalo con tus gafas</h3>
      <p>Las <a href="/gafas-koo-medellin">gafas KOO</a> son de la misma casa que Kask y están diseñadas para encajar con sus cascos.</p>""",
       porque=FIT_EQUIPO,
       faqs=[("¿Dónde comprar cascos Kask en Medellín?", "En Veloce, en el Mall Campestre Drive Inn, El Poblado. También puedes pedirlo por WhatsApp al +57 305 245 1204."),
             ("¿Qué talla de casco Kask necesito?", "Se mide el contorno de la cabeza un poco por encima de las cejas. Lo mejor es venir a la tienda y probártelo, o escríbenos y te ayudamos."),
             ("¿Tienen todos los colores?", "Cada modelo tiene varios colores. Escríbenos por WhatsApp y te confirmamos cuáles tenemos disponibles en tu talla."),
             ("¿Cuál es el mejor casco Kask para ruta?", "Depende de cómo montes. El Protone Icon es el más equilibrado entre aerodinámica y ventilación, el Elemento es el tope de gama y el Utopia Y es el más rápido en el plano."),
             ("¿Cada cuánto se cambia un casco de ciclismo?", "Siempre después de un golpe fuerte. Si no ha tenido golpes, conviene revisarlo cada cierto tiempo y cambiarlo cuando las espumas o las correas estén desgastadas."),
             ("¿Envían cascos Kask a otras ciudades?", "Sí. Hacemos envíos a toda Colombia, gratis en compras desde $399.000.")]),
  dict(slug="gafas-koo-medellin", marca="KOO", miga="Gafas KOO", corto="Gafas de ciclismo de Kask.",
       title="Gafas KOO en Medellín · Gafas de ciclismo | Veloce",
       desc="Gafas de ciclismo KOO, la marca de gafas de Kask, en Medellín: Supernova, Alibi Photochromic, Alibi, Hype y Demos con precios en pesos. Tienda en El Poblado.",
       h1="Gafas KOO<br>en Medellín.", og="img/productos/koo-alibi-1.jpg",
       intro="Las gafas de ciclismo de Kask con diseño italiano. Supernova, Alibi Photochromic, Alibi, Hype y Demos.",
       cta="Pedir mis gafas KOO", cta_msg="Hola Veloce, me interesan unas gafas KOO. ¿Qué modelos tienen?",
       titulo_prod="Gafas KOO.", titulo_det="Cada modelo KOO en detalle", sin_prod="",
       cuerpo="""      <h2>KOO: gafas de ciclismo de Kask</h2>
      <p>KOO es la marca de gafas de Kask. Lleva al ciclismo el mismo diseño y la misma calidad italiana de sus cascos, y sus gafas están pensadas para encajar perfecto con un casco Kask.</p>
      <h3>¿Cuáles elegir?</h3>
      <ul>
        <li><b>Alibi Photochromic:</b> el lente se oscurece o aclara solo según la luz, ideal para salir temprano o rodar entre sol y nubes.</li>
        <li><b>Alibi:</b> gran campo de visión con un diseño limpio.</li>
        <li><b>Supernova:</b> sin marco y de solo 21 g, con lente panorámico Zeiss. En oferta a $699.000.</li>
        <li><b>Hype y Demos:</b> gafas KOO con gran relación calidad-precio.</li>
      </ul>""",
       porque=FIT_EQUIPO,
       faqs=[("¿Dónde comprar gafas KOO en Medellín?", "En Veloce, en el Mall Campestre Drive Inn, El Poblado. También puedes pedirlas por WhatsApp al +57 305 245 1204."),
             ("¿Qué son unas gafas fotocromáticas?", "Son gafas cuyo lente se oscurece con el sol y se aclara cuando hay poca luz, así no tienes que cambiar de lente durante la salida."),
             ("¿KOO es de Kask?", "Sí. KOO es la marca de gafas de Kask y sus gafas están diseñadas para usarse con cascos Kask.")]),
  dict(slug="zapatillas-sidi-medellin", marca="Sidi", miga="Zapatillas Sidi", corto="Zapatillas de ruta y MTB italianas.",
       title="Zapatillas Sidi en Medellín · Ruta y MTB | Veloce",
       desc="Zapatillas de ciclismo Sidi en Medellín: Shot 3, Wire 3 y Prima de ruta; Aeron, Dominator X y Speed de MTB, desde $699.000. Tallas 37 a 46.",
       h1="Zapatillas Sidi<br>en Medellín.", og="img/productos/sidi-shot3-blanco-1.jpg",
       intro="Zapatillas de ciclismo italianas hechas para durar. Shot 3, Wire 3 y Prima para ruta, y Aeron, Dominator X y MTB Speed para montaña, en tallas 37 a 46.",
       cta="Pedir mis Sidi", cta_msg="Hola Veloce, me interesan unas zapatillas Sidi. ¿Qué tallas y colores tienen?",
       titulo_prod="Zapatillas Sidi.", titulo_det="Cada zapatilla Sidi en detalle", sin_prod="",
       cuerpo="""      <h2>Sidi: zapatillas de ciclismo italianas desde 1960</h2>
      <p>Sidi fabrica zapatillas de ciclismo en Italia desde 1960. Son conocidas por su ajuste firme, su durabilidad y porque casi todas sus piezas se pueden reemplazar, así que te duran muchos años.</p>
      <h3>¿Cuáles elegir?</h3>
      <ul>
        <li><b>Shot 3:</b> la zapatilla de competencia de Sidi, rígida, liviana y con ajuste preciso.</li>
        <li><b>Wire 3:</b> la Sidi más técnica, con capellada ventilada y suela de carbono con rigidez 11.</li>
        <li><b>Prima:</b> la Sidi de ruta para empezar o rodar todo el día, con dial Tecno-3, velcro y suela de carbono y nylon, en 5 colores a $799.000.</li>
        <li><b>Aeron:</b> la Sidi de cross country, con suela full carbono rigidez 11 y doble dial NUUN.</li>
        <li><b>Dominator X:</b> la Sidi de MTB para rodar todo el día, con doble dial NUUN y suela de carbono compuesto, en Ice White y arena.</li>
        <li><b>MTB Speed:</b> zapatilla de MTB y gravel con dial Tecno-3 y suela reforzada con carbono, ahora en $699.000 (antes $899.000).</li>
      </ul>
      <h3>¿Zapatilla de ruta o de MTB?</h3>
      <p>La diferencia está en la suela. Las de <b>ruta</b> (Shot 3, Wire 3 y Prima) usan calas de tres tornillos y una suela lisa y muy rígida, para pasar toda la fuerza al pedal. Las de <b>MTB</b> (Aeron, Dominator X y MTB Speed) usan calas de dos tornillos y tienen tacos de caucho para caminar, así que también sirven para gravel y para quien se baja seguido de la bici.</p>
      <h3>La rigidez de la suela</h3>
      <p>Sidi mide la rigidez de sus suelas con un índice: entre más alto, más directa se siente la pedalada. La Shot 3 llega a 12, la Wire 3 y la Aeron a 11, y la Dominator X a 8, más cómoda para rodar todo el día.</p>
      <p>Si cambias de zapatillas, revisar la posición de las calas es clave. En Veloce podemos ajustarlas con el <a href="/bike-fit-retul-medellin">bike fit Retül</a>.</p>""",
       porque=FIT_EQUIPO,
       faqs=[("¿Dónde comprar zapatillas Sidi en Medellín?", "En Veloce, en el Mall Campestre Drive Inn, El Poblado. También puedes pedirlas por WhatsApp al +57 305 245 1204."),
             ("¿Qué tallas tienen?", "Ruta: Shot 3 y Wire 3 en tallas 39 a 46, y Prima en 38 a 45. MTB: Aeron y Dominator X en 38 a 45, y MTB Speed en 37 a 46 (tallas EU). Escríbenos y te confirmamos disponibilidad en tu talla y color."),
             ("¿Tienen zapatillas Sidi de MTB?", "Sí. La Sidi Aeron, de cross country con suela full carbono, a $1.890.000 (tallas 38 a 45); la Dominator X, en Ice White y arena, a $1.190.000 (tallas 38 a 45), y la MTB Speed, en negro y en blanco con negro, a $699.000 (tallas 37 a 46)."),
             ("¿Las Sidi son anchas o angostas?", "La horma de Sidi es más bien ajustada. Lo mejor es venir a probártelas a la tienda."),
             ("¿Las zapatillas de MTB sirven para gravel?", "Sí. Usan calas de dos tornillos y tienen tacos para caminar, por eso son las más usadas en gravel."),
             ("¿Envían zapatillas Sidi a otras ciudades?", "Sí. Hacemos envíos a toda Colombia, gratis en compras desde $399.000.")]),
  dict(slug="orbea-medellin", marca="Orbea", miga="Orbea", corto="MTB, ruta y eléctricas de montaña.",
       title="Bicicletas Orbea en Medellín · MTB, ruta y e-bikes | Veloce",
       desc="Bicicletas Orbea en Medellín con precios en pesos: Oiz y Alma de MTB, Orca de ruta y las eléctricas Rise y Wild, con test ride. Tienda en El Poblado.",
       h1="Bicicletas Orbea<br>en Medellín.", og="img/productos/orbea-oiz-h30-azul-v2.jpg",
       intro="Montaña, ruta y eléctricas de la marca vasca. Oiz y Alma para cross country, Orca para la carretera y las e-MTB Rise y Wild, que puedes probar en un test ride.",
       cta="Cotizar mi Orbea", cta_msg="Hola Veloce, quiero cotizar una bicicleta Orbea",
       titulo_prod="Modelos Orbea.", titulo_det="Las Orbea que tenemos, una por una", sin_prod="",
       cuerpo="""      <h2>Orbea: más de 180 años de historia</h2>
      <p>Orbea nació en 1840 en Eibar, en el País Vasco, y hoy es una de las marcas de bicicletas más reconocidas de España. Fabrica bicis de montaña, de ruta y eléctricas, y compite al más alto nivel en cross country con su equipo de fábrica. Encuentra Orbea en Veloce, en El Poblado, Medellín.</p>
      <h3>¿Qué Orbea es para ti?</h3>
      <ul>
        <li><b>Alma:</b> la rígida de cross country. Liviana, directa y la forma más accesible de empezar en el MTB en serio.</li>
        <li><b>Oiz:</b> la doble suspensión de cross country, con 120 mm de recorrido para ir rápido en subida y con control en la bajada.</li>
        <li><b>Orca:</b> la bici de ruta escaladora de Orbea, en carbono.</li>
        <li><b>Rise:</b> la eléctrica de montaña liviana, que se siente como una MTB normal con un empujón extra.</li>
        <li><b>Wild:</b> la eléctrica de enduro, con 170 mm de recorrido y motor Bosch para subir lo que antes no se podía.</li>
      </ul>
      <h3>Bicicletas eléctricas de montaña con test ride</h3>
      <p>Una e-MTB hay que montarla para entenderla. Por eso tenemos la Rise SL y la Wild disponibles para test ride: agendas tu prueba por WhatsApp, vienes a la tienda y la montas antes de decidir.</p>
      <h3>Tallas Orbea</h3>
      <p>En la página de cada modelo encuentras la guía de tallas con las medidas del cuadro y la estatura recomendada. Si estás entre dos tallas, te ayudamos a elegir en la tienda.</p>""",
       porque=FIT_BICI,
       faqs=[("¿Dónde comprar una bicicleta Orbea en Medellín?", "En Veloce, en el Mall Campestre Drive Inn, El Poblado (Calle 16A Sur #32B-38, Local 101). Escríbenos por WhatsApp al +57 305 245 1204."),
             ("¿Puedo probar una Orbea eléctrica antes de comprarla?", "Sí. Tenemos la Orbea Rise SL y la Wild disponibles para test ride. Escríbenos por WhatsApp para agendar tu prueba."),
             ("¿La bicicleta incluye bike fit?", "Sí. Toda bicicleta de más de $8.000.000 que compres en Veloce incluye bike fit Retül gratis."),
             ("¿Qué talla de Orbea necesito?", "Cada modelo tiene su guía de tallas según tu estatura. Si estás entre dos tallas, ven a la tienda o escríbenos y te ayudamos a elegir."),
             ("¿Hacen mantenimiento a bicicletas Orbea eléctricas?", "Sí. En nuestro taller atendemos bicicletas de ruta, MTB y eléctricas, incluido el mantenimiento de suspensiones."),
             ("¿Envían bicicletas Orbea a otras ciudades?", "Sí. Hacemos envíos a toda Colombia, gratis en compras desde $399.000.")]),
  dict(slug="look-medellin", marca="Look", miga="Look", corto="Gravel de carbono y pedales Keo.",
       title="Look en Medellín · Pedales Keo, calas y gravel 765 | Veloce",
       desc="Look en Medellín: pedales Keo Classic 3, Keo Blade y Power Dual con potenciómetro, calas Keo Grip y X-Track, y la gravel 765 Optimum+. Tienda en El Poblado.",
       h1="Bicicletas Look<br>en Medellín.", og="img/productos/look765-1.jpg",
       intro="La marca francesa que inventó el pedal automático y fue pionera del carbono. Conoce la 765 Optimum+ de gravel y los pedales Keo Classic 3, Keo Blade Ceramic Ti y Power Dual con potenciómetro en nuestra tienda de El Poblado.",
       cta="Cotizar mi Look", cta_msg="Hola Veloce, quiero cotizar una bicicleta Look",
       titulo_prod="Modelos Look.", titulo_det="Lo que tenemos de Look", sin_prod="",
       cuerpo="""      <h2>Look: innovación francesa</h2>
      <p>Look es una marca francesa con sede en Nevers. En los años ochenta cambió el ciclismo dos veces: primero con el pedal automático, que reemplazó las correas, y después con los primeros cuadros de carbono que ganaron en el pelotón profesional. Hoy sigue haciendo bicicletas de carbono y pedales para ruta, gravel y pista.</p>
      <h3>Look 765 Optimum+: gravel para las vías de Antioquia</h3>
      <p>La 765 Optimum+ es una bici de carbono para salir de la carretera sin miedo: destapados, vías terciarias y rutas largas de aventura. Su cuadro usa la tecnología 3D Wave en las vainas para absorber vibraciones, tiene una geometría estable y admite llantas de gravel de hasta 42 mm.</p>
      <h3>¿Buscas otro modelo o pedales Look?</h3>
      <p>Escríbenos por WhatsApp y te contamos qué podemos conseguirte y en cuánto tiempo.</p>""",
       porque=FIT_BICI,
       faqs=[("¿Dónde comprar una bicicleta Look en Medellín?", "En Veloce, en el Mall Campestre Drive Inn, El Poblado (Calle 16A Sur #32B-38, Local 101). Escríbenos por WhatsApp al +57 305 245 1204."),
             ("¿La Look 765 Optimum+ sirve para carretera y destapado?", "Sí. Es una bici de gravel de carbono: rueda bien en asfalto y admite llantas de hasta 42 mm para destapado."),
             ("¿La bicicleta incluye bike fit?", "Sí. Toda bicicleta de más de $8.000.000 que compres en Veloce incluye bike fit Retül gratis."),
             ("¿Envían bicicletas Look a otras ciudades?", "Sí. Hacemos envíos a toda Colombia, gratis en compras desde $399.000.")]),
  dict(slug="zapatillas-fizik-medellin", marca="Fizik", miga="Zapatillas Fizik", corto="Zapatillas de ruta italianas con BOA.",
       title="Fizik en Medellín · Zapatillas Tempo R5 y sillines | Veloce",
       desc="Fizik en Medellín: zapatillas Tempo Overcurve R5 con dial BOA y sillines Antares y Vento Argo R3 Adaptive impresos en 3D. Medimos tus isquiones. El Poblado.",
       h1="Zapatillas Fizik<br>en Medellín.", og="img/productos/fizik-tempo-r5-negro-1.jpg",
       intro="Zapatillas de ruta italianas con dial BOA y sillines impresos en 3D. Conoce la Tempo Overcurve R5 y los sillines Antares y Vento Argo R3 Adaptive; medimos tus isquiones para elegir el ancho.",
       cta="Pedir mis Fizik", cta_msg="Hola Veloce, me interesan unas zapatillas Fizik. ¿Qué tallas y colores tienen?",
       titulo_prod="Zapatillas y sillines Fizik.", titulo_det="La Fizik que tenemos", sin_prod="",
       cuerpo="""      <h2>Fizik: zapatillas y sillines italianos</h2>
      <p>Fizik es una marca italiana de sillines y zapatillas de ciclismo, muy usada en el pelotón profesional. Sus zapatillas se reconocen por su diseño limpio y por un ajuste pensado para muchas horas sobre la bici.</p>
      <h3>Tempo Overcurve R5: para rodar cómodo</h3>
      <p>La Tempo R5 es una zapatilla de ruta versátil. Su diseño Overcurve es asimétrico y sigue la forma del tobillo, se ajusta con un dial BOA y una correa de velcro, y su suela de nylon reforzado con carbono combina rigidez con comodidad para las salidas largas.</p>
      <h3>¿Fizik o Sidi?</h3>
      <p>La Tempo R5 es una gran opción para empezar con zapatillas de ruta o para rodar todo el día. Si buscas una suela full carbono y más rigidez, mira las <a href="/zapatillas-sidi-medellin">zapatillas Sidi</a>. Lo mejor es probarte las dos en la tienda.</p>
      <p>Si cambias de zapatillas, revisar la posición de las calas es clave. En Veloce podemos ajustarlas con el <a href="/bike-fit-retul-medellin">bike fit Retül</a>.</p>""",
       porque=FIT_EQUIPO,
       faqs=[("¿Dónde comprar zapatillas Fizik en Medellín?", "En Veloce, en el Mall Campestre Drive Inn, El Poblado. También puedes pedirlas por WhatsApp al +57 305 245 1204."),
             ("¿Qué tallas tienen?", "La Fizik Tempo R5 viene en tallas 38 a 45 (EU). Escríbenos y te confirmamos disponibilidad en tu talla y color."),
             ("¿Qué calas usan las Fizik Tempo R5?", "Son zapatillas de ruta, para calas de tres tornillos."),
             ("¿Envían zapatillas Fizik a otras ciudades?", "Sí. Hacemos envíos a toda Colombia, gratis en compras desde $399.000.")]),
  dict(slug="wilier-medellin", marca="Wilier", miga="Wilier", corto="Bicicletas de ruta italianas desde 1906.",
       title="Bicicletas Wilier en Medellín · Filante SL y Garda | Veloce",
       desc="Bicicletas Wilier en Medellín: Filante SL aero con Campagnolo Record 13v y Garda 105 endurance. Precios en pesos y bike fit Retül gratis. Tienda en El Poblado.",
       h1="Bicicletas Wilier<br>en Medellín.", og="img/productos/wilier-garda-roja-1.jpg",
       intro="Carbono italiano con más de un siglo de historia. Conoce la Filante SL, la aero de competencia, y la Garda, la bici de ruta para fondos largos, en nuestra tienda de El Poblado.",
       cta="Cotizar mi Wilier", cta_msg="Hola Veloce, quiero cotizar una bicicleta Wilier",
       titulo_prod="Modelos Wilier.", titulo_det="Las Wilier que tenemos, una por una", sin_prod="",
       cuerpo="""      <h2>Wilier: ciclismo italiano desde 1906</h2>
      <p>Wilier Triestina es una marca italiana fundada en 1906, una de las más antiguas del ciclismo. Sus bicicletas de ruta se reconocen por el trabajo en carbono, el cuidado en los acabados y un diseño muy italiano.</p>
      <h3>Wilier Filante SL: aerodinámica de competencia</h3>
      <p>La Filante SL hereda las formas de la Filante SLR que usan los profesionales. Tiene cuadro de carbono monocasco NHU MOD, cableado totalmente oculto y geometría de carreras. La tenemos con Campagnolo Record electrónico de 13 velocidades y ruedas Campagnolo Zonda de carbono, a <b>$29.900.000</b>.</p>
      <h3>Wilier Garda: carbono para rodar muchas horas</h3>
      <p>La Garda es la bici de ruta endurance de Wilier. Su geometría es un poco más alta y relajada que la de una bici de carreras, así que cargas menos la espalda y el cuello en los fondos largos, sin perder eficiencia. El cuadro y la horquilla son de carbono monocasco, el cableado va oculto y le caben llantas de 28 a 32 mm para más comodidad y agarre.</p>
      <h3>¿Para quién es?</h3>
      <p>Para quien quiere su primera bici de carbono, para entrenar entre semana y para los gran fondos y las salidas largas del fin de semana. Si buscas una posición más agresiva de competencia, mira la Filante SL, y también <a href="/colnago-medellin">Colnago</a> y <a href="/pinarello-medellin">Pinarello</a>.</p>
      <h3>Tallas Wilier</h3>
      <p>La Garda y la Filante SL vienen en seis tallas, de XS a XXL. En la página de cada modelo encuentras la guía de tallas según tu estatura, y con el bike fit Retül elegimos la talla exacta.</p>""",
       porque=FIT_BICI,
       faqs=[("¿Dónde comprar una bicicleta Wilier en Medellín?", "En Veloce, en el Mall Campestre Drive Inn, El Poblado (Calle 16A Sur #32B-38, Local 101). Escríbenos por WhatsApp al +57 305 245 1204."),
             ("¿Qué talla de Wilier necesito?", "La Wilier Garda y la Filante SL vienen en tallas XS a XXL. En la página de cada modelo está la guía de tallas según tu estatura, y con el bike fit Retül elegimos la talla exacta."),
             ("¿La bicicleta incluye bike fit?", "Sí. Toda bicicleta de más de $8.000.000 que compres en Veloce incluye bike fit Retül gratis."),
             ("¿Envían bicicletas Wilier a otras ciudades?", "Sí. Hacemos envíos a toda Colombia, gratis en compras desde $399.000.")]),
  dict(slug="magene-medellin", marca="Magene", miga="Magene", corto="Ciclocomputadores, potencia y simuladores.",
       title="Magene en Medellín · C706, P715 y simuladores T110 y T200 | Veloce",
       desc="Magene en Medellín: ciclocomputador C706, pedales P715, simuladores T110 y T200 y sensores de pulso H803 y H613. Taller y tienda en El Poblado.",
       h1="Magene<br>en Medellín.", og="img/productos/magene-p715-1.jpg",
       intro="Tecnología para entrenar por potencia: el ciclocomputador C706, los pedales de potencia P715 y los simuladores T110 y T200, en nuestra tienda de El Poblado.",
       cta="Preguntar por Magene", cta_msg="Hola Veloce, me interesan los productos Magene. ¿Qué tienen disponible?",
       titulo_prod="Productos Magene.", titulo_det="Cada producto Magene en detalle", sin_prod="",
       cuerpo="""      <h2>Magene: entrenar con datos</h2>
      <p>Magene hace ciclocomputadores, potenciómetros y sensores para ciclismo, y equipa al equipo WorldTour Astana. Su propuesta es tecnología de gama alta a un precio muy competitivo.</p>
      <h3>¿Qué necesitas para entrenar por potencia?</h3>
      <ul>
        <li><b>Un potenciómetro:</b> los pedales P715 miden la potencia de cada pierna por separado y se instalan como cualquier pedal.</li>
        <li><b>Un ciclocomputador:</b> el C706 muestra tus vatios en vivo, guarda tus salidas y te guía con GPS e indicaciones por voz.</li>
        <li><b>Un sensor de frecuencia cardíaca:</b> la banda de pecho H613 lee la señal eléctrica del corazón y guarda 17 horas de entrenamiento; el brazalete H803 se usa en el brazo y es más cómodo. Ambos funcionan con ANT+ y Bluetooth.</li>
        <li><b>Un simulador para entrenar en casa:</b> el T110 y el T200 son de transmisión directa, ajustan la resistencia solos y funcionan con Zwift, Rouvy y TrainerRoad.</li>
      </ul>
      <h3>¿T110 o T200?</h3>
      <p>El <b>T110</b> es la entrada a los simuladores inteligentes: hasta 600 W, pendientes de 6 % y conexión solo por Bluetooth con las apps. El <b>T200</b> es para entrenar más en serio: ±2,5 % de precisión, hasta 1.800 W, pendientes de 15 % y conexión por Bluetooth y ANT+, así que también funciona con tu ciclocomputador.</p>
      <h3>¿Pedales P715 o bielas P515?</h3>
      <p>Los pedales P715 miden cada pierna por separado y se pasan fácil de una bici a otra. Las bielas P515 miden en la araña la fuerza total de ambas piernas, tienen más batería (330 horas) y son la opción más económica para dejar instalado el potenciómetro en una sola bici.</p>
      <p>Si buscas el máximo en peso y rigidez, la TEO P515 lleva el mismo medidor con bielas de carbono: el conjunto pesa 425 g. Usa eje de 29 mm, así que revisamos contigo la caja de centro de tu bici.</p>
      <h3>Sensor de velocidad y cadencia</h3>
      <p>El S314 mide velocidad o cadencia según dónde lo instales, con ANT+ y Bluetooth. Ideal para el rodillo y para cuando el GPS pierde señal.</p>
      <h3>También para tu seguridad</h3>
      <p>La luz trasera L308 tiene sensor de frenado, se apaga y enciende sola, y te deja mostrar figuras y mensajes personalizados desde la app.</p>
      <p>La potencia, medida en vatios, no depende del viento ni de la pendiente, y por eso es la forma más confiable de saber si estás mejorando.</p>
      <h3>Entrena con nosotros</h3>
      <p>Si quieres sacarle provecho a tus datos, en nuestro <a href="/centro-de-entrenamiento-ciclismo-medellin">centro de entrenamiento</a> hacemos clases por potencia en simulador.</p>""",
       porque='        <li><b>Instalación en nuestro taller:</b> instalamos tu potenciómetro y lo configuramos con tu ciclocomputador. <a href="/taller-de-bicicletas-medellin">Ver el taller</a>.</li>',
       faqs=[("¿Dónde comprar productos Magene en Medellín?", "En Veloce, en el Mall Campestre Drive Inn, El Poblado. También puedes pedirlos por WhatsApp al +57 305 245 1204."),
             ("¿Los pedales Magene P715 sirven para mi bicicleta?", "Se instalan como cualquier pedal y hay versiones para calas Shimano SPD-SL y Look KEO. Escríbenos y te confirmamos cuál tenemos disponible."),
             ("¿El Magene C706 funciona con otros potenciómetros y sensores?", "Sí. Es compatible con potenciómetros y sensores, y también con los segmentos de Strava."),
             ("¿Los simuladores Magene incluyen casete?", "El T110 no incluye casete; lo vendemos aparte y lo instalamos en nuestro taller. Escríbenos para confirmarte el del T200. Son compatibles con casetes Shimano y SRAM de 8 a 11 velocidades y Shimano de 12."),
             ("¿Los simuladores Magene se conectan a mi ciclocomputador?", "El T200 sí, porque tiene ANT+ FE-C además de Bluetooth. El T110 solo se conecta por Bluetooth a apps como Zwift, Rouvy o TrainerRoad desde el celular, la tablet o el computador."),
             ("¿Instalan el potenciómetro?", "Sí. En nuestro taller instalamos potenciómetros y los configuramos con tu ciclocomputador."),
             ("¿Envían productos Magene a otras ciudades?", "Sí. Hacemos envíos a toda Colombia, gratis en compras desde $399.000.")]),
  dict(slug="wahoo-medellin", marca="Wahoo", extra_marcas=["Zwift"], miga="Wahoo", corto="Ciclocomputadores, simulador y smart bike.",
       title="Wahoo en Medellín · ELEMNT y KICKR CORE 2 | Veloce",
       desc="Wahoo en Medellín: ciclocomputadores ELEMNT ACE, ROAM 3 y BOLT 3, simulador KICKR CORE 2 y KICKR BIKE PRO, con precios en pesos.",
       h1="Wahoo<br>en Medellín.", og="img/productos/wahoo-roam3-1.jpg",
       intro="Los ciclocomputadores GPS ELEMNT ACE, ROAM 3 y BOLT 3 el simulador KICKR CORE 2 y la KICKR BIKE PRO, en nuestra tienda de El Poblado.",
       cta="Preguntar por Wahoo", cta_msg="Hola Veloce, me interesan los productos Wahoo. ¿Qué tienen disponible?",
       titulo_prod="Productos Wahoo.", titulo_det="Los Wahoo que tenemos, uno por uno", sin_prod="",
       cuerpo="""      <h2>Wahoo: ciclocomputadores fáciles de usar</h2>
      <p>Los ciclocomputadores ELEMNT de Wahoo son conocidos por lo simples que son de configurar y de usar en la ruta: se ajustan desde el celular y muestran lo que necesitas sin enredos.</p>
      <h3>ELEMNT ACE: el más grande y completo</h3>
      <p>El tope de gama, con pantalla táctil de 3,8 pulgadas, GPS de doble banda, mapas precargados, timbre digital y hasta 30 horas de batería.</p>
      <h3>ELEMNT ROAM 3: para explorar y entrenar</h3>
      <p>Tiene pantalla táctil a color de 2,8 pulgadas que se lee a pleno sol, botones físicos para usarlo con guantes, navegación con indicaciones por voz y hasta 25 horas de batería. Muestra el perfil de las subidas, los segmentos de Strava en vivo y tus entrenamientos estructurados.</p>
      <h3>ELEMNT BOLT 3: compacto y aerodinámico</h3>
      <p>Es la opción más liviana y pequeña, con pantalla a color de 2,3 pulgadas, navegación en el equipo y hasta 20 horas de batería. Comparte con el ROAM las funciones de subidas, Strava y entrenamientos.</p>
      <h3>¿ACE, ROAM 3 o BOLT 3?</h3>
      <p>Si quieres la pantalla más grande, la mayor batería y todas las funciones, el <b>ACE</b>. Si haces salidas largas, exploras rutas nuevas o prefieres una pantalla grande y táctil, el <b>ROAM 3</b>. Si quieres algo compacto y liviano para entrenar y competir, el <b>BOLT 3</b>.</p>
      <h3>KICKR CORE 2: entrena en casa</h3>
      <p>El simulador de transmisión directa de Wahoo: hasta 1.800 W, pendientes de hasta 16%, Wi-Fi integrado y cassette de 11 velocidades incluido. Ajusta la resistencia solo según tu app de entrenamiento.</p>
      <p>Y si quieres una bici fija siempre lista, súmale el marco Zwift Ride: se ajusta a cualquier estatura y trae mandos con cambios virtuales.</p>
      <h3>KICKR BIKE PRO: la experiencia completa</h3>
      <p>La bicicleta de entrenamiento inteligente de Wahoo: hasta 2.500 W, se inclina físicamente en subidas y bajadas, tiene cambios virtuales al estilo Shimano, SRAM o Campagnolo y se ajusta en cinco puntos a tus medidas.</p>
      <p>Complétalo con el tapete KICKR de 91 x 190 cm, que protege el piso y reduce el ruido, y con la mesa KICKR DESK 2, ajustable de 84 a 122 cm, para tener a mano la tablet, el celular y las botellas.</p>
      <h3>¿Entrenas por potencia?</h3>
      <p>Un ciclocomputador es la pantalla de tus datos. Si quieres medir tus vatios, mira los <a href="/magene-medellin">pedales de potencia Magene</a>, y en nuestro <a href="/taller-de-bicicletas-medellin">taller</a> te instalamos y configuramos todo.</p>""",
       porque='        <li><b>Te lo entregamos configurado:</b> te ayudamos a emparejarlo con tu celular y tus sensores.</li>',
       faqs=[("¿Dónde comprar un Wahoo ELEMNT ROAM 3 en Medellín?", "En Veloce, en el Mall Campestre Drive Inn, El Poblado. También puedes pedirlo por WhatsApp al +57 305 245 1204."),
             ("¿El ELEMNT ROAM 3 tiene pantalla táctil?", "Sí. Tiene pantalla táctil a color de 2,8 pulgadas y además botones físicos, para usarlo con guantes o con lluvia."),
             ("¿Cuánto dura la batería del ELEMNT ROAM 3?", "Hasta 25 horas, según el brillo de la pantalla y los sensores que conectes."),
             ("¿Envían productos Wahoo a otras ciudades?", "Sí. Hacemos envíos a toda Colombia, gratis en compras desde $399.000.")]),
  dict(slug="giant-medellin", marca="Giant", miga="Giant", corto="Bicicletas de ruta de carbono.",
       title="Bicicletas Giant TCR en Medellín · Outlet | Veloce",
       desc="Bicicletas Giant TCR de carbono en Medellín: Advanced Pro Disc 2, Disc 1 KOM y Disc 2 KOM. Últimas unidades en tallas S y M, con bike fit Retül gratis.",
       h1="Bicicletas Giant<br>en Medellín.", og="img/productos/giant-tcr-pro-2-1.jpg",
       intro="La TCR, la bici de carreras de Giant, en carbono y con ruedas de carbono. Conócela en nuestra tienda de El Poblado.",
       cta="Cotizar mi Giant", cta_msg="Hola Veloce, quiero cotizar una bicicleta Giant",
       titulo_prod="Modelos Giant.", titulo_det="Las Giant que tenemos, una por una", sin_prod="",
       cuerpo="""      <h2>Giant: uno de los grandes fabricantes del mundo</h2>
      <p>Giant es una marca de Taiwán y uno de los mayores fabricantes de bicicletas del mundo. Hace sus propios cuadros de carbono y sus propias ruedas, y por eso sus bicis suelen venir muy bien equipadas para lo que cuestan.</p>
      <h3>Giant TCR Advanced Pro Disc 2: una bici de carreras completa</h3>
      <p>La TCR es la bici de carreras de Giant, pensada para subir, bajar y rodar rápido por igual. La Advanced Pro Disc 2 trae cuadro y horquilla de carbono, grupo Shimano 105 de 2x11 velocidades, frenos de disco hidráulicos y ruedas de carbono Giant SLR 2 de 42 mm listas para tubeless. Le caben llantas de hasta 32 mm. Nos queda una sola unidad, en talla S.</p>
      <h3>Giant TCR Advanced Disc 1 KOM: Ultegra para la montaña</h3>
      <p>La misma base de carbono de la TCR, con grupo Shimano Ultegra de 2x11 velocidades y una relación pensada para escalar: platos 50/34 y casete 11-34. Nos queda una sola unidad, en talla S.</p>
      <h3>Giant TCR Advanced Disc 2 KOM: la puerta de entrada al carbono</h3>
      <p>Modelo 2023 con el mismo cuadro de carbono, grupo Shimano 105 de 2x11 velocidades y la misma relación para escalar, platos 50/34 y casete 11-34. Nos queda una unidad en talla S y una en talla M.</p>
      <h3>¿Para quién son?</h3>
      <p>Para quien quiere una bici de carbono para entrenar en serio, hacer gran fondos y competir. La Pro Disc 2 trae ruedas de carbono desde el primer día; las KOM traen una relación más suave para subir, con Ultegra en la Disc 1 y 105 en la Disc 2. Si buscas una posición más relajada para fondos largos, mira la <a href="/wilier-medellin">Wilier Garda</a>, y también <a href="/colnago-medellin">Colnago</a>, <a href="/pinarello-medellin">Pinarello</a> y <a href="/orbea-medellin">Orbea</a>.</p>
      <h3>Tallas Giant</h3>
      <p>Son últimas unidades: la Pro Disc 2 y la Disc 1 KOM en talla S (165 a 175 cm de estatura aproximadamente), y la Disc 2 KOM en tallas S y M (171 a 181 cm). En la página de cada modelo están las medidas, y con el bike fit Retül confirmamos que la talla te sirve.</p>""",
       porque=FIT_BICI,
       faqs=[("¿Dónde comprar una bicicleta Giant en Medellín?", "En Veloce, en el Mall Campestre Drive Inn, El Poblado (Calle 16A Sur #32B-38, Local 101). Escríbenos por WhatsApp al +57 305 245 1204."),
             ("¿Qué talla de Giant TCR necesito?", "Son últimas unidades: la TCR Advanced Pro Disc 2 y la Disc 1 KOM en talla S (165 a 175 cm de estatura aproximadamente), y la Disc 2 KOM en tallas S y M (171 a 181 cm). Con el bike fit Retül confirmamos que la talla te sirve."),
             ("¿La bicicleta incluye bike fit?", "Sí. Toda bicicleta de más de $8.000.000 que compres en Veloce incluye bike fit Retül gratis."),
             ("¿Envían bicicletas Giant a otras ciudades?", "Sí. Hacemos envíos a toda Colombia, gratis en compras desde $399.000.")]),
  dict(slug="cascos-abus-medellin", marca="ABUS", miga="Cascos ABUS", corto="Cascos alemanes de ruta y gravel.",
       title="Cascos ABUS en Medellín · AirBreaker y StormChaser | Veloce",
       desc="Cascos ABUS en Medellín con precios en pesos: AirBreaker, StormChaser y Viantor para ruta y gravel. Tallas S, M y L. Tienda en El Poblado. Pide por WhatsApp.",
       h1="Cascos ABUS<br>en Medellín.", og="img/productos/abus-airbreaker-morado-1.jpg",
       intro="Cascos de ruta y gravel de la marca alemana ABUS: AirBreaker, StormChaser y Viantor, en nuestra tienda de El Poblado.",
       cta="Pedir mi casco ABUS", cta_msg="Hola Veloce, me interesa un casco ABUS. ¿Qué modelos, colores y tallas tienen?",
       titulo_prod="Cascos ABUS.", titulo_det="Cada casco ABUS en detalle", sin_prod="",
       cuerpo="""      <h2>¿Por qué un casco de bicicleta ABUS?</h2>
      <p>ABUS es una marca alemana con cerca de cien años haciendo productos de seguridad. Sus cascos de ciclismo se usan en el pelotón profesional y se reconocen por ser livianos, muy ventilados y cómodos para rodar muchas horas.</p>
      <h3>¿Cuál casco ABUS elegir?</h3>
      <ul>
        <li><b>AirBreaker:</b> el tope de gama para ruta, muy ventilado y aerodinámico, desde 200 g.</li>
        <li><b>StormChaser:</b> el todoterreno para ruta, gravel y ciclocross, liviano y fresco.</li>
        <li><b>Viantor:</b> el casco de ruta para empezar con tecnología de la gama de carreras.</li>
      </ul>
      <h3>Tecnología ABUS</h3>
      <p>Los tres llevan el refuerzo ActiCage, una estructura integrada en el casco que permite aberturas de ventilación grandes sin sacrificar seguridad, y el ajuste Zoom Ace, una rueda en la nuca de regulación fina. Todos son compatibles con cola de caballo.</p>
      <h3>Tallas</h3>
      <p>Vienen en tallas S, M y L. Se mide el contorno de la cabeza un poco por encima de las cejas; en la página de cada casco está la medida de cada talla. Lo mejor es venir a la tienda y probártelo.</p>
      <p>Recuerda que un casco se debe cambiar después de un golpe fuerte, aunque por fuera se vea bien. Si buscas otras opciones, mira también los <a href="/cascos-kask-medellin">cascos Kask</a>.</p>""",
       porque='        <li><b>Te ayudamos con la talla:</b> ven a la tienda y pruébate el casco antes de llevarlo.</li>',
       faqs=[("¿Dónde comprar cascos ABUS en Medellín?", "En Veloce, en el Mall Campestre Drive Inn, El Poblado. También puedes pedirlo por WhatsApp al +57 305 245 1204."),
             ("¿Qué talla de casco ABUS necesito?", "Se mide el contorno de la cabeza un poco por encima de las cejas. En la página de cada casco está la medida de cada talla. Lo mejor es venir a la tienda y probártelo, o escríbenos y te ayudamos."),
             ("¿Cuál es el mejor casco ABUS para ruta?", "El AirBreaker es el tope de gama, muy ventilado y aerodinámico. El StormChaser es más versátil y sirve también para gravel, y el Viantor es la opción para empezar."),
             ("¿Envían cascos ABUS a otras ciudades?", "Sí. Hacemos envíos a toda Colombia, gratis en compras desde $399.000.")]),
  dict(slug="xxf-medellin", marca="XXF", miga="XXF", corto="Maletas y racks para transportar tu bici.",
       title="XXF en Medellín · Maleta y rack para bicicleta | Veloce",
       desc="XXF en Medellín: maleta semirrígida para viajar en avión con tu bicicleta y rack portabicicletas para el platón de la camioneta. Tienda en El Poblado.",
       h1="XXF<br>en Medellín.", og="img/productos/maleta-xxf-1.jpg",
       intro="Accesorios para llevar tu bicicleta a donde vayas: la maleta para viajar en avión y el rack para el platón de la camioneta.",
       cta="Preguntar por XXF", cta_msg="Hola Veloce, me interesan los productos XXF. ¿Qué tienen disponible?",
       titulo_prod="Productos XXF.", titulo_det="Cada producto XXF en detalle", sin_prod="",
       cuerpo="""      <h2>XXF: lleva tu bici protegida</h2>
      <p>XXF hace accesorios para transportar la bicicleta sin que se golpee ni se raye, ya sea en un vuelo o en la camioneta camino a la salida del fin de semana.</p>
      <h3>¿Qué necesitas?</h3>
      <ul>
        <li><b>Para viajar en avión o bus:</b> la maleta semirrígida con ruedas protege el marco y las ruedas en compartimientos separados.</li>
        <li><b>Para la camioneta de platón:</b> el rack acolchado va sobre la compuerta y permite llevar varias bicicletas sin desarmarlas.</li>
      </ul>
      <h3>¿Viajas con tu bici?</h3>
      <p>En nuestro <a href="/taller-de-bicicletas-medellin">taller</a> te ayudamos a desarmar y empacar la bicicleta antes del viaje, y a armarla y revisarla cuando regreses.</p>""",
       porque='        <li><b>Te ayudamos a empacar:</b> en el taller desarmamos, empacamos y armamos tu bici. <a href="/taller-de-bicicletas-medellin">Ver el taller</a>.</li>',
       faqs=[("¿Dónde comprar productos XXF en Medellín?", "En Veloce, en el Mall Campestre Drive Inn, El Poblado. También puedes pedirlos por WhatsApp al +57 305 245 1204."),
             ("¿La maleta XXF sirve para mi bicicleta?", "Sirve para bicicletas de ruta 700c y MTB de 26 y 27,5 pulgadas. Escríbenos con el modelo y la talla de tu bici y te confirmamos."),
             ("¿El rack XXF sirve para mi camioneta?", "Mide 130 cm de largo y va sobre la compuerta del platón. Revisa el ancho de la compuerta de tu camioneta o escríbenos y te ayudamos."),
             ("¿Envían productos XXF a otras ciudades?", "Sí. Hacemos envíos a toda Colombia, gratis en compras desde $399.000.")]),
  dict(slug="lezyne-medellin", marca="Lezyne", miga="Lezyne", corto="Bombas, herramientas y bolsas.",
       title="Lezyne en Medellín · Bombas, herramientas y bolsas | Veloce",
       desc="Lezyne en Medellín: bomba de piso Macro HV, multiherramientas RAP II 8 y V PRO 11, bolsas Caddy, luces traseras y más, en pesos.",
       h1="Lezyne<br>en Medellín.", og="img/productos/lezyne-macro-hv-1.jpg",
       intro="Bombas resistentes y herramientas compactas para mantener tu bici a punto, en nuestra tienda de El Poblado.",
       cta="Preguntar por Lezyne", cta_msg="Hola Veloce, me interesan los productos Lezyne. ¿Qué tienen disponible?",
       titulo_prod="Productos Lezyne.", titulo_det="Cada producto Lezyne en detalle", sin_prod="",
       cuerpo="""      <h2>Lezyne: bombas que duran</h2>
      <p>Lezyne es conocida por sus bombas bien construidas, con cilindros metálicos y piezas que se pueden reparar, así que no tienes que cambiarlas cada temporada.</p>
      <h3>Macro HV Floor Drive: alto volumen</h3>
      <p>Mueve mucho aire en cada bombeo, ideal para llantas anchas de MTB, gravel, ciudad y ruta tubeless. Llega hasta 100 psi y tiene manómetro grande y cabezal para válvulas Presta y Schrader.</p>
      <h3>RAP II 8: la herramienta para el bolsillo</h3>
      <p>Ocho funciones en 89 g: llaves Allen de 2,5 a 6 mm, Torx T10 y T25 y destornillador de cruz, con puntas largas anticorrosión. Lo que necesitas para los ajustes en la ruta.</p>
      <h3>V PRO 11: más funciones para ruta y MTB</h3>
      <p>Once funciones en 93 g: suma la llave Allen de 2 y de 8 mm y el Torx T30 a lo que trae la RAP II 8. Si quieres una sola herramienta que lo resuelva casi todo, esta es la opción.</p>
      <h3>Stick+ Drive: que te vean</h3>
      <p>Luz trasera de 40 lúmenes con visibilidad de 270°, modo de destello para el día y carga USB directa sin cable. Pesa 28 g y resiste la lluvia.</p>
      <p>¿Quieres más potencia? La KTV Drive Pro+ llega a 150 lúmenes, con seis modos y hasta 20 horas de batería.</p>
      <h3>Pocket Torque Drive: el torque exacto</h3>
      <p>Torquímetro de bolsillo de 2 a 6 Nm con seis puntas y estuche. Si tu bici tiene piezas de carbono, es la forma segura de apretar manubrio, potencia y tija sin dañarlas.</p>
      <h3>Road Caddy: lleva todo bajo el sillín</h3>
      <p>Una bolsa compacta de 71,5 g que se instala con una sola correa de velcro, con cremallera impermeable y apertura amplia. Guarda ahí tu multiherramienta, la cámara de repuesto y los desmontadores.</p>
      <h3>¿Road Caddy o M-Caddy?</h3>
      <p>La Road Caddy es la más sencilla y compacta, con un solo compartimento. La M-Caddy es un poco más grande (0,4 litros) y tiene bolsillos organizadores y un compartimento aparte para la multiherramienta o el celular.</p>
      <h3>Pocket Organizer: el bolsillo ordenado</h3>
      <p>Si prefieres llevar todo en el maillot, esta cartera de 50 g tiene un lugar para la multiherramienta, el CO2, las tarjetas y el efectivo, con cierre impermeable.</p>
      <h3>Flow Cage SL: portabidón de carga lateral</h3>
      <p>El bidón entra y sale por un lado, ideal para cuadros pequeños o de doble suspensión donde no cabe sacarlo hacia arriba.</p>
      <h3>Flow Caddy: todo en el portabidón</h3>
      <p>Un contenedor rígido con tapa de rosca resistente al agua que va en el portabidón. Ideal si no quieres bolsas en la bici.</p>
      <h3>Energy Caddy XL: la comida a mano</h3>
      <p>Bolsa de 0,8 litros para el tubo superior, con compartimento impermeable. Lleva geles, barras y el celular al alcance para fondos largos, gravel y bikepacking.</p>
      <p>Si buscas algo más aerodinámico, la Aero Energy Caddy tiene 0,7 litros, es resistente al agua y además se puede atornillar al tubo superior. Pensada para triatlón y gravel.</p>
      <h3>Pocket Drive HV: la bomba para la salida</h3>
      <p>Bomba de mano de 93 g y alto volumen, hasta 90 psi, con manguera flexible para Presta y Schrader y soporte para el marco. La compañera ideal de la multiherramienta.</p>
      <h3>¿Qué presión usar?</h3>
      <p>Depende del ancho de la llanta, tu peso y el terreno. En nuestro <a href="/taller-de-bicicletas-medellin">taller</a> te ayudamos a encontrar la presión correcta para tu bici.</p>""",
       porque='        <li><b>Te asesoramos con la presión:</b> te decimos qué presión usar según tu bici, tus llantas y tu peso.</li>',
       faqs=[("¿Dónde comprar una bomba Lezyne en Medellín?", "En Veloce, en el Mall Campestre Drive Inn, El Poblado. También puedes pedirla por WhatsApp al +57 305 245 1204."),
             ("¿La Macro HV sirve para bicicleta de ruta?", "Llega hasta 100 psi, suficiente para ruta tubeless y llantas de 28 mm o más. Si usas presiones más altas con neumático de cámara, escríbenos y te recomendamos la mejor opción."),
             ("¿Sirve para válvulas Presta y Schrader?", "Sí. Su cabezal ABS abatible funciona con las dos."),
             ("¿Envían productos Lezyne a otras ciudades?", "Sí. Hacemos envíos a toda Colombia, gratis en compras desde $399.000; por debajo de ese valor el envío cuesta $15.000.")]),
  dict(slug="zwift-medellin", marca="Zwift", extra_marcas=[], miga="Zwift", corto="Marco Zwift Ride para entrenar en casa.",
       title="Zwift Ride en Medellín · Marco inteligente | Veloce",
       desc="Zwift Ride en Medellín: marco inteligente para simulador con mandos y cambios virtuales, ajustable a cualquier estatura. Funciona con el KICKR CORE 2.",
       h1="Zwift<br>en Medellín.", og="img/productos/zwift-ride-1.jpg",
       intro="El marco Zwift Ride convierte tu simulador en una bici fija siempre lista para toda la familia. Conócelo en nuestra tienda de El Poblado.",
       cta="Preguntar por Zwift Ride", cta_msg="Hola Veloce, me interesa el marco Zwift Ride. ¿Lo tienen disponible?",
       titulo_prod="Productos Zwift.", titulo_det="El Zwift Ride en detalle", sin_prod="",
       cuerpo="""      <h2>Zwift Ride: tu bici de entrenamiento en casa</h2>
      <p>Con el marco Zwift Ride no tienes que montar y desmontar tu bicicleta cada vez que entrenas. Se ajusta en segundos a distintas estaturas y en el manillar tiene mandos para hacer cambios virtuales, girar y moverte por Zwift sin soltar las manos.</p>
      <h3>¿Qué necesito para usarlo?</h3>
      <p>El Zwift Ride es solo el marco: necesitas un simulador Zwift Ready o compatible con Zwift Cog. Funciona con el <a href="/producto/wahoo-kickr-core-2">Wahoo KICKR CORE 2</a> que también tenemos, y en nuestro <a href="/taller-de-bicicletas-medellin">taller</a> te lo dejamos armado.</p>
      <h3>Completa tu espacio de entrenamiento</h3>
      <p>Mira también el tapete y la mesa KICKR en nuestra página de <a href="/wahoo-medellin">Wahoo</a>.</p>""",
       porque='        <li><b>Te lo entregamos armado:</b> instalamos el marco sobre tu simulador y lo dejamos listo para entrenar.</li>',
       faqs=[("¿Dónde comprar el Zwift Ride en Medellín?", "En Veloce, en el Mall Campestre Drive Inn, El Poblado. También puedes pedirlo por WhatsApp al +57 305 245 1204."),
             ("¿El Zwift Ride incluye el simulador?", "No. Es solo el marco; necesitas un simulador Zwift Ready o compatible con Zwift Cog, como el Wahoo KICKR CORE 2."),
             ("¿Para qué estaturas sirve?", "La altura del sillín se ajusta de 60 a 87 cm, así que lo puede usar casi toda la familia. El peso máximo del ciclista es 120 kg."),
             ("¿Envían el Zwift Ride a otras ciudades?", "Sí. Hacemos envíos a toda Colombia, gratis en compras desde $399.000.")]),  dict(slug="winner-medellin", marca="Winner", extra_marcas=[], miga="Winner", corto="Pantalonetas de ciclismo.",
       title="Winner en Medellín · Pantalonetas de ciclismo | Veloce",
       desc="Pantalonetas de ciclismo Winner en Medellín para hombre y mujer: Deluxe sin costuras con badana italiana e Hibrid. Tienda en El Poblado.",
       h1="Winner<br>en Medellín.", og="img/productos/winner-deluxe-negro.jpg",
       intro="Pantalonetas de ciclismo cómodas para rodadas largas, en nuestra tienda de El Poblado.",
       cta="Preguntar por Winner", cta_msg="Hola Veloce, me interesan las pantalonetas Winner. ¿Qué tallas y colores tienen?",
       titulo_prod="Productos Winner.", titulo_det="Cada producto Winner en detalle", sin_prod="",
       cuerpo="""      <h2>Winner: comodidad para rodar horas</h2>
      <p>La pantaloneta Winner Deluxe sin costuras usa tela de alta compresión y badana italiana pensada para rodadas de hasta 8 horas.</p>
      <h3>¿Deluxe o Hibrid?</h3>
      <p>La Deluxe no tiene costuras y lleva badana italiana para hasta 8 horas. La Hibrid usa costuras planas y badana nacional para hasta 7 horas, a un precio más económico.</p>
      <p>La Deluxe sin costuras también viene en versión para mujer, en tallas S a L y 15 colores.</p>
      <h3>¿Qué talla elijo?</h3>
      <p>Viene en tallas S a 2XL. Escríbenos con tu estatura y tu peso y te ayudamos a elegir; también puedes medírtela en la tienda.</p>""",
       porque='        <li><b>Te ayudamos con la talla:</b> te asesoramos según tu estatura y tu peso, o te la mides en la tienda.</li>',
       faqs=[("¿Dónde comprar pantalonetas Winner en Medellín?", "En Veloce, en el Mall Campestre Drive Inn, El Poblado. También puedes pedirla por WhatsApp al +57 305 245 1204."),
             ("¿Cuánto dura la badana?", "La badana italiana de la Deluxe está pensada para rodadas de hasta 8 horas."),
             ("¿Qué colores tienen?", "La Deluxe viene en 15 colores. Escríbenos para confirmar la disponibilidad de tu color y tu talla."),
             ("¿Para qué edad es la Pushbike Extreme 12?", "Para niños y niñas de 2 a 5 años. Viene en naranja, azul índigo, verde limón, lila y rojo cereza."),
             ("¿Envían a otras ciudades?", "Sí. Hacemos envíos a toda Colombia, gratis en compras desde $399.000; por debajo de ese valor el envío cuesta $15.000.")]),
  dict(slug="berria-medellin", marca="Berria", extra_marcas=[], miga="Berria", corto="Bicicletas de montaña.",
       title="Bicicletas Berria en Medellín · MTB Taurus | Veloce",
       desc="Bicicletas Berria en Medellín: MTB Taurus S100 rin 29 con SRAM Eagle de 12 velocidades y RockShox. Tienda en El Poblado y envíos a toda Colombia.",
       h1="Berria<br>en Medellín.", og="img/productos/berria-taurus-azul-1.jpg",
       intro="Bicicletas de montaña de la marca española Berria, con buenos componentes a un precio justo, en nuestra tienda de El Poblado.",
       cta="Preguntar por Berria", cta_msg="Hola Veloce, me interesan las bicicletas Berria. ¿Qué tienen disponible?",
       titulo_prod="Bicicletas Berria.", titulo_det="Cada bicicleta Berria en detalle", sin_prod="",
       cuerpo="""      <h2>Berria Taurus S100: MTB rin 29 de 12 velocidades</h2>
      <p>Marco de aluminio 6061 hidroformado con cableado interno, suspensión RockShox Recon RL de 100 mm con bloqueo en el manubrio, transmisión SRAM Eagle de 12 velocidades con casete 11-50 y frenos hidráulicos Shimano. Rueda sobre rines Mavic listos para tubeless con llantas Maxxis Rekon. Para entrenar, para empezar a competir en XCO y para las rutas largas.</p>
      <h3>¿Qué talla necesito?</h3>
      <p>Según la tabla de Berria: XS de 150 a 160 cm, S de 160 a 170 cm, M de 170 a 180 cm y L de 180 a 190 cm de estatura. Si tienes dudas, escríbenos y te ayudamos a elegir.</p>
      <h3>La dejamos lista</h3>
      <p>En nuestro <a href="/taller-de-bicicletas-medellin">taller</a> armamos y ajustamos la bicicleta antes de entregarla.</p>""",
       porque='        <li><b>Te la entregamos armada:</b> la dejamos ajustada y lista para rodar.</li>',
       faqs=[("¿Dónde comprar bicicletas Berria en Medellín?", "En Veloce, en el Mall Campestre Drive Inn, El Poblado. También puedes pedirla por WhatsApp al +57 305 245 1204."),
             ("¿Cuánto cuesta la Berria Taurus S100?", "$3.990.000, armada y ajustada. Puedes pagar a cuotas con tu tarjeta de crédito."),
             ("¿Qué tallas tiene la Berria Taurus?", "XS, S, M y L, para ciclistas de 150 a 190 cm. Escríbenos con tu estatura para confirmar disponibilidad."),
             ("¿Envían la Berria Taurus a otras ciudades?", "Sí. Hacemos envíos a toda Colombia, gratis en compras desde $399.000.")]),
  dict(slug="gw-medellin", marca="GW", extra_marcas=[], miga="GW", corto="Bicicletas MTB e infantiles.",
       title="Bicicletas GW en Medellín · MTB e infantiles | Veloce",
       desc="Bicicletas GW en Medellín: MTB Monkey 29, Falcon 29, Falcon 24 y Falcon 20, e infantiles Joy 16, Joy 20 y Pushbike. Tienda en El Poblado.",
       h1="GW<br>en Medellín.", og="img/productos/gw-joy-20-naranja.jpg",
       intro="Bicicletas de montaña para empezar y bicicletas para los más pequeños de la casa, listas para rodar, en nuestra tienda de El Poblado.",
       cta="Preguntar por GW", cta_msg="Hola Veloce, me interesan las bicicletas GW. ¿Qué tienen disponible?",
       titulo_prod="Bicicletas GW.", titulo_det="Cada bicicleta GW en detalle", sin_prod="",
       cuerpo="""      <h2>GW Monkey 29: para empezar en la montaña</h2>
      <p>MTB rin 29 con marco de aluminio 6061, 21 velocidades y frenos de disco mecánicos. Una bicicleta de buen precio para quienes empiezan en la montaña o se mueven por la ciudad, en tallas 13, 15, 17 y 19.</p>
      <h2>GW Falcon 29: 24 velocidades y suspensión</h2>
      <p>MTB rin 29 con marco de aluminio, suspensión delantera, 24 velocidades (3x8) y frenos de disco mecánicos, para rodar cómodo en la ciudad y en caminos destapados. En tallas 15, 17 y 19.</p>
      <h2>GW Falcon 24: su primera MTB con cambios</h2>
      <p>Cuadro de aluminio, suspensión delantera, 24 velocidades Shimano (3x8) y frenos de disco mecánicos, en rin 24 y seis colores. Para niños y jóvenes desde 1,35 m de estatura, más o menos de 9 a 11 años.</p>
      <h2>GW Falcon 20: MTB en rin 20</h2>
      <p>Cuadro de aluminio, suspensión de 80 mm, 8 velocidades y frenos de disco mecánicos, en rin 20 con llantas de 20 x 2.1. Para entrar al mundo del MTB a buen precio.</p>
      <h2>GW Joy 16 y Joy 20: la primera bici de verdad</h2>
      <p>Marco de magnesio y frenos de disco, en rin 16 para niños de 3 a 6 años o en rin 20. Traen rueditas de entrenamiento, canasta, guardabarros, timbre y protector de cadena, así que sale de la tienda lista para rodar.</p>
      <h2>GW Pushbike Elite y Extreme: aprender equilibrio</h2>
      <p>Bicicletas de impulso sin pedales en rin 12 y marco de magnesio. La Extreme, para niños de 2 a 5 años, pesa 3,7 kg; la Elite suma tenedor de magnesio y rines de aluminio, y baja a unos 3 kg. Son la mejor forma de aprender a mantener el equilibrio antes de pasar a los pedales.</p>
      <h3>¿Qué tamaño necesito?</h3>
      <p>Según la tabla de GW: rin 12 desde 0,85 m de estatura, rin 16 de 0,90 a 1,10 m, rin 20 desde 1,20 m y rin 24 desde 1,35 m. Si tienes dudas, tráenos al niño o escríbenos con su estatura.</p>
      <h3>La dejamos lista</h3>
      <p>En nuestro <a href="/taller-de-bicicletas-medellin">taller</a> armamos y ajustamos la bicicleta antes de entregarla.</p>""",
       porque='        <li><b>Te la entregamos armada:</b> la dejamos ajustada y lista para rodar.</li>',
       faqs=[("¿Dónde comprar bicicletas GW en Medellín?", "En Veloce, en el Mall Campestre Drive Inn, El Poblado. También puedes pedirla por WhatsApp al +57 305 245 1204."),
             ("¿La GW Joy 20 trae rueditas?", "Sí. Incluye rueditas de entrenamiento, canasta, guardabarros, timbre y protector de cadena."),
             ("¿Qué colores tiene la Joy 20?", "Naranja neón, verde neón, rojo neón, gris dark, fucsia mora, morado uva y azul francés. Escríbenos para confirmar disponibilidad."),
             ("¿Qué diferencia hay entre la Pushbike Elite y la Extreme?", "La Elite tiene tenedor de magnesio, rines, manubrio y tija de aluminio y pesa unos 3 kg. La Extreme tiene tenedor y rines de acero y pesa unos 3,7 kg."),
             ("¿Qué tallas tiene la GW Monkey 29?", "Tallas 13, 15, 17 y 19. Escríbenos con tu estatura y te ayudamos a elegir."),
             ("¿Qué tallas tiene la GW Falcon 29?", "Tallas 15, 17 y 19. Escríbenos con tu estatura y te ayudamos a elegir."),
             ("¿Para qué edad es la GW Falcon 24?", "Según la tabla de GW, el rin 24 es para niños desde 1,35 m de estatura, más o menos de 9 a 11 años. Escríbenos con la estatura y te confirmamos."),
             ("¿Para qué edad es la GW Joy 16?", "Para niños y niñas de 3 a 6 años, con estaturas entre 90 cm y 1,10 m. Trae rueditas, canasta, guardabarros y timbre."),
             ("¿Envían a otras ciudades?", "Sí. Hacemos envíos a toda Colombia, gratis en compras desde $399.000.")]),
]

OUTLET = dict(slug="outlet", marca="Outlet", filtro="outlet", miga="Outlet", corto="Últimas unidades con grandes rebajas.",
       title="Outlet Veloce Medellín · Giant y ABUS hasta 40 % menos",
       desc="Outlet de Veloce en Medellín: últimas unidades de bicicletas Giant TCR de carbono y cascos ABUS con hasta 40 % de descuento. Hasta agotar existencias.",
       h1="Outlet<br>Veloce.", og="img/productos/giant-tcr-pro-2-1.jpg",
       intro="Últimas unidades en liquidación, con hasta 40 % de descuento. Bicicletas de ruta de carbono y cascos nuevos, con garantía. Cuando se acaban, se acaban.",
       cta="Preguntar por el outlet", cta_msg="Hola Veloce, me interesa un producto del outlet. ¿Qué tienen disponible?",
       titulo_prod="En liquidación.", titulo_det="Cada producto del outlet, en detalle", sin_prod="",
       cuerpo="""      <h2>¿Qué es el outlet de Veloce?</h2>
      <p>Es la zona de grandes rebajas de la tienda: productos nuevos, de últimas unidades o de colecciones anteriores, que liquidamos con descuentos de hasta el 40 % para hacerle espacio a lo que llega. No son productos usados ni de segunda.</p>
      <h3>Lo que debes saber</h3>
      <ul>
        <li><b>Son pocas unidades.</b> En las bicicletas queda una por talla; antes de venir o de pagar, escríbenos para confirmar que sigue disponible.</li>
        <li><b>Revisa la talla.</b> En la página de cada producto están las tallas que quedan y sus medidas. Si tienes dudas, te ayudamos por WhatsApp o en la tienda.</li>
        <li><b>Productos nuevos y con garantía,</b> igual que el resto del catálogo.</li>
        <li><b>El precio de outlet aplica para cualquier medio de pago</b> (efectivo, transferencia y tarjetas de crédito o débito) y se mantiene hasta agotar existencias.</li>
      </ul>""",
       porque=FIT_BICI,
       faqs=[("¿Los productos del outlet son nuevos?", "Sí. Son productos nuevos, de últimas unidades o de colecciones anteriores. No son usados ni de segunda."),
             ("¿El precio del outlet aplica con tarjeta?", "Sí. El precio de outlet aplica para cualquier medio de pago: efectivo, transferencia y tarjetas de crédito o débito."),
             ("¿Hasta cuándo duran los precios del outlet?", "Hasta agotar existencias. Como son últimas unidades, escríbenos por WhatsApp para confirmar disponibilidad antes de venir."),
             ("¿Qué tallas quedan de las bicicletas del outlet?", "En la página de cada bicicleta están las tallas disponibles y sus medidas. De la mayoría queda una sola unidad por talla."),
             ("¿Las bicicletas del outlet incluyen bike fit?", "Las bicicletas de más de $8.000.000 incluyen bike fit Retül gratis. En cada producto se indica si aplica."),
             ("¿Dónde queda el outlet de Veloce?", "En nuestra tienda del Mall Campestre Drive Inn, El Poblado, Medellín (Calle 16A Sur #32B-38, Local 101). También vendemos por WhatsApp al +57 305 245 1204."),
             ("¿Envían los productos del outlet a otras ciudades?", "Sí. Hacemos envíos a toda Colombia, gratis en compras desde $399.000.")])

if __name__ == "__main__":
    open("outlet.html", "w", encoding="utf-8").write(pagina(OUTLET))
    print("ok outlet", len([p for p in productos if p.get("outlet")]), "productos")
    for m in MARCAS:
        open(f'{m["slug"]}.html', "w", encoding="utf-8").write(pagina(m))
        print("ok", m["slug"], len([p for p in productos if p["marca"] == m["marca"]]), "productos")
