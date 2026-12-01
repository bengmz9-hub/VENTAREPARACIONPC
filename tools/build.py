#!/usr/bin/env python3
"""Genera el sitio estático (HTML) de VRPC en docs/ (carpeta que publica GitHub Pages).
Uso:  python tools/build.py
Fuentes: src/css, src/templates, data/pcs.json y los textos de este script y de tools/legal.py.
Lee las fichas de PC desde local/sitio-antiguo (solo local) la primera vez y deja
los datos en data/pcs.json; después ya no hace falta 'local/'."""
import html, json, re, shutil, struct, sys
from pathlib import Path
from urllib.parse import quote, urljoin
sys.path.insert(0, str(Path(__file__).resolve().parent))
import legal   # textos legales (tools/legal.py)

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "local" / "sitio-antiguo"
PUB = ROOT / "docs"          # sitio publicado (GitHub Pages)
CSS_SRC = ROOT / "src" / "css"
IMG = PUB / "assets" / "img"
TEL = "622 22 97 95"
TEL_LINK = "tel:+34622229795"
WA = "https://wa.me/34622229795"
def wa(texto):
    """Enlace de WhatsApp con el mensaje ya escrito: el cliente solo pulsa enviar y Jose sabe desde dónde le escriben."""
    return f"{WA}?text={quote(texto, safe='')}"
WA_CITA = wa("Hola, quiero pedir cita en el taller.")
MAIL = "info@ventareparacionpc.es"
DIR = "Carrer de les Aigües del Llobregat, 115, interior<br>08906 L'Hospitalet de Llobregat, Barcelona"
MAPS = "https://www.google.com/maps/search/?api=1&query=Carrer+de+les+Aig%C3%BCes+del+Llobregat+115+L%27Hospitalet+de+Llobregat"
FICHA = "https://www.google.com/maps?cid=4350579911193431217"   # ficha de Google Business (sameAs)
E = html.escape

# ---------------------------------------------------------------- SEO
SITE = "https://ventareparacionpc.es"   # dominio definitivo: canonical, sitemap y datos estructurados
INDEXAR = False                         # poner True SOLO el día del lanzamiento (quita el noindex de todas las páginas)
NEGOCIO = "VentaReparacionPC"
CALLE, CP, CIUDAD, PROVINCIA = "Carrer de les Aigües del Llobregat, 115, interior", "08906", "L'Hospitalet de Llobregat", "Barcelona"
# Horario publicado en la web antigua. COMPROBAR que coincide con la ficha de Google Maps antes de lanzar.
HORARIO = (["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"], "10:00", "21:00")
OG_IMG = "assets/img/CAJA-ARGB-7-VENT.---11.webp"
OG_ALT = "PC gaming con caja de cristal y ventiladores ARGB"
# URLs de la web antigua (sitemap de ventareparacionpc.es) -> página nueva. Se generan páginas de redirección.
REDIRECTS = {
    "servicio-tecnico.html": "servicios.html",
    "mantenimiento-pc.html": "servicio/mantenimiento-pc-gaming.html",
    "servicio-de-montaje.html": "servicio/servicio-de-montaje.html",
    "asistencia-remota.html": "servicio/asistencia-remota.html",
    "asesoramiento-compra.html": "servicio/asesoramiento-compra.html",
    "convertir-documentos.html": "servicio/convertir-documentos.html",
    "actualizacion-bios.html": "servicio/actualizacion-bios.html",
    "pc-gaming-amd.html": "pc-gaming.html#amd",
    "pc-gaming-intel.html": "pc-gaming.html#intel",
}
SITEMAP = []   # páginas reales escritas (no redirecciones)

def ld(obj):
    """Bloque JSON-LD (datos estructurados para Google)."""
    return '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False).replace("</", "<\\/") + "</script>"

def negocio_ld():
    return ld({"@context": "https://schema.org", "@type": "LocalBusiness", "@id": SITE + "/#negocio", "name": NEGOCIO,
               "url": SITE + "/", "image": f"{SITE}/{OG_IMG}", "logo": f"{SITE}/assets/img/logo.svg",
               "telephone": "+34" + TEL.replace(" ", ""), "email": MAIL,
               "address": {"@type": "PostalAddress", "streetAddress": CALLE, "postalCode": CP, "addressLocality": CIUDAD,
                           "addressRegion": PROVINCIA, "addressCountry": "ES"},
               "hasMap": MAPS, "sameAs": [FICHA], "areaServed": [CIUDAD, PROVINCIA],
               "openingHoursSpecification": [{"@type": "OpeningHoursSpecification", "dayOfWeek": HORARIO[0], "opens": HORARIO[1], "closes": HORARIO[2]}]})

# ---------------------------------------------------------------- datos de PCs
def load_pcs():
    data = ROOT / "data" / "pcs.json"
    if SRC.exists():
        pcs = []
        for f in sorted(SRC.glob("*r.l*.html")):
            s = f.read_text(encoding="utf-8", errors="ignore")
            body = re.sub(r"<script.*?</script>|<style.*?</style>", "", s[s.find("<body"):], flags=re.S)
            tx = html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", body)))
            desc = re.findall(r'name="description" content="(.*?)"', s)[0]
            desc = desc.replace("Core Ultra 7 225F", "Core Ultra 5 225F")   # error heredado de la web antigua: el 225F es un Core Ultra 5
            price = re.findall(r"Precio sin descuento\s*([\d\.]+) €", tx)[0]
            name = f.stem.rstrip(".")
            # nombre legible a partir del nombre del archivo
            n = name.replace("-", " ").replace("  ", " ")
            n = re.sub(r"\bintel ultra (\d+) (\d+\w*)", r"Intel Ultra \1 \2", n)
            title = re.sub(r"\s+r l\s*$", " R.L.", n.strip(), flags=re.I)
            title = title.replace("ryzen", "Ryzen").replace("rtx", "RTX").replace("rx ", "RX ").replace("intel i5", "Intel i5")
            title = re.sub(r"\b(\d+) (tb|gb)\b", lambda m: f"{m.group(1)} {m.group(2).upper()}", title)
            title = re.sub(r"(\d)(tb|gb)\b", lambda m: f"{m.group(1)} {m.group(2).upper()}", title)
            title = re.sub(r"\b(\d{4}) (ti)\b", r"\1 Ti", title).replace("5060ti", "5060 Ti").replace("5070 ti", "5070 Ti")
            title = title.replace("x3d", "X3D").replace("7600x", "7600X").replace("7700x", "7700X").replace("7800X3D", "7800X3D")
            title = title.replace("7500f g", "7500F G").replace("9700x", "9700X").replace("7900x", "7900X").replace("9950X3D", "9950X3D")
            title = re.sub(r"(?<=\d)(f|kf|k)\b", lambda m: m.group(1).upper(), title)
            title = title.replace("video", "Video").replace(" a RTX", " A RTX").replace("Ti ", "Ti ").strip()
            title = title.replace("R.L.", "R.L.").replace("R.L", "R.L.").replace("R.L..", "R.L.")
            case = [i for i in re.findall(r"images/([^\"']+)", body)
                    if i.split("---")[0].lower().startswith(("antec", "abysm", "nzxt", "caja", "phanteks", "gigabyte-c500", "msi-mag-pano", "msi-mag-forge", "msi-mpg-velox", "600", "danube"))][0]
            if case.upper().startswith('ANTEC-C8---'): case = 'Antec-C8-Full---1--1-.webp'
            title = re.sub(r"\s+r\.?l\.?$", " R.L.", title, flags=re.I)
            title = re.sub(r"RTX(\d)", r"RTX \1", title)
            title = re.sub(r"\bti\b", "Ti", title).replace(" xt", " XT")
            title = re.sub(r"\s+", " ", title)
            pcs.append(dict(slug=re.sub(r"[^a-z0-9]+", "-", f.stem.lower()).strip("-"), old=f.name, title=title,
                            brand="Intel" if "intel" in f.stem.lower() else "AMD",
                            price=price, desc=desc, img=case))
        data.parent.mkdir(exist_ok=True)
        data.write_text(json.dumps(pcs, ensure_ascii=False, indent=1), encoding="utf-8")
    return json.loads(data.read_text(encoding="utf-8"))

# ------------------------------------------------------------------ contenido
SERVICES = [
    # Textos tomados de lo ya publicado (proceso del hero, Pantalla 2 y contacto). Sin portátiles hasta que Jose confirme el alcance.
    dict(slug="reparacion-pc", t="Reparación de PC", d="Fallos de arranque, bloqueos, pantallazos y sobrecalentamiento. Revisión delante de ti y presupuesto sin compromiso.", img="despues.webp", main=True, icon="wrench",
         m="Reparación de ordenadores en L'Hospitalet: revisamos tu equipo delante de ti, localizamos la avería y te damos presupuesto sin compromiso.",
         alt="Interior de un PC Gaming después de una intervención en el taller",
         facts=[("Revisión", "Delante de ti, en el taller"), ("Presupuesto", "Sin compromiso, antes de empezar"), ("Atención", "Con cita previa")],
         p=["Si tu ordenador no arranca, se bloquea, muestra pantallazos o se calienta más de la cuenta, lo revisamos delante de ti para localizar el origen del fallo. Te explicamos qué le ocurre y qué soluciones tiene, y te damos el precio antes de empezar la reparación."],
         incl=["Diagnóstico de fallos de arranque, de placa base y de componentes",
               "Sustitución de componentes dañados",
               "Resolución de problemas de inicio, pantallazos y errores críticos del sistema",
               "Instalación limpia de Windows",
               "Eliminación de virus y malware",
               "Revisión de la refrigeración para evitar sobrecalentamientos"],
         why_t="", why=[],
         steps=["Traes tu equipo y nos cuentas qué le pasa", "Lo revisamos delante de ti", "Te explicamos el origen del problema y las posibles soluciones", "Te damos el presupuesto sin compromiso antes de empezar"],
         note="Atendemos con cita previa en L'Hospitalet. Al pedir cita, ten a mano el modelo del equipo y una descripción de la avería."),
    dict(slug="mantenimiento-pc-gaming", t="Mantenimiento", d="Limpieza interna, pasta térmica y puesta a punto del sistema. Desde 70 € y plazo aproximado desde 24 h.", img="Mantenimiento-PC-Gaming---6.webp", main=True, icon="fan",
         m="Mantenimiento de ordenadores en L'Hospitalet: limpieza interna, pasta térmica nueva, optimización de Windows y drivers. Desde 70 € y con un plazo aproximado desde 24 horas, sin volcar tus datos.",
         alt="Técnico aplicando pasta térmica al procesador durante el mantenimiento de un PC Gaming",
         facts=[("Precio", "Desde 70 €"), ("Plazo", "Desde 24 horas, aproximado"), ("Tus datos", "Sin necesidad de volcarlos")],
         p=["El polvo y la pasta térmica seca suben la temperatura y el ruido, y le quitan rendimiento al equipo. Un mantenimiento preventivo evita averías y le devuelve la fluidez del primer día."],
         incl=["Revisión del hardware, de la fuente de alimentación a la placa base (y BIOS si hace falta)",
               "Limpieza profunda de ventiladores, disipadores y refrigeración líquida o por aire",
               "Pasta térmica nueva en CPU y gráfica, y thermal pads si procede",
               "Optimización de Windows: actualizaciones, archivos del sistema y espacio en disco",
               "Drivers actualizados",
               "Análisis contra virus y malware"],
         why_t="Qué consigues", why=["Más velocidad y menos ruido", "Hardware que dura más al evitar el sobrecalentamiento", "Menos riesgo de averías graves y de quedarte sin ordenador"],
         steps=[], note="El precio se ajusta a cada equipo según sus componentes y te lo damos antes de empezar. Precio mínimo: 70 €. El plazo es orientativo: puede variar según el estado del equipo y la carga de trabajo del taller."),
    dict(slug="actualizacion-pc-gaming", t="Actualización de PC", d="Más RAM, SSD/NVMe o gráfica nueva, con la compatibilidad comprobada.", img="TECNICO-INFORMATICO---10--1-.webp", main=True, icon="chart",
         alt="Técnico informático revisando componentes y cableado dentro de un PC Gaming en el taller",
         facts=[("Presupuesto", "Antes de empezar"), ("Compatibilidad", "Comprobada antes de comprar")],
         p=["Si tu PC ya no rinde como antes, muchas veces basta con cambiar una pieza. Te ayudamos a elegir qué actualizar primero según lo que usas y tu presupuesto."],
         incl=["Ampliación de memoria RAM", "Tarjeta gráfica de nueva generación",
               "Paso de disco duro (HDD) a SSD/NVMe para arrancar y cargar programas mucho más rápido",
               "Diagnóstico y sustitución de componentes dañados"],
         why_t="", why=[],
         steps=["Revisamos tu equipo y lo que necesitas", "Te proponemos piezas compatibles con tu placa, fuente y caja", "Instalamos y probamos", "Comprobamos el rendimiento final"],
         note="Cuéntanos el modelo y para qué lo usas y te orientamos."),
    dict(slug="actualizacion-bios", t="Actualización de BIOS", d="Firmware al día para admitir piezas nuevas y ganar estabilidad. 30 €.", img="Actulizacion-BIOS---2_800x800.webp", icon="wrench",
         m="Actualización de BIOS en L'Hospitalet por 30 €: identificamos tu placa, hacemos copia de seguridad y actualizamos a la última versión oficial estable en un entorno controlado.",
         alt="Portátil mostrando una barra de progreso al 75 % de actualización del sistema, con herramientas de taller alrededor",
         facts=[("Precio", "30 €"), ("Alcance", "De la versión de fábrica a la última estable"), ("Seguridad", "Con copia de seguridad previa")],
         p=["La BIOS (UEFI) es el firmware de tu placa base. Actualizarla es imprescindible para admitir procesadores o memorias más recientes, y además corrige errores y mejora la estabilidad."],
         incl=["Identificación exacta del modelo y de la revisión de la placa", "Copia de seguridad del firmware actual",
               "Actualización a la última versión oficial estable, en un entorno controlado",
               "Ajuste de los parámetros principales de configuración", "Verificación de arranque y estabilidad"],
         why_t="Para qué sirve", why=["Compatibilidad con procesadores y RAM más recientes", "Mejor comunicación entre componentes: más rendimiento y eficiencia", "Corrección de errores y parches de seguridad"],
         steps=[], note="Es un proceso delicado: elegir mal la versión o una interrupción pueden dejar la placa inutilizable. Por eso la identificamos con precisión y lo hacemos nosotros."),
    dict(slug="asistencia-remota", t="Asistencia remota", d="Soluciones de software sin traer el equipo. 30 € la primera hora.", img="Asistencia-Remota---3_800x800.webp", icon="wrench",
         m="Asistencia remota para incidencias de software, sistema, programas y configuración: 30 € la primera hora, conexión segura y sin traer el equipo.",
         alt="Monitor con icono de engranaje y herramientas que representa la asistencia remota",
         facts=[("Precio", "30 € la primera hora"), ("Después", "Tramos de 30 minutos"), ("Necesitas", "Equipo que encienda y conexión a Internet")],
         p=["Resolvemos incidencias de software a distancia mediante una conexión remota cifrada. Tú ves en pantalla todo lo que hacemos."],
         incl=["Incidencias del sistema operativo", "Programas que fallan o no se configuran bien", "Ajustes y configuración del equipo"],
         why_t="", why=[],
         steps=["Nos llamas al 622 22 97 95 y valoramos si se puede resolver a distancia", "Te guiamos para descargar AnyDesk", "Nos das tu ID de conexión por teléfono para autorizar el acceso", "Trabajamos en tu equipo mientras tú lo ves en pantalla"],
         note="Tú mantienes el control en todo momento y puedes cortar la conexión cuando quieras. La primera hora se abona por adelantado para iniciar la sesión."),
    dict(slug="asesoramiento-compra", t="Asesoramiento de compra", d="Configuración equilibrada y compatible, a tu medida. 30 € la hora.", img="ASESORAMIENTO-COMPRA-PC---8.webp", icon="wrench",
         m="Asesoramiento para comprar un PC por piezas en L'Hospitalet: configuración equilibrada y compatible según tu uso y presupuesto. 30 € la hora.",
         alt="Componentes de PC Gaming (placa base, tarjeta gráfica, refrigeración líquida y caja) en banco de taller",
         facts=[("Tarifa", "30 € la hora"), ("Resultado", "Listado de piezas validado"), ("Perfiles", "Ofimática, gaming y creación")],
         p=["Antes de comprar piezas o un equipo, analizamos para qué lo vas a usar y diseñamos una configuración equilibrada, sin cuellos de botella y con todos los componentes compatibles."],
         incl=["Análisis de tu perfil: ofimática, gaming a medida o edición y diseño", "Ajuste al presupuesto con orientación realista por gama",
               "Comprobación de compatibilidad antes de que compres", "Listado de piezas validado técnicamente y listo para adquirir"],
         why_t="Errores que te ahorras", why=["Fuentes de alimentación insuficientes", "Placas incompatibles con el procesador", "Piezas que no caben en la caja"],
         steps=[], note="Orientación por gama: entrada, hasta 500 €; media, de 1.000 a 1.500 €; alta y entusiasta, desde 1.500 €. Si lo prefieres, también montamos el equipo en el taller."),
    dict(slug="servicio-de-montaje", t="Servicio de montaje", d="Montaje, cableado, pruebas de estrés y Windows listo. Desde 70 €.", img="Montaje-PC-Gaming---9.webp", icon="wrench",
         m="Montaje de PC en L'Hospitalet desde 70 €: auditoría de compatibilidad, cableado, pruebas de estrés, BIOS, Windows y drivers, con cita previa.",
         alt="Técnico montando un procesador en la placa base junto a tarjetas gráficas en el taller",
         facts=[("Precio", "Desde 70 €"), ("Pago", "El importe mínimo, por adelantado"), ("Postventa", "Explicación y respaldo técnico")],
         p=["Si ya tienes los componentes, nos encargamos de ensamblarlos y de entregarte el equipo listo para usar."],
         incl=["Auditoría de compatibilidad de todas tus piezas", "Cableado ordenado (cable management) para mejor flujo de aire y estética",
               "Pasta térmica y refrigeración bien aplicadas", "BIOS de la placa actualizada a su última versión",
               "Pruebas de estrés para certificar la estabilidad",
               "Instalación limpia de Windows 10 u 11, drivers oficiales y aplicaciones básicas"],
         why_t="", why=[],
         steps=[], note="El precio final depende de la complejidad: tamaño de la caja, número de ventiladores, tipo de refrigeración… Te explicamos el software instalado y tienes respaldo técnico para las dudas iniciales."),
    dict(slug="convertir-documentos", t="Conversión de documentos", d="Cambiamos de formato documentos, fotos, audio y vídeo.", img="CONVERTIR-DOCUMENTOS---1.webp", icon="wrench",
         alt="Gráfico de conversión de documentos (DOC, PDF, XLS, PPT) y fotos (JPG, PNG, GIF, RAW)",
         facts=[("Formatos", "DOC, PDF, XLS, PPT, JPG, PNG…"), ("Precio", "Consúltanos")],
         p=["Te ayudamos a abrir o cambiar de formato los archivos que no te abren o no puedes enviar tal cual: de PDF a Word, de Word a PDF, de imágenes a JPG o PNG, de vídeo a audio…"],
         incl=["Documentos: PDF, Word (DOC/DOCX), Excel, PowerPoint…", "Imágenes: JPG, PNG, GIF, WEBP, RAW…", "Audio y vídeo: MP3, WAV, MP4, MKV…", "Comprobación del resultado antes de entregarlo"],
         why_t="", why=[],
         steps=[], note='¿Prefieres hacerlo tú? Hay herramientas gratuitas en línea como <a href="https://www.zamzar.com/" rel="noopener nofollow">Zamzar</a>, <a href="https://www.ilovepdf.com/es" rel="noopener nofollow">iLovePDF</a> o <a href="https://www.iloveimg.com/es" rel="noopener nofollow">iLoveIMG</a>; si algo no sale, te ayudamos.'),
]
BLOG = [
    dict(slug="cuando-necesita-mantenimiento-tu-pc-gaming", cat="Mantenimiento", t="¿Cuándo necesita mantenimiento tu PC Gaming?", d="Tres señales que puedes observar mientras juegas y qué información llevar al taller.", img="Mantenimiento-PC-Gaming---6.webp",
         alt="Técnico aplicando pasta térmica al procesador durante el mantenimiento de un PC Gaming",
         sections=[("Fíjate en los cambios", "El polvo visible en los filtros, los ventiladores que hacen más ruido de lo habitual y un equipo que se calienta más con el mismo juego son buenas razones para revisar la refrigeración."),
                   ("Compara en condiciones parecidas", "Anota qué juegos usabas, cuándo empezó el cambio y si pasa siempre o solo después de un rato. Si tienes mediciones de temperatura anteriores, compáralas con el mismo juego y ajustes similares. La temperatura ambiente también influye."),
                   ("¿Limpieza o diagnóstico?", "Una limpieza preventiva puede tener sentido si encuentras polvo acumulado y el equipo funciona bien. Si hay apagados, bloqueos o el ventilador deja de girar, describe el síntoma al pedir cita para que se pueda valorar la causa.")]),
    dict(slug="que-actualizar-primero-en-tu-pc-gaming", cat="Actualizaciones", t="¿Qué actualizar primero en tu PC Gaming?", d="Cómo decidir entre ampliar la RAM, instalar un SSD o cambiar la tarjeta gráfica.", img="Montaje-PC-Gaming---9.webp",
         alt="Técnico instalando componentes en una placa base junto a tarjetas gráficas para actualizar un PC Gaming",
         sections=[("Empieza por el cuello de botella", "Observa qué falla: si tarda en cargar, un SSD puede ayudar; si va justo de memoria al abrir varias cosas, la RAM; si los fotogramas por segundo caen en juegos exigentes, suele ser la gráfica."),
                   ("Comprueba la compatibilidad", "Antes de comprar, revisa tu placa base, la fuente de alimentación y el espacio de la caja. Una pieza potente no sirve si no es compatible con el resto."),
                   ("Pide asesoramiento", "Si dudas, cuéntanos tu equipo y tu presupuesto y te orientamos sobre qué mejora compensa más.")]),
    dict(slug="que-significan-los-led-de-la-placa-base", cat="Diagnóstico", t="¿Qué significan los LED de la placa base?", d="Qué comprobar si una luz de diagnóstico se queda encendida al arrancar.", img="MSI-MAG-B860-TOMAHAWK-WIFI---2_800x800.webp",
         alt="Placa base MSI MAG B860 Tomahawk WiFi con sus ranuras de memoria, socket y conectores",
         sections=[("Busca CPU, DRAM, VGA y BOOT", "Muchas placas tienen cuatro LED de diagnóstico que indican en qué fase se detiene el arranque: procesador, memoria, gráfica o dispositivo de arranque."),
                   ("Qué comprobar primero", "Reasienta la memoria y la gráfica, revisa los cables de alimentación y desconecta lo que no sea imprescindible. Consulta el manual de tu placa para el significado exacto."),
                   ("Cuándo traerlo al taller", "Si el LED sigue encendido tras las comprobaciones básicas, descríbenos qué luz es y qué pasa al arrancar para valorar la causa.")]),
]
NAV = [("index.html", "Inicio"), ("servicios.html", "Servicios"), ("trabajos-realizados.html", "Trabajos realizados"), ("pc-gaming.html", "PC Gaming"), ("blog.html", "Blog"), ("sobre-mi.html", "Sobre mí"), ("contacto.html", "Contacto")]
# Submenús desplegables (hover/teclado en escritorio, botón en móvil)
SUB = {
    "servicios.html": [(f"servicio/{s['slug']}.html", s["t"]) for s in SERVICES] + [("servicios.html", "Ver todos los servicios")],
    "pc-gaming.html": [("pc-gaming.html#todos", "Todos los equipos"), ("pc-gaming.html#amd", "AMD Ryzen"), ("pc-gaming.html#intel", "Intel")],
}

def nav_html(p, active):
    out = []
    for h, t in NAV:
        on = ' class="on" aria-current="page"' if h == active else ""
        a = f'<a href="{p}{h}"{on}>{t}</a>'
        if h in SUB:
            items = "".join(f'<a href="{p}{x}">{y}</a>' for x, y in SUB[h])
            a = f'<div class="has-sub">{a}<button class="sub-t" type="button" aria-expanded="false" aria-label="Mostrar submenú de {t}"></button><div class="sub">{items}</div></div>'
        out.append(a)
    return "".join(out)

ICONS = {
    "cal": '<path d="M7 3v3M17 3v3M4 9h16M5 5h14a1 1 0 0 1 1 1v13a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1z"/>',
    "phone": '<path d="M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a1 1 0 0 1-1 1A15 15 0 0 1 4 5a1 1 0 0 1 1-1z"/>',
    "shield": '<path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/><path d="M9 12l2 2 4-4"/>',
    "doc": '<path d="M7 3h8l4 4v14H7z"/><path d="M14 3v5h5M10 13h6M10 17h6"/>',
    "star": '<path d="M12 3l2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1L3.2 9.5l6.1-.9z"/>',
    "fan": '<circle cx="12" cy="12" r="2"/><path d="M12 10c0-4 1-6 3-6s2 3-1 5M14 12c4 0 6 1 6 3s-3 2-5-1M12 14c0 4-1 6-3 6s-2-3 1-5M10 12c-4 0-6-1-6-3s3-2 5 1"/>',
    "chart": '<path d="M4 20h16M7 16v-5M12 16V8M17 16v-8"/>',
    "wrench": '<path d="M14 6a4 4 0 0 0 5 5l-9 9a2 2 0 0 1-3-3l9-9a4 4 0 0 0-2-2z"/>',
    "pc": '<rect x="6" y="3" width="12" height="18" rx="1"/><circle cx="12" cy="9" r="2"/><path d="M9 16h6"/>',
    "chat": '<path d="M4 5h16v11H9l-5 4z"/>',
    "search": '<circle cx="11" cy="11" r="6"/><path d="M16 16l5 5"/>',
    "pin": '<path d="M12 21s-7-6-7-11a7 7 0 0 1 14 0c0 5-7 11-7 11z"/><circle cx="12" cy="10" r="2.5"/>',
    "alert": '<circle cx="12" cy="12" r="8"/><path d="M12 8v5M12 16v.5"/>',
    "check": '<circle cx="12" cy="12" r="8"/><path d="M8.5 12.5l2.5 2.5 4.5-5"/>',
    "zoom": '<circle cx="10" cy="10" r="5"/><path d="M14 14l5 5"/>',
    "arrow": '<path d="M5 12h14M13 6l6 6-6 6"/>',
    "wa": '<path d="M4 20l1.3-4.2A8 8 0 1 1 8.4 19z"/>',
    "mail": '<path d="M4 6h16a1 1 0 0 1 1 1v10a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1zm0 1l8 6 8-6"/>',
    "sun": '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M4.93 19.07l1.41-1.41M17.66 6.34l1.41-1.41"/>',
    "moon": '<path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/>',
    "copy": '<rect x="9" y="9" width="11" height="11" rx="2"/><path d="M5 15H4a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1h10a1 1 0 0 1 1 1v1"/>',
}
def ic(n, cls=""):
    return f'<svg class="ic {cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{ICONS[n]}</svg>'

def copy_btn_html(target_id, label):
    return (f'<span class="copy"><button type="button" class="copy-btn" command="--copy" commandfor="{E(target_id)}" aria-label="{E(label)}">'
            f'<span class="cp-ic cp-copy">{ic("copy")}</span><span class="cp-ic cp-ok">{ic("check")}</span></button>'
            '<span class="copy-tip" role="status"></span></span>')

# Logotipo vectorial geométrico independiente de fuentes del sistema (usa trazados SVG para VRPC)
LOGO_PATHS = (
    '<path d="M2 5h6.5l4.2 14L17 5h6.2L15.6 25h-6L2 5z" fill="currentColor"/>'
    '<path d="M25 5h12.5c4.6 0 7.5 2.4 7.5 6.4 0 3.1-1.7 5.2-4.5 6l5.2 7.6h-6.6l-4.5-6.8h-3.6V25H25V5zm6 5v4.5h5.8c1.6 0 2.6-.9 2.6-2.2 0-1.4-1-2.3-2.6-2.3H31z" fill="currentColor"/>'
    '<path d="M48 5h12.2c4.8 0 7.8 2.6 7.8 6.8 0 4.3-3 6.9-7.8 6.9H54V25h-6V5zm6 5v4.4h5.6c1.6 0 2.7-.8 2.7-2.2s-1.1-2.2-2.7-2.2H54z" fill="currentColor"/>'
    '<path d="M81 25.5c-6.3 0-10.7-4.3-10.7-10.5S74.7 4.5 81 4.5c4.2 0 7.6 2 9.3 5.3l-5.2 2.5c-.8-1.6-2.2-2.6-4.1-2.6-2.9 0-4.8 2.2-4.8 5.3s1.9 5.3 4.8 5.3c1.9 0 3.4-1 4.2-2.6l5.2 2.4c-1.8 3.4-5.2 5.4-9.4 5.4z" fill="currentColor"/>'
    '<rect x="2" y="30" width="88" height="2.4" rx="1.2" fill="currentColor" opacity=".88"/>'
    '<text x="2" y="40.5" font-family="system-ui,-apple-system,Segoe UI,Arial,sans-serif" font-weight="700" font-size="7.4" letter-spacing="1.05" fill="var(--brand-sub, #0f2a5c)">VENTAREPARACIONPC</text>'
)
BRAND_SVG = f'<svg class="brand-svg" viewBox="0 0 140 42" width="140" height="42" role="img" aria-label="VRPC Ventareparacionpc">{LOGO_PATHS}</svg>'

def asset_img(name):
    src = SRC / "images" / name
    dst = IMG / name
    if src.exists() and not dst.exists():
        shutil.copy(src, dst)
    return f"assets/img/{name}"

_IMG_SIZE = {}
def img_size(name):
    if name not in _IMG_SIZE:
        asset_img(name)
        data = (IMG / name).read_bytes()
        w = h = None
        if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
            chunk = data[12:16]
            if chunk == b"VP8X":
                w = 1 + int.from_bytes(data[24:27], "little")
                h = 1 + int.from_bytes(data[27:30], "little")
            elif chunk == b"VP8 " and data[23:26] == b"\x9d\x01\x2a":
                w = struct.unpack("<H", data[26:28])[0] & 0x3FFF
                h = struct.unpack("<H", data[28:30])[0] & 0x3FFF
            elif chunk == b"VP8L" and data[20] == 0x2F:
                bits = struct.unpack("<I", data[21:25])[0]
                w = (bits & 0x3FFF) + 1
                h = ((bits >> 14) & 0x3FFF) + 1
        elif data[:2] == b"\xff\xd8":
            i = 2
            while i < len(data):
                if data[i] != 0xFF:
                    break
                while i < len(data) and data[i] == 0xFF:
                    i += 1
                if i >= len(data):
                    break
                marker = data[i]
                i += 1
                if marker in (0xD8, 0xD9, 0x01) or (0xD0 <= marker <= 0xD7):
                    continue
                length = struct.unpack(">H", data[i:i + 2])[0]
                if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                    h, w = struct.unpack(">HH", data[i + 3:i + 7])
                    break
                i += length
        elif data[:8] == b"\x89PNG\r\n\x1a\n":
            w, h = struct.unpack(">II", data[16:24])
        _IMG_SIZE[name] = (w, h) if (w and h) else None
    return _IMG_SIZE[name]

def img_dims(name):
    sz = img_size(name)
    return f' width="{sz[0]}" height="{sz[1]}"' if sz else ""

def trim_meta(text, limit=155, min_len=110):
    s = re.sub(r"\s+", " ", text).strip()
    if len(s) <= limit:
        return s
    for m in reversed(list(re.finditer(r"\.\s+", s))):
        end = m.start() + 1
        if min_len <= end <= limit:
            cand = s[:end].rstrip()
            if not re.search(r"(?:^|\s)(?:[A-Za-z]\.|[A-Za-z]\.[A-Za-z]\.)$", cand):
                return cand
    cut = s[:limit + 1]
    sp = cut.rfind(" ")
    cand = (cut[:sp] if sp > 0 else s[:limit]).rstrip(" ,;:+/-")
    while re.search(r"(?:^|\s)(?:[A-Za-z]\.?|de|y|con|en|a|el|la|los|las|para|por|R\.L\.)$", cand, flags=re.I) and " " in cand:
        cand = cand.rsplit(" ", 1)[0].rstrip(" ,;:+/-")
    return cand

# ------------------------------------------------------------------ plantilla
# Carga anticipada (Speculation Rules): prefetch + prerender moderado de enlaces internos sin efectos secundarios.
SPEC_RULES = (
    '<script type="speculationrules">'
    '{"prefetch":[{"where":{"and":[{"href_matches":"/*"},{"not":{"selector_matches":"[rel~=nofollow]"}},{"not":{"href_matches":"/*#*"}}]},"eagerness":"moderate"}],'
    '"prerender":[{"where":{"and":[{"href_matches":"/*"},{"not":{"selector_matches":"[rel~=nofollow]"}},{"not":{"href_matches":"/*#*"}}]},"eagerness":"moderate"}]}'
    '</script>'
)

# Reseñas de Google. Datos a confirmar con Jose antes del lanzamiento (nota/total son los que él indica; la fecha debe ser la de la consulta).
# escribir = enlace de Google para dejar una reseña (https://search.google.com/local/writereview?placeid=...); sin él, el botón no se muestra.
RES = dict(nota="4,9", total="243", fecha="22 de noviembre de 2026", escribir="https://search.google.com/local/writereview?placeid=ChIJLbWfl3GZpBIRsYyi_WBdYDw")
# Reseñas reales copiadas de la ficha de Google, una por elemento: {"texto": "...", "autor": "María G.", "fecha": "octubre 2026", "url": "https://..."}
# Copiadas tal cual de la ficha de Google el 22/11/2026. Las 12 primeras van en la fila de arriba del marquee y las 12 siguientes en la de abajo (todas de 5 estrellas; las fechas son el mes aproximado según el "hace X" de Google; nombres acortados).
RESENAS = [
    {"texto": "Trato excepcional, trabajo increíble. No solo te ayuda con el software sino que te aconseja y te enseña para el futuro. Si se te estropea el pc o quieres cambiar alguna pieza o renovarlo, este es el lugar al que debes ir.",
     "autor": "Ben GS", "fecha": "noviembre 2026"},
    {"texto": "Muy contento con el trabajo realizado. Me montó la PC perfectamente y además me explicó todo con mucha paciencia. Fue muy amable, atento y profesional en todo momento. Se nota que le pone dedicación a su trabajo y que se preocupa por que el cliente quede satisfecho. Sin duda, lo recomiendo y volvería a contar con él.",
     "autor": "Marco Antonio", "fecha": "octubre 2026"},
    {"texto": "Fue todo genial, José vio el problema en mi anterior PC y a partir de ahí buscó la mejor solución adaptándose a los componentes que aún se podían reutilizar, un servicio de 10!",
     "autor": "Marcel N.", "fecha": "octubre 2026"},
    {"texto": "Perfecto trabajo, me solucionó los problemas de calentamiento que tenía mi portátil, pasé de abrir juegos y que se pusiera en 85-90 grados hasta apagarse a tener el mismo juego a 62 grados y evitar llegar a problemas mayores, muy atento y amable, espero no tener más problemas pero si surge algo ya se a quien acudir",
     "autor": "Dark Ghoul", "fecha": "octubre 2026"},
    {"texto": "Lleve mi ordenador porque no encendía correctamente y se calentaba mucho, ahora funciona perfecto, lo ha limpiado y ha cambiado toda la ventilación. Jose es un informático meticuloso y profesional, totalmente recomendado.",
     "autor": "Jan B.", "fecha": "octubre 2026"},
    {"texto": "Servicio de 10, José un profesional en lo suyo, agradable, comprensivo y con ganas de hacer la cosas bien.",
     "autor": "Daniel L.", "fecha": "septiembre 2026"},
    {"texto": "Tenia el PC hecho polvo literalmente, no me funcionaba bien, tambien lo habia montado mal y Jose me ayudo en todo!!! Muy buen profesional, excelente trabajo. Recomiendo encarecidamente que si teneis algun problema con vuestro PC, contacteis con el. Ademas, precios muy competitivos. Y asi quedo mi nuevo PC",
     "autor": "Daniel", "fecha": "agosto 2026"},
    {"texto": "Se me estropeó la refrigeración líquida en pleno agosto y encontré este sitio aquí. He quedado muy satisfecho con los servicios de Jose ya que, además de montarme una nueva refrigeración, le hizo a mi PC una puesta a punto profunda muy necesaria tanto de hardware como de software dejando el ordenador como nuevo. Además me explicó todos los procesos, me hizo muchas recomendaciones y me mantuvo informado todo el tiempo. Muy grande! Muchas gracias, Jose!",
     "autor": "Joan A.", "fecha": "agosto 2026"},
    {"texto": "El técnico de 'venta reparación pc', es un informático sagaz y experimentado; no tardó nada en detectar un problema complejo de un ordenador bastante maltratado y lo dejó como nuevo intentando ajustar el precio al máximo. Gracias Jose!",
     "autor": "Señor V", "fecha": "agosto 2026"},
    {"texto": "Lleve mi torre para un servicio de limpieza y mantenimiento, asi como realizar un cambio de refrigeración por aire a líquido, terminando con un servicio muy satisfactorio y recomendable. Estuve informado durante todo el proceso de todo lo que se iba realizando, con buenas explicaciones y fotos. El resultado fue una torre mucho mas optimizada y fluida que incluso estando nueva, tanto a nivel software como hardware. Sin duda, es un servicio 100% recomendado y que voy a repetir con mi ordenador portátil. Vuestros PC están bien cuidados en estas manos y pongo la mano en el fuego, que si necesitais de mantenimiento o asesoramiento, este es el mejor lugar al que he acudido.",
     "autor": "Francisco D.", "fecha": "julio 2026"},
    {"texto": "Excelente servicio y rapidez. Llevé mi ordenador a reparar y en solo dos días ya lo tenía de vuelta como nuevo. El trato ha sido impecable y el trabajo de diez. Estoy muy contento con el resultado. Sin duda lo recomiendo al 100% si buscas a alguien profesional, de confianza y eficaz. ¡Muchas gracias!",
     "autor": "Pauete2004", "fecha": "julio 2026"},
    {"texto": "Le lleve mi ordenador a José para que le hiciera un chequeo ya que al jugar a videojuegos tenía bajadas de FPS. Rápidamente vio lo que le pasaba, hacia ruido la refrigeración líquida, el ordenador estaba bastante sucio por dentro y los thermales estaban pasados. Me puso el ordenador a punto, y ahora mismo va genial. 100% recomendable.",
     "autor": "Aimar A.", "fecha": "abril 2026"},
    {"texto": "Servicio express(1 día desde el primer contacto hasta que el portátil fue arreglado). Conocimiento real aplicado a cualquier tecnología, en mi caso, portátil gaming. Recomendado al máximo.",
     "autor": "Giovanni G.", "fecha": "agosto 2026"},
    {"texto": "El ordenador de mi hijo no funcionaba bien,vimos reseñas de José y le llamamos ,nos atendió de maravilla ,nos dió cita enseguida ,revisó minuciosamente el ordenador y nos explicó a mi ,a mí marido y a mi hijo ,paso por paso todo el proceso ,instalo Windows, me soluciono el tema de un virus que tenía el pc y me volvió a colocar la refrigeración líquida, que por cierto mi anterior técnico me montó mal ,en resumen lo puso a punto ,es un técnico que recomiendo100x100,Gracias Jose volveremos sin duda .",
     "autor": "Luis R.", "fecha": "septiembre 2026"},
    {"texto": "Fui a VRPC porque no me encendía el ordenador y me daba un error antes de llegar al escritorio, pensaba que el ordenador estaba para tirar, pero entonces, Jose, se puso manos a la obra y en cuestión de 24h ya tenía el ordenador como cuando lo compré. Me realizó un formateo + puesta a punto de actualizaciónes, tanto de windows como de la Bios, me hizo una limpieza exhausta desmontando el ordenador pieza por pieza y buscando en los recobecos mas escondidos para quitar el polvo. Sin duda un trabajo de 10. Si tengo alguna vez otro problema con el ordenador, volveré con VRPC Adjunto fotos del antes y el después",
     "autor": "Green Potion", "fecha": "junio 2026"},
    {"texto": "Lleve mi ordenador con José porque había dejado de funcionar de la nada, me dio un trato bastante profesional y cercano, me configuró los drivers la bios e incluso hizo pruebas para revisar que funcionara perfecto bajo presión. Un trato impecable",
     "autor": "Santiago", "fecha": "junio 2026"},
    {"texto": "He llevado ya dos veces los portátiles de mis hijos y la experiencia ha sido muy buena. Te atiende enseguida y soluciona los problemas. Además, el señor es muy agradable y atento. Totalmente recomendable.",
     "autor": "Ana Belén N.", "fecha": "mayo 2026"},
    {"texto": "Tenia un problema con el ordenador se me apagó de la nada, el señor me explico que la placa base se había quemado la cambio todo muy bien, jose muy amable explica todo paso a paso si tengo alguna problema con mi pc acudiré a el 👍 👍👍…",
     "autor": "Aldahir T.", "fecha": "mayo 2026"},
    {"texto": "Simplemente. excelente, el Sr. José es como ese amigo friki de la informática que todo el mundo quiere tener cerca y quiere lo mejor para tí jajajaja Le llevé el pc el sábado al mediodia, estuvo en todo momento enseñándome que hacia y que necesitaba mi ordenador. Luego durante ese dia y el domingo me estuvo informándome de prácticamente todo, enviandóme fotos y vídeos. A parte le hizo limpieza del pc que creo no haberlo visto en mi vida así, excepto cuando lo estrené. A quedado de fábula, super recomendable.",
     "autor": "Carlos R.", "fecha": "mayo 2026"},
    {"texto": "Muy contenta, José es amable y profesional. Fui por un problema con mi laptop donde se apagaba la pantalla a cada rato y lo solucionó en menos de 24h, e incluso me hizo retoques para que esté optimizado y tampoco ocupe tanto almacenamiento. Ahora va bien y rápido. En todo momento me mantuvo informada, tanto de los procedimientos como de los precios que iban a costar dichos servicios y pidiendo la autorización para ello, por lo que fue bastante transparente. Además, explicaba a detalle todo lo que no entendía o no sabía de antemano.",
     "autor": "Xiny", "fecha": "abril 2026"},
    {"texto": "Excelente servicio. Jose fue muy profesional desde el primer momento. Me explicó claramente cuál era el problema del ordenador y estuvo muy comunicativo durante todo el proceso, informándome de cada paso y resolviendo dudas con paciencia. Además, la reparación fue rápida, algo que valoro todavía más teniendo en cuenta que fue en pleno periodo navideño, cuando todo suele retrasarse. Se nota que sabe lo que hace y que le importa ofrecer un buen servicio. Totalmente recomendable. Sin duda volveré a contar con él si lo necesito.",
     "autor": "Jose S.", "fecha": "febrero 2026"},
    {"texto": "Que decir de José, su trato fue muy profesional y amable, mi PC tenia un problema principal y muchos otros tratos secundarios, y José pudo resolverlos absolutamente todos en un tiempo prácticamente record. El precio bastante asequible para todos los problemas que me ha resuelto dentro de mi PC. Además de ser muy majo con sus clientes, definitivamente se ha ganado un cliente de confianza más.",
     "autor": "Jericho", "fecha": "noviembre 2025"},
    {"texto": "Mi ordenador fallaba al arrancar ya que estuve tocando la configuración de la BIOS e hice algo mal. Directamente pantalla negra y no cargaba nada, ni siquiera podía volver a acceder a la BIOS. Se lo llevé a Jose y me lo arregló. Era Domingo y me atendió en seguida. Era un arreglo complicado, con alguna soldadura en la placa base. Recomendado al 100%. Buen trabajo!!",
     "autor": "Hodei A.", "fecha": "noviembre 2025"},
    {"texto": "Le pedimos un ordenador para jugar al niño sin tener ninguna idea de lo que buscabamos y empezó a hacer mil configuraciones hasta que encontró la que realmente nos hizo falta.Ademas busco enlaces para un televisor que también nos haría falta para completar la experiencia. Muy rápido en montar el ordenador y explicando todo lo que tenía.Ademas puedes llamar en cualquier momento y ahí esta para atenderte. Muy recomendable",
     "autor": "Alberto P.", "fecha": "noviembre 2025"},
]

# Preguntas frecuentes: SOLO respuestas que ya afirma la web (fuente al lado). Coste de la revisión, garantía,
# portátiles, medios de pago y horario quedan fuera hasta que Jose los confirme.
# Las tarifas se leen de SERVICES (un solo sitio que cambiar). "@P@" se sustituye por el prefijo de la página ("" o "../").
def _tarifa(slug, clave):
    v = dict(next(s for s in SERVICES if s["slug"] == slug)["facts"])[clave]
    return (v[0].lower() + v[1:]).replace(" €", " €")   # el € no se separa de la cifra

FAQ = {
    "coste": ("¿Cuánto cuesta?",   # SERVICES: reparación (presupuesto tras revisión), mantenimiento, montaje, BIOS, asistencia remota
              'Depende del trabajo. La <a href="@P@servicio/reparacion-pc.html">reparación</a> se presupuesta tras revisar el equipo, sin compromiso. '
              f'El mantenimiento cuesta {_tarifa("mantenimiento-pc-gaming", "Precio")}; el montaje con tus piezas, {_tarifa("servicio-de-montaje", "Precio")}; '
              f'la actualización de BIOS, {_tarifa("actualizacion-bios", "Precio")}, y la asistencia remota, {_tarifa("asistencia-remota", "Precio")}. '
              'Consulta <a href="@P@servicios.html">todos los servicios</a>.'),
    "coste_home": ("¿Cuánto cuesta una reparación o un montaje?",   # versión de portada sin importes ni menciones a dinero
                   'Cada equipo se valora según su caso. Revisamos tu ordenador delante de ti, te explicamos qué necesita y te damos un presupuesto a medida y sin compromiso antes de empezar. Puedes <a href="@P@contacto.html">escribirnos o pedir cita</a> y te orientamos.'),
    "precio_antes": ("¿Sabré el precio antes de que empecéis a reparar?",   # hero pasos 2-4 + SERVICES reparación
                     "Sí. Revisamos el equipo delante de ti, te explicamos qué le ocurre y qué soluciones tiene, "
                     "y te damos el presupuesto, sin compromiso, antes de empezar."),
    "plazo": ("¿Cuánto tarda una reparación?",   # sobre-mi (uno o dos días) + SERVICES mantenimiento (desde 24 h, orientativo)
              "Muchas reparaciones se entregan en uno o dos días, y el mantenimiento tiene un plazo aproximado desde 24 horas. "
              "Son plazos orientativos: dependen del estado del equipo y de la carga de trabajo del taller."),
    "cita": ("¿Tengo que pedir cita?",   # SERVICES (Atendemos con cita previa) + contacto (modelo y descripción de la avería)
             f'Sí, atendemos con cita previa en L\'Hospitalet. Pídela por <a href="{WA_CITA}">WhatsApp</a> o llamando al <a href="{TEL_LINK}">{TEL}</a>, '
             "y ten a mano el modelo del equipo y una descripción de la avería."),
    "remota": ("¿Podéis ayudarme sin llevar el equipo al taller?",   # SERVICES asistencia-remota
               "Si es un problema de software y el equipo enciende y tiene conexión a Internet, sí: por "
               f'<a href="@P@servicio/asistencia-remota.html">asistencia remota</a>, a {_tarifa("asistencia-remota", "Precio")}. '
               "Llámanos y valoramos si se puede resolver a distancia."),
    "remota_home": ("¿Podéis ayudarme sin llevar el equipo al taller?",
                    "Si es una incidencia de software y tu ordenador enciende con conexión a Internet, podemos valorarlo mediante "
                    '<a href="@P@servicio/asistencia-remota.html">asistencia remota segura</a>. Llámanos o escríbenos y te confirmamos si se puede resolver a distancia.'),
    "informado": ("¿Me mantendréis informado durante la reparación?",   # sobre-mi: "Explica cada paso…" + "Mantiene informado… con fotos y mensajes"
                  "Sí. Te explicamos cada paso: qué le pasa al equipo, qué hace falta y cuánto cuesta, y pedimos tu autorización antes de seguir. "
                  "Durante la reparación te mantenemos informado con fotos y mensajes."),
    "mejorar": ("¿Merece la pena mejorar mi PC en vez de comprar uno nuevo?",   # SERVICES actualizacion-pc-gaming (p y d)
                "Muchas veces basta con cambiar una pieza: más RAM, un SSD/NVMe o una gráfica nueva. Te ayudamos a elegir qué "
                '<a href="@P@servicio/actualizacion-pc-gaming.html">actualizar</a> primero según lo que usas y tu presupuesto, con la compatibilidad comprobada.'),
    "asesoramiento": ("¿Me ayudáis a elegir las piezas antes de comprar?",   # SERVICES asesoramiento-compra (tarifa, listado validado, nota de montaje)
                      f'Sí. Con el <a href="@P@servicio/asesoramiento-compra.html">asesoramiento de compra</a> ({_tarifa("asesoramiento-compra", "Tarifa")}) '
                      "analizamos para qué vas a usar el equipo y te damos un listado de piezas compatibles y equilibrado para tu presupuesto. "
                      "Si lo prefieres, también lo montamos en el taller."),
    "asesoramiento_home": ("¿Me ayudáis a elegir las piezas antes de comprar?",
                           'Sí. Con nuestro <a href="@P@servicio/asesoramiento-compra.html">asesoramiento de compra</a> '
                           "analizamos para qué vas a usar el equipo y preparamos una configuración equilibrada y compatible. Si lo prefieres, también lo montamos en el taller."),
    "a_medida": ("¿Montáis PC Gaming a medida?",   # pc-gaming (configuraciones AMD e Intel, bajo pedido) + fichas (precio, plazo y cambios de componentes)
                 'Sí. Tenemos <a href="@P@pc-gaming.html">configuraciones AMD Ryzen e Intel</a> que montamos bajo pedido. '
                 "Al pedir cita te confirmamos precio, plazo de entrega y posibles cambios de componentes."),
    "datos": ("¿Hace falta volcar mis datos para un mantenimiento?",   # SERVICES mantenimiento: "sin volcar tus datos"
              'No: el <a href="@P@servicio/mantenimiento-pc-gaming.html">mantenimiento</a> se hace sin necesidad de volcar tus datos.'),
    "piezas": ("¿Puedo llevar mis propias piezas para que me montéis el PC?",   # SERVICES servicio-de-montaje
               'Sí. Si ya tienes los componentes, comprobamos que sean compatibles, los montamos y te entregamos el equipo listo para usar. '
               f'El <a href="@P@servicio/servicio-de-montaje.html">servicio de montaje</a> cuesta {_tarifa("servicio-de-montaje", "Precio")} y el importe mínimo se abona por adelantado.'),
    "piezas_home": ("¿Puedo llevar mis propias piezas para que me montéis el PC?",
                    'Sí. Si ya tienes los componentes, comprobamos su compatibilidad, los montamos con cableado ordenado y te entregamos el equipo probado y listo para usar. '
                    'Consulta el <a href="@P@servicio/servicio-de-montaje.html">servicio de montaje</a> o pregúntanos por tu caso.'),
    "pago": ("¿Hay que pagar algo por adelantado?",   # SERVICES montaje y asistencia remota
             "En el servicio de montaje se abona por adelantado el importe mínimo, y en la asistencia remota, la primera hora."),
}

def faq_block(keys, p="", home=False):
    """Lista de <details name="faq"> exclusiva (al abrir una pregunta se cierra la anterior)."""
    items = "".join(f'<details name="faq"><summary>{E(FAQ[k][0])}</summary><p>{FAQ[k][1].replace("@P@", p)}</p></details>' for k in keys)
    if home:
        duda = wa("Hola, tengo una duda antes de pedir cita: ")
        return ('\n<section class="faq-h" id="preguntas" aria-labelledby="faq-title"><div class="wrap faq-h-in"><div class="faq-h-head">'
                '<p class="kicker">Preguntas frecuentes</p><h2 id="faq-title">Antes de traer tu equipo</h2>'
                f'<p class="faq-more">¿Tienes otra duda? <a href="{duda}">Pregúntanos por WhatsApp</a></p></div>'
                f'<div class="faq-l">{items}</div>'
                # Tarjeta bajo el título (en móvil va tras las preguntas): foto real del taller y datos ya publicados (contacto y SERVICES).
                f'<div class="card faq-card"><img src="assets/img/despues.webp" alt="Interior de un PC Gaming limpio tras pasar por el taller" loading="lazy"{img_dims("despues.webp")}>'
                '<div class="faq-card-b"><h3>Taller en L\'Hospitalet</h3>'
                '<p>Atendemos con cita previa. Al pedirla, ten a mano el modelo del equipo y una descripción de la avería.</p>'
                f'<p class="faq-card-dir">{CALLE} · {CP} {CIUDAD}</p>'
                f'<div class="faq-card-l"><a href="{E(MAPS)}" rel="noopener">{ic("pin")}Cómo llegar</a><a href="trabajos-realizados.html">Ver trabajos realizados {ic("arrow")}</a></div></div></div>'
                '</div></section>\n')
    return f'<section class="wrap sec faq"><h2>Preguntas frecuentes</h2><div class="faq-l">{items}</div></section>'

# Casos de trabajos realizados contados por los clientes: fragmentos LITERALES de RESENAS (el build falla si alguno no está tal cual).
# El título es descriptivo; no se añade nada que la reseña no diga.
CASOS = [
    ("Green Potion", "No arrancaba: resuelto en cuestión de 24 h",
     ["no me encendía el ordenador y me daba un error antes de llegar al escritorio", "en cuestión de 24h ya tenía el ordenador como cuando lo compré"]),
    ("Jan B.", "No encendía bien y se calentaba mucho",
     ["Lleve mi ordenador porque no encendía correctamente y se calentaba mucho, ahora funciona perfecto, lo ha limpiado y ha cambiado toda la ventilación."]),
    ("Hodei A.", "Pantalla negra tras tocar la BIOS",
     ["Directamente pantalla negra y no cargaba nada, ni siquiera podía volver a acceder a la BIOS. Se lo llevé a Jose y me lo arregló.", "Era un arreglo complicado, con alguna soldadura en la placa base."]),
]

def casos_block():
    out = []
    for autor, titulo, frags in CASOS:
        r = next(x for x in RESENAS if x["autor"] == autor)
        for fr in frags:
            assert fr in r["texto"], f"CASOS: el fragmento no es literal en la reseña de {autor}: {fr!r}"
        cita = " […] ".join(frags)
        out.append(f'<figure class="card case"><h3>{E(titulo)}</h3><blockquote><p>«{E(cita)}»</p></blockquote>'
                   f'<figcaption>{E(autor)} · {E(r["fecha"])} · reseña en Google</figcaption></figure>')
    return ('<section class="wrap sec cases"><h2>Casos contados por los clientes</h2><p class="muted">Fragmentos literales de reseñas publicadas en Google.</p>'
            f'<div class="g3">{"".join(out)}</div><a class="more row" href="opiniones.html">Leer todas las opiniones {ic("arrow")}</a></section>')

def reviews_block(marquee=True):
    """marquee=False: cuadrícula estática con el texto completo (página de opiniones); la portada conserva el marquee."""
    stars = ic("star") * 5
    fecha = f" · a fecha de {E(RES['fecha'])}" if RES["fecha"] else ""
    escribir = f'<a class="btn ghost" href="{E(RES["escribir"])}" rel="noopener">{ic("star")}Dejar una opinión</a>' if RES["escribir"] else ""
    head = (f'<div class="rv-head"><div class="rv-badge"><span class="rv-score">{E(RES["nota"])}</span><div>'
            f'<div class="rv-stars" role="img" aria-label="Valoración de {E(RES["nota"])} sobre 5">{stars}</div>'
            f'<p class="rv-sub">{E(RES["total"])} opiniones en Google{fecha}</p></div></div>'
            f'<div class="btns"><a class="btn" href="{E(MAPS)}" rel="noopener">Ver todas en Google {ic("arrow")}</a>{escribir}</div></div>')
    if RESENAS:
        cards = "".join(
            f'<figure class="card rv-card"><div class="rv-stars" aria-hidden="true">{stars}</div><blockquote><p>{E(r["texto"])}</p></blockquote>'
            f'<figcaption>{E(r["autor"])} · {E(r["fecha"])}'
            + (f' · <a href="{E(r["url"])}" rel="noopener">Ver en Google</a>' if r.get("url") else "") + '</figcaption></figure>'
            for r in RESENAS)
    else:
        ph = '<figure class="card rv-card ph"><div class="rv-stars" aria-hidden="true">' + stars + '</div><blockquote><p><mark class="pend">[PENDIENTE: texto de una reseña real de Google]</mark></p></blockquote><figcaption><mark class="pend">[Nombre · mes y año]</mark></figcaption></figure>'
        cards = ph * 3
    # Con reseñas reales: cuadrícula estática (sin JS o con movimiento reducido) que main.js convierte en dos filas en movimiento (marquee).
    if RESENAS and marquee:
        return head + f'<div class="rv-marquee" data-marquee><div class="rv-grid">{cards}</div></div>'
    return head + f'<div class="rv-grid">{cards}</div>'

# Barra flotante inferior (solo móvil, ≤960px; mismo patrón que la landing de verstats): flecha ↑ al inicio, Llamar y Pedir cita. Lógica en assets/js/main.js.
MOBILE_BAR = (
    '<aside class="m-bar" id="m-bar" aria-label="Contacto rápido"><div class="m-info"><b>VRPC</b><span>Servicio técnico de PC</span></div>'
    '<div class="m-act"><button type="button" class="m-up" id="m-up" aria-label="Volver arriba"><svg width="22" height="22" viewBox="0 0 24 24" fill="none" '
    'stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="18 15 12 9 6 15"/></svg></button>'
    f'<a class="m-btn call" href="{TEL_LINK}" aria-label="Llamar al taller">{ic("phone")}<span>Llamar</span></a>'
    f'<a class="m-btn wa" href="{WA_CITA}" rel="noopener" aria-label="Pedir cita por WhatsApp">{ic("wa")}<span>Pedir cita</span></a></div></aside>')

def reviews_home():
    return ('\n<section class="rv" id="opiniones" aria-labelledby="rv-title"><div class="wrap"><p class="kicker">Opiniones</p>'
            f'<h2 id="rv-title">Lo que dicen quienes ya nos han visitado</h2>{reviews_block()}</div></section>\n')

def jose_home():
    marcas = ("AMD Ryzen", "Intel", "NVIDIA GeForce RTX", "MSI", "Gigabyte", "NZXT", "Antec", "Phanteks", "Windows 11 Pro")
    marcas_html = "".join(f"<li>{E(m)}</li>" for m in marcas)
    return (
        '\n<section class="jose-sec" id="quien-es-jose" aria-labelledby="jose-home-title"><div class="wrap">'
        f'<div class="brands-bar" aria-label="Marcas y plataformas habituales"><p class="brands-lbl">Componentes y plataformas habituales</p><ul class="brands-list">{marcas_html}</ul></div>'
        '<article class="card jose-card">'
        f'<div class="jose-media"><img src="assets/img/ASESORAMIENTO-COMPRA-PC---8.webp" alt="Componentes de PC Gaming preparados en el banco de taller de VRPC" loading="lazy"{img_dims("ASESORAMIENTO-COMPRA-PC---8.webp")}><span class="jose-badge">L\'Hospitalet · Trato directo</span></div>'
        '<div class="jose-body">'
        '<p class="kicker">Quién está detrás del taller</p>'
        '<h2 id="jose-home-title">Hablas directamente con José, el técnico que revisa tu equipo</h2>'
        "<p>VRPC es un taller personal con cita previa en L'Hospitalet de Llobregat. Sin intermediarios: miras el diagnóstico junto a quien repara o monta tu ordenador.</p>"
        '<ul class="jose-pillars"><li>Revisión delante de ti</li><li>Sin cambiar piezas por cambiar</li><li>Fotos y avisos durante el proceso</li></ul>'
        f'<p class="jose-rate">{ic("star")}<strong>{E(RES["nota"])} / 5</strong> en {E(RES["total"])} opiniones reales de Google</p>'
        f'<div class="btns"><a class="btn" href="sobre-mi.html">Conoce a José {ic("arrow")}</a><button type="button" class="btn ghost" data-open-contact>{ic("mail")}Hacer una consulta</button></div>'
        '</div></article></div></section>\n'
    )

def location_home():
    return (
        '\n<section class="loc-sec" id="donde-estamos" aria-labelledby="loc-title"><div class="wrap loc-grid">'
        '<div class="card loc-prep">'
        '<p class="kicker">Antes de pedir cita</p>'
        '<h2 id="loc-title">Qué tener a mano para orientarte más rápido</h2>'
        '<ol class="loc-steps">'
        '<li><strong>Modelo o componentes</strong><span>Si los conoces, nos ayuda a valorar compatibilidad y opciones desde el primer mensaje.</span></li>'
        '<li><strong>Síntoma o uso objetivo</strong><span>Qué le ocurre al PC o a qué juegos y programas quieres sacar partido.</span></li>'
        '<li><strong>Presupuesto antes de empezar</strong><span>Concertamos cita, revisamos el equipo contigo y decides sin compromiso.</span></li>'
        '</ol>'
        f'<div class="btns"><button type="button" class="btn" data-open-contact>{ic("mail")}Abrir formulario de consulta</button>'
        f'<a class="btn ghost" href="{WA_CITA}" rel="noopener">{ic("wa")}Pedir cita por WhatsApp</a></div>'
        '</div>'
        '<div class="card loc-map">'
        '<p class="kicker">Ubicación y atención</p>'
        '<h3>Taller con cita previa en L\'Hospitalet</h3>'
        f'<div class="loc-addr-row"><address id="loc-addr">{CALLE}<br>{CP} {CIUDAD}</address>{copy_btn_html("loc-addr", "Copiar dirección del taller")}</div>'
        '<p class="muted">Atención presencial en el taller con cita previa y soporte remoto para incidencias de software. Sin intermediarios ni desplazamientos en vano.</p>'
        f'<div class="btns"><a class="btn" href="{E(MAPS)}" rel="noopener">{ic("pin")}Abrir en Google Maps</a>'
        f'<a class="more" href="ubicacion.html">Ver detalles de ubicación {ic("arrow")}</a></div>'
        '</div></div></section>\n'
    )

def page(path, title, desc, body, active="", depth=0, extra_head="", hero=False, solo=False, img=None, og_type="website", img_alt=None, is_404=False):
    p = "../" * depth
    robots = "noindex, nofollow" if is_404 else ("index, follow, max-image-preview:large" if INDEXAR else "noindex, nofollow")
    base_head = ('<script>(function(){var b=\'/\';if(location.hostname.endsWith(\'.github.io\')){var m=location.pathname.match(/^\\/([^/]+)/);if(m)b=\'/\'+m[1]+\'/\';}var el=document.createElement(\'base\');el.href=b;document.head.appendChild(el);})();</script>'
                 '<noscript><base href="/"></noscript>') if is_404 else ""
    if is_404:
        seo = '<meta name="theme-color" content="#1d5fd1">'
    else:
        og_rel = img or OG_IMG
        sz = img_size(Path(og_rel).name)
        og_dims = f'<meta property="og:image:width" content="{sz[0]}"><meta property="og:image:height" content="{sz[1]}">' if sz else ""
        # %%URL%% se sustituye en write() por la URL canónica de cada página
        seo = (f'<link rel="canonical" href="%%URL%%"><meta property="og:type" content="{og_type}"><meta property="og:locale" content="es_ES">'
               f'<meta property="og:site_name" content="{NEGOCIO}"><meta property="og:title" content="{E(title)}"><meta property="og:description" content="{E(desc)}">'
               f'<meta property="og:url" content="%%URL%%"><meta property="og:image" content="{SITE}/{og_rel}">{og_dims}'
               f'<meta property="og:image:alt" content="{E(img_alt or OG_ALT)}">'
               f'<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{E(title)}">'
               f'<meta name="twitter:description" content="{E(desc)}"><meta name="theme-color" content="#1d5fd1">')
    icons = (f'<link rel="icon" href="{p}favicon.ico" sizes="16x16 32x32 48x48">'
             f'<link rel="icon" href="{p}assets/img/logo.svg" type="image/svg+xml">'
             f'<link rel="icon" href="{p}assets/icons/icon-192.png" type="image/png" sizes="192x192">'
             f'<link rel="icon" href="{p}assets/icons/icon-512.png" type="image/png" sizes="512x512">'
             f'<link rel="apple-touch-icon" href="{p}apple-touch-icon.png" sizes="180x180">'
             f'<link rel="manifest" href="{p}manifest.webmanifest">')
    skip = "" if is_404 else '<a class="skip" href="#main">Saltar al contenido</a>'
    nav = nav_html(p, active)
    theme_btn = (
        '<button type="button" class="theme-btn" id="theme-toggle">'
        f'<span class="theme-to-dark">{ic("moon")}<span class="vh">Cambiar a modo oscuro</span></span>'
        f'<span class="theme-to-light">{ic("sun")}<span class="vh">Cambiar a modo claro</span></span>'
        '</button>'
    )
    lb_dialog = (
        '<dialog class="lb" id="lb" closedby="any" aria-label="Vista ampliada de imagen">'
        '<button type="button" class="lb-close" aria-label="Cerrar imagen ampliada">✕</button>'
        '<figure><figcaption></figcaption></figure>'
        '</dialog>'
    ) if (not is_404 and "zoom-btn" in body) else ""
    motivos = ("Reparación de PC", "Mantenimiento / limpieza", "PC Gaming a medida", "Actualización de componentes", "Otra consulta")
    motivos_html = "".join(
        f'<label class="cf-radio"><input type="radio" name="motivo" value="{E(m)}"'
        f'{" required checked" if i == 0 else ""}><span>{E(m)}</span></label>'
        for i, m in enumerate(motivos)
    )
    contact_dialog = "" if is_404 else (
        '<dialog class="cdlg" id="contact-dialog" closedby="any" aria-labelledby="contact-title">'
        '<div class="cdlg-head"><h2 id="contact-title">Cuéntanos qué necesitas</h2>'
        '<button type="button" class="dlg-close" aria-label="Cerrar formulario">✕</button></div>'
        '<p class="cdlg-sub">Rellena tus datos y elige cómo enviarlo (correo, WhatsApp o copiar el resumen). No almacenamos datos en la web.</p>'
        '<p class="cf-req-note">Los campos marcados con <span aria-hidden="true">*</span> son obligatorios.</p>'
        f'<form id="contact-form" class="cf" novalidate data-mail="{E(MAIL)}" data-wa="{E(WA)}">'
        '<div class="cf-field"><label for="cf-name">Nombre <span aria-hidden="true">*</span></label>'
        '<input id="cf-name" name="nombre" type="text" required autocomplete="name" enterkeyhint="next" aria-invalid="false" data-error="cf-name-err">'
        '<p class="cf-err" id="cf-name-err" hidden><span role="img" aria-label="Error">⚠</span> <span>Escribe tu nombre.</span></p></div>'
        '<div class="cf-field"><label for="cf-email">Correo electrónico <span aria-hidden="true">*</span></label>'
        '<input id="cf-email" name="email" type="email" required autocomplete="email" inputmode="email" autocorrect="off" autocapitalize="none" spellcheck="false" enterkeyhint="next" aria-invalid="false" data-error="cf-email-err">'
        '<p class="cf-err" id="cf-email-err" hidden><span role="img" aria-label="Error">⚠</span> <span>Introduce un correo electrónico válido.</span></p></div>'
        '<div class="cf-field"><label for="cf-tel">Teléfono <span class="cf-opt">(opcional)</span></label>'
        '<input id="cf-tel" name="telefono" type="tel" autocomplete="tel" inputmode="tel" enterkeyhint="next" aria-invalid="false"></div>'
        f'<fieldset class="cf-group"><legend>¿Qué necesitas? <span aria-hidden="true">*</span></legend><div class="cf-radios">{motivos_html}</div></fieldset>'
        '<div class="cf-field"><label for="cf-msg">Equipo y qué necesitas <span aria-hidden="true">*</span></label>'
        '<textarea id="cf-msg" name="mensaje" required rows="3" enterkeyhint="done" aria-invalid="false" data-error="cf-msg-err" placeholder="Ej.: Torre con Ryzen 7, se apaga al jugar o quiero presupuesto para PC Gaming..."></textarea>'
        '<p class="cf-err" id="cf-msg-err" hidden><span role="img" aria-label="Error">⚠</span> <span>Cuéntanos brevemente tu equipo y qué necesitas.</span></p></div>'
        '<div class="cf-actions"><button type="submit" class="btn">Preparar consulta</button><button type="reset" class="btn ghost">Limpiar</button></div>'
        '<div id="cf-live" class="vh" aria-live="polite" aria-atomic="true"></div>'
        '</form>'
        '<div id="cf-result" class="cf-res" hidden role="region" aria-labelledby="cf-res-title">'
        '<p id="cf-res-title" class="cf-res-ok"><strong>Consulta lista</strong> — elige cómo quieres enviarla:</p>'
        '<pre id="cf-summary" class="cf-summary" tabindex="0"></pre>'
        f'<div class="cf-res-act"><a id="cf-mailto" class="btn" href="mailto:{E(MAIL)}">{ic("mail")}Enviar por correo</a>'
        f'<a id="cf-wa" class="btn ghost" href="{E(WA_CITA)}" rel="noopener">{ic("wa")}Enviar por WhatsApp</a>'
        f'<span class="copy"><button type="button" class="btn ghost copy-btn copy-btn-txt" command="--copy" commandfor="cf-summary"><span class="cp-ic cp-copy">{ic("copy")}</span><span class="cp-ic cp-ok">{ic("check")}</span><span>Copiar resumen</span></button><span class="copy-tip" role="status"></span></span></div>'
        '</div></dialog>'
    )
    cta = f"""<section class="ctap"><div class="wrap ctap-in"><div><h2>¿Tu ordenador necesita revisión?</h2><p>Cuéntanos qué le ocurre y pide cita en L'Hospitalet.</p></div>
<div class="btns"><a class="btn white" href="{WA_CITA}">{ic("cal")}Solicitar cita previa</a><a class="btn ghost-w" href="{TEL_LINK}">{ic("phone")}Llamar ahora</a></div></div></section>"""
    foot = f"""<footer class="foot"><div class="wrap foot-in"><div><strong>VENTAREPARACIONPC</strong><br><span>L'Hospitalet de Llobregat · {TEL}</span></div>
<nav aria-label="Pie"><a href="{p}contacto.html">Contacto</a><a href="{p}ubicacion.html">Ubicación</a><a href="{p}opiniones.html">Opiniones</a><a href="{p}blog.html">Blog</a><a href="{p}aviso-legal.html">Aviso legal</a><a href="{p}politica-de-cookies.html">Política de cookies</a></nav></div></footer>"""
    foot_h = f"""<footer class="fh"><div class="wrap fh-in">
<div class="fh-l"><a class="fh-brand" href="{p}index.html" aria-label="VRPC Ventareparacionpc, inicio">{BRAND_SVG}</a><p>Servicio técnico y PC Gaming a medida en L'Hospitalet de Llobregat.</p>
<nav class="fh-nav" aria-label="Pie"><a href="{p}servicios.html">Servicios</a><a href="{p}pc-gaming.html">PC Gaming</a><a href="{p}sobre-mi.html">Sobre mí</a><a href="{p}opiniones.html">Opiniones</a><a href="{p}blog.html">Blog</a><a href="{p}ubicacion.html">Ubicación</a></nav>
<div class="fh-soc"><a href="{WA_CITA}" rel="noopener" aria-label="WhatsApp">{ic("wa")}</a><a href="{TEL_LINK}" aria-label="Llamar">{ic("phone")}</a><a href="mailto:{MAIL}" data-open-contact aria-label="Abrir formulario de contacto">{ic("mail")}</a><a href="{p}ubicacion.html" aria-label="Ubicación">{ic("pin")}</a></div></div>
<div class="fh-card"><p class="fh-h">Contacto</p><div class="fh-row"><a id="fh-mail" class="fh-big" href="mailto:{MAIL}" data-open-contact>{MAIL}</a>{copy_btn_html("fh-mail", f"Copiar correo {MAIL}")}</div><div class="fh-row"><a id="fh-tel" class="fh-big" href="{WA_CITA}" rel="noopener">{TEL}</a>{copy_btn_html("fh-tel", f"Copiar teléfono {TEL}")}</div>
<address>{CALLE}<br>{CP} {CIUDAD}<br>Con cita previa</address><a class="btn" href="{WA_CITA}">{ic("wa")}Pedir cita por WhatsApp</a></div>
<div class="fh-legal"><span>© 2026 VENTAREPARACIONPC</span><a href="{p}aviso-legal.html">Aviso legal</a><a href="{p}politica-de-cookies.html">Política de cookies</a></div></div></footer>"""
    if active == "index.html":
        cta, foot = "", foot_h
    body_cls = ' class="solo"' if solo else ""
    return f"""<!doctype html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><meta name="color-scheme" content="light dark"><script>try{{var t=localStorage.getItem("color-scheme");if(t==="light"||t==="dark")document.querySelector('meta[name="color-scheme"]').content=t;}}catch(e){{}}</script><meta name="referrer" content="strict-origin-when-cross-origin">{base_head}
<title>{E(title)}</title><meta name="description" content="{E(desc)}"><meta name="robots" content="{robots}">
{seo}
{icons}<link rel="stylesheet" href="{p}assets/css/{"home" if active == "index.html" else "style"}.min.css">{extra_head}{SPEC_RULES}</head>
<body{body_cls}>{skip}
<div class="top-sentinel" aria-hidden="true"></div>
<header class="top"><div class="wrap top-in"><a class="brand" href="{p}index.html" aria-label="VRPC Ventareparacionpc, inicio">{BRAND_SVG}</a>
<button type="button" class="burger" aria-label="Abrir menú" aria-expanded="false" aria-controls="nav"><span></span><span></span><span></span></button>
<nav id="nav" class="nav" aria-label="Principal">{nav}<a class="btn small mob-only" href="{WA_CITA}">{ic("cal")}Pedir cita</a></nav>
<div class="top-act">{theme_btn}<a class="btn small desk-only" href="{WA_CITA}">{ic("cal")}Pedir cita</a></div><div class="nav-ov" id="nav-ov" aria-hidden="true"></div></div></header>
<main id="main">{body}</main>{"" if solo else cta}{"" if solo else foot}{"" if (solo or is_404) else MOBILE_BAR}{lb_dialog}{contact_dialog}<script src="{p}assets/js/main.js" defer></script></body></html>"""

def head_band(crumbs, h1, sub=""):
    c = " <span>›</span> ".join(f'<a href="{h}">{t}</a>' if h else f"<span>{t}</span>" for h, t in crumbs)
    # migas para Google; "REL:" se convierte en URL absoluta en write()
    items = [dict({"@type": "ListItem", "position": i + 1, "name": html.unescape(t)}, **({"item": "REL:" + h} if h else {}))
             for i, (h, t) in enumerate(crumbs)]
    bc = ld({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": items})
    return f'<section class="band"><div class="wrap"><nav class="crumbs" aria-label="Migas">{c}</nav><h1>{h1}</h1>{f"<p>{sub}</p>" if sub else ""}</div>{bc}</section>'

def service_article(s):
    """Contenido de la página de un servicio: datos clave, qué incluye, por qué, cómo funciona y nota."""
    def ul(items):
        return '<ul class="list">' + "".join(f"<li>{x}</li>" for x in items) + "</ul>"
    facts = ""
    if s.get("facts"):
        facts = '<dl class="facts">' + "".join(f"<div><dt>{k}</dt><dd>{v}</dd></div>" for k, v in s["facts"]) + "</dl>"
    h = "".join(f"<p>{x}</p>" for x in s["p"])
    if s.get("incl"):
        h += "<h2>Qué incluye</h2>" + ul(s["incl"])
    if s.get("why"):
        h += f'<h2>{s["why_t"]}</h2>' + ul(s["why"])
    if s.get("steps"):
        h += '<h2>Cómo funciona</h2><ol class="stepsl">' + "".join(f"<li>{x}</li>" for x in s["steps"]) + "</ol>"
    if s.get("note"):
        h += f'<p class="note">{s["note"]}</p>'
    return (f'<section class="wrap sec two"><article class="card prose"><img class="cover" src="../{asset_img(s["img"])}" alt="{E(s["alt"])}" fetchpriority="high" style="view-transition-name:svc-{s["slug"]}"{img_dims(s["img"])}>'
            f'{facts}{h}</article>\n')

def svc_card(s, p="", h="h3"):
    # h="h2" cuando la tarjeta cuelga directamente del h1 (la clase h3 conserva su tamaño visual)
    tag = f'<h2 class="h3">{s["t"]}</h2>' if h == "h2" else f"<h3>{s['t']}</h3>"
    return f"""<a class="card svc" href="{p}servicio/{s['slug']}.html"><img src="{p}{asset_img(s['img'])}" alt="" loading="lazy" style="view-transition-name:svc-{s['slug']}"{img_dims(s['img'])}><div class="svc-t">{ic(s['icon'])}{tag}<p>{s['d']}</p><span class="more">Más información {ic("arrow")}</span></div></a>"""

def url_of(path):
    return SITE + "/" if path == "index.html" else f"{SITE}/{path}"

def min_css(t):
    """Minifica CSS sin cambiar su significado: quita comentarios y espacios sobrantes.
    Recorre el texto carácter a carácter para respetar cadenas ("..." y '...') y url(...)."""
    out, i, n = [], 0, len(t)
    while i < n:
        c = t[i]
        if c == "/" and t[i + 1:i + 2] == "*":
            j = t.find("*/", i + 2)
            i = n if j < 0 else j + 2
            out.append(" ")
        elif c in "\"'":
            j = i + 1
            while j < n and t[j] != c:
                j += 2 if t[j] == "\\" else 1
            out.append(t[i:j + 1])
            i = j + 1
        elif t.startswith("url(", i):
            j = t.find(")", i)
            out.append(t[i:j + 1])
            i = j + 1
        else:
            out.append(c)
            i += 1
    r = re.sub(r"\s+", " ", "".join(out))
    # los operadores de calc() necesitan sus espacios: solo se recortan { } ; , y el espacio tras ':'
    r = re.sub(r"\s*([{};,])\s*", r"\1", r)
    r = re.sub(r":\s+", ":", r)
    r = r.replace(";}", "}")
    return r.strip()

def build_css():
    css = PUB / "assets" / "css"
    css.mkdir(parents=True, exist_ok=True)
    base = (CSS_SRC / "style.css").read_text(encoding="utf-8")
    home = (CSS_SRC / "home.css").read_text(encoding="utf-8")
    (css / "style.min.css").write_text(min_css(base), encoding="utf-8")
    (css / "home.min.css").write_text(min_css(base + "\n" + home), encoding="utf-8")


def build_js():
    js_src = ROOT / "src" / "js"
    js_pub = PUB / "assets" / "js"
    js_pub.mkdir(parents=True, exist_ok=True)
    for name in ("main.js", "home.js"):
        src_file = js_src / name
        if src_file.exists():
            shutil.copy2(src_file, js_pub / name)


def responsive_imgs(h, sizes=None, eager=0):
    """Envuelve las <img> de assets/img en <picture> con fuente AVIF + srcset/sizes WebP
    (generados por tools/optimizar_imagenes.py), añade decoding="async" a imágenes diferidas
    y quita loading="lazy" a las `eager` primeras (dando fetchpriority="high" a la primera)."""
    n = {"i": 0}
    def rep(m):
        tag, pre, name = m.group(0), m.group(1), m.group(2)
        n["i"] += 1
        if eager and n["i"] <= eager:
            tag = tag.replace(' loading="lazy"', "")
            if n["i"] == 1 and "fetchpriority" not in tag:
                tag = tag.replace("<img ", '<img fetchpriority="high" ', 1)
        if 'loading="lazy"' in tag and "decoding=" not in tag:
            tag = tag.replace(' loading="lazy"', ' loading="lazy" decoding="async"', 1)
        stem = name[:-5]
        has_avif = (IMG / f"{stem}.avif").exists()
        if "srcset=" in tag:
            return tag
        vs = sorted(int(re.search(r"-w(\d+)\.webp$", p.name).group(1)) for p in IMG.glob(stem + "-w*.webp"))
        wm = re.search(r'\swidth="(\d+)"', tag)
        sz = sizes or ("(max-width: 960px) 92vw, 560px" if 'fetchpriority="high"' in tag else "(max-width: 960px) 40vw, 300px")
        if vs and wm:
            webp_parts = [f"{pre}assets/img/{stem}-w{w}.webp {w}w" for w in vs] + [f"{pre}assets/img/{name} {wm.group(1)}w"]
            tag = tag.replace(f'src="{pre}assets/img/{name}"', f'src="{pre}assets/img/{name}" srcset="{", ".join(webp_parts)}" sizes="{sz}"', 1)
            if has_avif:
                avif_parts = [f"{pre}assets/img/{stem}-w{w}.avif {w}w" for w in vs] + [f"{pre}assets/img/{stem}.avif {wm.group(1)}w"]
                return f'<picture><source type="image/avif" srcset="{", ".join(avif_parts)}" sizes="{sz}">{tag}</picture>'
            return tag
        if has_avif:
            return f'<picture><source type="image/avif" srcset="{pre}assets/img/{stem}.avif">{tag}</picture>'
        return tag
    return re.sub(r'<img [^>]*?src="((?:\.\./)?)assets/img/([^"/]+\.webp)"[^>]*>', rep, h)


def write(path, content, sitemap=True):
    if "%%URL%%" in content:   # página real: URL canónica, migas absolutas y entrada en el sitemap
        base = url_of(path)
        content = content.replace("%%URL%%", base)
        content = re.sub(r'"REL:([^"]*)"', lambda m: json.dumps(url_of(urljoin(f"{SITE}/{path}", m.group(1))[len(SITE) + 1:])), content)
        if sitemap:
            SITEMAP.append(path)
    f = PUB / path
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(content, encoding="utf-8")

def write_redirect(old, new):
    """Página en la URL antigua que lleva a la nueva (Google trata el refresh inmediato como redirección permanente)."""
    write(old, f'<!doctype html>\n<html lang="es"><head><meta charset="utf-8"><title>Página trasladada | {NEGOCIO}</title><meta name="robots" content="noindex">'
               f'<link rel="canonical" href="{url_of(new.split("#")[0])}"><meta http-equiv="refresh" content="0; url={new}"></head>'
               f'<body><p>Esta página se ha trasladado a <a href="{new}">{url_of(new.split("#")[0])}</a>.</p></body></html>')

def build():
    build_css()
    build_js()
    IMG.mkdir(parents=True, exist_ok=True)
    pcs = load_pcs()
    main_s = [s for s in SERVICES if s.get("main")]
    other_s = [s for s in SERVICES if not s.get("main")]

    # ---- Inicio
    body = f"""<section class="hg" id="hero"><div class="hg-c">
<div class="hg-l">
<div class="hg-top"><div class="hg-meta"><p class="hg-kick">Servicio técnico en L'Hospitalet de Llobregat</p><a class="hg-seal" href="#opiniones">{ic("star")}<b>{E(RES["nota"])}</b> · {E(RES["total"])} opiniones en Google</a></div>
<h1>Expertos en <em>Reparación y Montaje</em> de Ordenadores</h1>
<p class="hg-sum">Revisamos tu equipo delante de ti antes de tocar nada.</p></div>
<div class="hg-proc"><p class="hg-eb">Así trabajamos</p><h2>Servicio técnico transparente</h2><p class="hg-ps">Un proceso claro y sencillo para que siempre sepas qué le ocurre a tu equipo y qué soluciones tiene.</p>
<ol class="hg-st"><li><span class="n">1</span><span class="ico">{ic("pc")}</span><b>Traes tu equipo</b><span class="d">Nos cuentas el problema y revisamos tu PC Gaming.</span></li><li class="ar" aria-hidden="true">{ic("arrow")}</li><li><span class="n">2</span><span class="ico">{ic("search")}</span><b>Revisión delante de ti</b><span class="d">Analizamos el hardware delante del cliente.</span></li><li class="ar" aria-hidden="true">{ic("arrow")}</li><li><span class="n">3</span><span class="ico">{ic("chat")}</span><b>Explicación clara</b><span class="d">Te mostramos el origen del problema y las posibles soluciones.</span></li><li class="ar" aria-hidden="true">{ic("arrow")}</li><li><span class="n">4</span><span class="ico">{ic("doc")}</span><b>Presupuesto sin compromiso</b><span class="d">Te damos el precio tras revisar tu equipo.</span></li></ol></div>
<div class="hg-bot"><p class="hg-small">Nos especializamos en la reparación de ordenadores de sobremesa de todas las marcas, resolviendo problemas de lentitud, fallos de arranque o de placa base. Además, somos apasionados del hardware. Diseñamos tu PC Gaming personalizado pieza a pieza, optimizando cada euro de tu presupuesto para ofrecerte el máximo rendimiento en tus juegos favoritos. Todo ello con componentes de primeras marcas y total garantía.</p>
<div class="hg-cta"><a class="btn" href="{WA_CITA}">{ic("cal")}Solicitar cita previa {ic("arrow")}</a><a class="btn ghost" href="{TEL_LINK}" aria-label="Llamar al {TEL}">{ic("phone")}{TEL}</a></div></div>
</div>
<figure class="hg-r"><img src="assets/img/CAJA-ARGB-7-VENT.---11.webp" alt="PC gaming con caja de cristal y ventiladores ARGB" fetchpriority="high"{img_dims("CAJA-ARGB-7-VENT.---11.webp")}>

</figure>
</div>
<a class="scroll-cue" href="#pantalla-2" id="scrollCue" aria-label="Bajar a Servicio Técnico">Servicio Técnico<svg class="ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 5v14M6 13l6 6 6-6"/></svg></a></section>
""" + (ROOT / "src" / "templates" / "home_sections.html").read_text(encoding="utf-8") + jose_home() + reviews_home() + faq_block(["coste_home", "precio_antes", "plazo", "informado", "remota_home", "mejorar", "asesoramiento_home", "a_medida", "piezas_home", "cita"], home=True) + location_home() + '<button type="button" class="desk-up" id="desk-up" aria-label="Volver arriba"><svg class="ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="18 15 12 9 6 15"/></svg><span>Subir</span></button>'
    body = responsive_imgs(body)
    write("index.html", page("index.html", "VRPC · Reparación y PC Gaming en L'Hospitalet", "Servicio técnico, mantenimiento y PC Gaming a medida en L'Hospitalet de Llobregat. Pide cita previa.", body, "index.html", extra_head=negocio_ld() + '<script src="assets/js/home.js" defer></script>'))

    # ---- Servicios + fichas
    body = head_band([("index.html", "Inicio"), (None, "Servicio técnico")], "Servicio técnico", "Reparación, mantenimiento y mejoras de hardware para PC Gaming en L'Hospitalet de Llobregat.") + \
        f'<section class="wrap sec"><div class="g3 big">{"".join(svc_card(s, h="h2") for s in main_s)}</div><h2 class="sp">Otros servicios</h2><div class="g3">{"".join(svc_card(s) for s in other_s)}</div></section>' + faq_block(["precio_antes", "plazo", "informado", "remota", "datos", "piezas", "pago"])
    body = responsive_imgs(body, sizes="(max-width: 760px) calc(100vw - 42px), (max-width: 960px) 45vw, 30vw", eager=3)
    write("servicios.html", page("servicios.html", "Servicio técnico | VRPC", "Servicios de reparación, mantenimiento, actualización, BIOS, asistencia remota y montaje de PC en L'Hospitalet.", body, "servicios.html"))
    for s in SERVICES:
        body = head_band([("../index.html", "Inicio"), ("../servicios.html", "Servicios"), (None, s["t"])], s["t"], s["d"]) + service_article(s) + f"""
<aside class="card side"><h3>Pide cita</h3><p>Cuéntanos el modelo y lo que necesitas. Atendemos con cita previa en L'Hospitalet.</p><a class="btn" href="{wa(f"Hola, me interesa el servicio «{s['t']}» y quiero pedir cita.")}">{ic("cal")}Solicitar cita previa</a><a class="btn ghost" href="{TEL_LINK}">{ic("phone")}Llamar ahora</a></aside></section>""" + \
            ld({"@context": "https://schema.org", "@type": "Service", "name": s["t"], "serviceType": s["t"], "description": s["d"], "url": "%%URL%%",
                "provider": {"@id": SITE + "/#negocio"}, "areaServed": {"@type": "City", "name": CIUDAD}})
        body = responsive_imgs(body, sizes="min(92vw, 780px)", eager=1)
        write(f"servicio/{s['slug']}.html", page("", f"{s['t']} | VRPC", s.get("m", s["d"]), body, "servicios.html", 1, extra_head=negocio_ld(), img=asset_img(s["img"]), img_alt=s["alt"]))

    # ---- Trabajos realizados
    body = head_band([("index.html", "Inicio"), (None, "Trabajos realizados")], "Trabajos realizados", "Mantenimiento real en el taller y casos contados por clientes en L'Hospitalet.") + f"""<section class="wrap sec ba-sec"><article class="card ba-showcase">
<div class="ba-media">
<div class="ba-cmp" data-ba-compare style="--pos: 50%; --p: 0.5">
<div class="ba-stage">
<div class="ba-layer ba-before"><img src="assets/img/antes.webp" alt="Interior del PC con polvo acumulado antes del mantenimiento" fetchpriority="high"{img_dims("antes.webp")}><span class="ba-tag ba-tag-l">{ic("alert","r")}Antes</span></div>
<div class="ba-layer ba-after"><img src="assets/img/despues.webp" alt="Interior del PC limpio después del mantenimiento" fetchpriority="high"{img_dims("despues.webp")}><span class="ba-tag ba-tag-r">{ic("check","g")}Después</span></div>
<div class="ba-divider" aria-hidden="true"><span class="ba-knob">↔</span></div>
<input type="range" id="ba-range" class="ba-range" min="0" max="100" value="50" aria-label="Comparar antes y después del mantenimiento" aria-valuetext="50 % después, 50 % antes">
</div>
<div class="ba-foot">
<span class="ba-hint">Arrastra <strong>↔</strong> para comparar</span>
<div class="ba-foot-act">
<button type="button" class="ba-zbtn zoom-btn" data-zoom-src="assets/img/antes.webp" data-zoom-alt="Interior del PC con polvo acumulado antes del mantenimiento">{ic("zoom")}Antes</button>
<button type="button" class="ba-zbtn zoom-btn" data-zoom-src="assets/img/despues.webp" data-zoom-alt="Interior del PC limpio después del mantenimiento">{ic("zoom")}Después</button>
</div>
</div>
</div>
</div>
<div class="ba-info">
<p class="kicker">Mantenimiento real en taller</p>
<h2>Limpieza interna de un PC Gaming</h2>
<p>Retirada del polvo acumulado y puesta a punto interior para recuperar el flujo de aire, bajar temperaturas y alargar la vida de los componentes.</p>
<ul class="list ba-pts">
<li>Limpieza profunda, pasta térmica y puesta a punto sin volcar tus datos.</li>
<li>Mantenimiento {_tarifa("mantenimiento-pc-gaming", "Precio")} · plazo aproximado desde 24 horas.</li>
<li>Atención directa con cita previa en L'Hospitalet de Llobregat.</li>
</ul>
<div class="btns">
<a class="btn" href="{wa("Hola, quiero pedir cita para revisar mi equipo.")}">{ic("cal")}Solicitar cita previa</a>
<a class="btn ghost" href="{TEL_LINK}">{ic("phone")}{TEL}</a>
<a class="more" href="servicio/mantenimiento-pc-gaming.html">Ver servicio de mantenimiento {ic("arrow")}</a>
</div>
</div>
</article></section>""" + casos_block()
    body = responsive_imgs(body, sizes="(max-width: 900px) calc(100vw - 42px), 480px", eager=2)
    write("trabajos-realizados.html", page("", "Trabajos realizados | VRPC", "Trabajos realizados en el taller: antes y después de una limpieza interna y casos de reparación contados por los clientes.", body, "trabajos-realizados.html"))

    # ---- Opiniones
    body = head_band([("index.html", "Inicio"), (None, "Opiniones de clientes")], "Opiniones de clientes", "Lee en Google las experiencias que han compartido quienes han pasado por el taller.") + f"""<section class="wrap sec rv-page">{reviews_block(marquee=False)}</section>
<section class="wrap sec">
<aside class="card side"><h2 class="h3">Conoce el taller</h2><a class="more row" href="trabajos-realizados.html">Trabajos realizados {ic("arrow")}</a><a class="more row" href="ubicacion.html">Ubicación {ic("arrow")}</a><a class="more row" href="contacto.html">Contacto {ic("arrow")}</a></aside></section>"""
    write("opiniones.html", page("", "Opiniones de clientes | VRPC", "Opiniones de clientes de VENTAREPARACIONPC en Google.", body, "opiniones.html"))

    # ---- Sobre mí: Manifiesto Split definitivo con bloque biográfico dedicado a José
    JOSE_BIO = {
        "rol": "Técnico informático · Fundador de VRPC",
        "foto": "ASESORAMIENTO-COMPRA-PC---8.webp",
        "foto_alt": "Asesoramiento y configuración de PC a medida en VRPC",
        "foto_pend": "[PENDIENTE: retrato real de José en el taller]",
        "experiencia": "[PENDIENTE: años de experiencia en soporte y hardware]",
        "intro_real": "VRPC es el taller personal de José en L'Hospitalet de Llobregat: reparación y mantenimiento de ordenadores, montaje de PC Gaming a medida, actualizaciones y asesoramiento de compra con cita previa.",
        "intro_bio": "[PENDIENTE: breve historia de cómo empezó José con la informática, qué le apasiona del hardware y por qué abrió su propio taller]",
        "etapas": (
            ("Inicios y formación", "[PENDIENTE: estudios, formación técnica o primeros pasos en informática y electrónica]", False),
            ("Experiencia previa", "[PENDIENTE: trabajos anteriores o entornos de soporte técnico en los que se curtió]", False),
            ("Especialización en hardware y PC Gaming", "[PENDIENTE: paso a diagnósticos a nivel de componente, refrigeración avanzada y montajes a medida]", False),
            ("Actualidad · Taller VRPC", f"Atención directa con cita previa en L'Hospitalet de Llobregat, respaldada por {RES['nota']} sobre 5 en {RES['total']} reseñas de Google (a fecha de {RES['fecha']}).", True),
        ),
        "especialidades": (
            "Diagnóstico de sobremesa y portátiles",
            "PC Gaming a medida",
            "Mantenimiento térmico y líquida",
            "BIOS y averías de placa base",
            "Asesoramiento sin compromiso",
        ),
    }

    def quote_literal(autor, fragmento):
        r = next(x for x in RESENAS if x["autor"] == autor)
        assert fragmento in r["texto"], f"SOBRE MI: el fragmento no es literal en la reseña de {autor}: {fragmento!r}"
        return autor, r["fecha"], fragmento

    def crumbs_only(crumbs):
        c = " <span>›</span> ".join(f'<a href="{h}">{t}</a>' if h else f"<span>{t}</span>" for h, t in crumbs)
        items = [dict({"@type": "ListItem", "position": i + 1, "name": html.unescape(t)}, **({"item": "REL:" + h} if h else {}))
                 for i, (h, t) in enumerate(crumbs)]
        bc = ld({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": items})
        return f'<nav class="crumbs" aria-label="Migas">{c}</nav>{bc}'

    wa_jose = wa("Hola, quiero consultar qué le pasa a mi equipo antes de llevarlo.")
    ab_crumbs = crumbs_only([("index.html", "Inicio"), (None, "Sobre mí")])
    q_marco = quote_literal("Marco Antonio", "Me montó la PC perfectamente y además me explicó todo con mucha paciencia. Fue muy amable, atento y profesional en todo momento.")
    q_xiny = quote_literal("Xiny", "En todo momento me mantuvo informada, tanto de los procedimientos como de los precios que iban a costar dichos servicios y pidiendo la autorización para ello, por lo que fue bastante transparente.")
    q_fran = quote_literal("Francisco D.", "Estuve informado durante todo el proceso de todo lo que se iba realizando, con buenas explicaciones y fotos.")
    q_ben = quote_literal("Ben GS", "No solo te ayuda con el software sino que te aconseja y te enseña para el futuro.")
    q_hodei = quote_literal("Hodei A.", "Era Domingo y me atendió en seguida. Era un arreglo complicado, con alguna soldadura en la placa base.")

    etapas_html = "".join(
        f'<li{" class=\"is-now\"" if real else ""}><h3>{E(etapa)}</h3><p>{E(desc) if real else f"<mark class=\"pend\">{E(desc)}</mark>"}</p></li>'
        for etapa, desc, real in JOSE_BIO["etapas"]
    )
    tags_html = "".join(f"<li>{E(tag)}</li>" for tag in JOSE_BIO["especialidades"])

    def qitem_html(tag, q, lead=False):
        autor, fecha, txt = q
        cls = "card ab-qitem ab-qitem-lead" if lead else "card ab-qitem"
        return f'<article class="{cls}"><p class="ab-qtag">{E(tag)}</p><blockquote><p>«{E(txt)}»</p></blockquote><p class="muted">{E(autor)} · {E(fecha)} · reseña en Google</p></article>'

    body = f"""<section class="ab-mesh-wrap"><div class="wrap">
{ab_crumbs}
<p class="ab-mesh-tag">L'Hospitalet de Llobregat · Taller VRPC</p>
</div></section>

<section class="wrap sec ab-split">
<aside class="card ab-profile-card">
<img class="ab-profile-img" src="{asset_img(JOSE_BIO["foto"])}" alt="{E(JOSE_BIO["foto_alt"])}" fetchpriority="high"{img_dims(JOSE_BIO["foto"])}>
<p class="ab-pend ab-photo-pend"><mark class="pend">{E(JOSE_BIO["foto_pend"])}</mark></p>
<div class="ab-profile-b">
<h2>José</h2>
<p class="ab-role">{E(JOSE_BIO["rol"])}</p>
<dl class="ab-facts">
<div><dt>Taller</dt><dd>L'Hospitalet · cita previa</dd></div>
<div><dt>Valoración</dt><dd><a class="ab-rate-link" href="opiniones.html">{ic("star")}<strong>{E(RES["nota"])} / 5</strong> ({E(RES["total"])} reseñas)</a></dd></div>
<div><dt>Experiencia</dt><dd><mark class="pend">{E(JOSE_BIO["experiencia"])}</mark></dd></div>
</dl>
<p class="ab-place">{ic("pin")}<span>{CALLE} · {CP} {CIUDAD}</span></p>
<div class="ab-tel-row"><span class="muted">Tel.: <strong id="ab3-tel">{TEL}</strong></span>{copy_btn_html("ab3-tel", f"Copiar teléfono {TEL}")}</div>
<div class="ab-profile-btns">
<a class="btn" href="{wa_jose}">{ic("wa")}Pedir cita por WhatsApp</a>
<button type="button" class="btn ghost" data-open-contact>{ic("mail")}Abrir formulario</button>
</div>
</div>
</aside>

<div class="ab-manifesto">
<h1>Un taller donde entiendes qué le pasa a tu ordenador antes de gastar un euro</h1>
<p class="ab-lead">{E(JOSE_BIO["intro_real"])}</p>
<p class="ab-bio-intro"><mark class="pend">{E(JOSE_BIO["intro_bio"])}</mark></p>

<section class="ab-man-sec" aria-labelledby="ab-bio-h">
<h2 id="ab-bio-h">Quién es José y a qué se ha dedicado</h2>
<ol class="ab-bio-timeline">{etapas_html}</ol>
<h3 class="ab-subh">En qué está especializado</h3>
<ul class="ab-tags">{tags_html}</ul>
</section>

<section class="ab-man-sec" aria-labelledby="ab-diff-h">
<h2 id="ab-diff-h">Lo que marca la diferencia en el día a día</h2>
<dl class="ab-diff">
<div><dt>Dejar el equipo a ciegas</dt><dd><strong>Revisión delante de ti:</strong> comprobáis juntos qué ocurre y qué opciones hay antes de presupuestar ni empezar.</dd></div>
<div><dt>Cambiar por cambiar</dt><dd><strong>Aprovechar lo reutilizable:</strong> busca la solución más sensata adaptándose a las piezas que siguen rindiendo bien.</dd></div>
<div><dt>Silencio hasta la entrega</dt><dd><strong>Información con fotos y mensajes:</strong> te enseña lo que necesita el equipo y cada avance mientras está en el taller.</dd></div>
<div><dt>Arreglo rápido y olvidar</dt><dd><strong>Pruebas y criterio de futuro:</strong> optimización térmica/software, test de estrés y consejos prácticos para cuidar tu PC.</dd></div>
</dl>
</section>

<section class="ab-man-sec" aria-labelledby="ab-voices-h">
<h2 id="ab-voices-h">Respaldado por lo que cuentan los clientes</h2>
<p class="muted ab-voices-sub">Fragmentos literales de reseñas en Google (a fecha de {E(RES["fecha"])}).</p>
<div class="ab-man-quotes">
{qitem_html("Paciencia y trato cercano", q_marco, lead=True)}
{qitem_html("Transparencia y autorización previa", q_xiny)}
{qitem_html("Comunicación constante con fotos", q_fran)}
{qitem_html("Consejo para el futuro", q_ben)}
{qitem_html("Averías exigentes", q_hodei)}
</div>
</section>

<div class="ab-links"><a class="more row" href="trabajos-realizados.html">Ver limpieza antes y después en el taller {ic("arrow")}</a><a class="more row" href="opiniones.html">Leer las {E(RES["total"])} opiniones en Google {ic("arrow")}</a><a class="more row" href="servicios.html">Explorar todos los servicios {ic("arrow")}</a></div>
</div>
</section>"""
    body = responsive_imgs(body, sizes="(max-width: 960px) calc(100vw - 42px), 340px", eager=1)
    write("sobre-mi.html", page("", "Sobre mí | VRPC", "Conoce a José, su trayectoria al frente de VRPC en L'Hospitalet de Llobregat y cómo trabaja.", body, "sobre-mi.html", extra_head=negocio_ld()))

    # ---- PC Gaming
    cards ="".join(f"""<a class="card pc" href="pc/{c['slug']}.html" data-brand="{c['brand']}" data-t="{E(c['title'].lower())}" data-price="{int(c['price'].replace('.', ''))}"><img src="{asset_img(c['img'])}" alt="" loading="lazy" style="view-transition-name:pc-{c['slug']}"{img_dims(c['img'])}><div class="pc-b"><span class="brand-tag {c['brand'].lower()}">{c['brand'].upper() if c['brand']=='Intel' else 'AMD'}</span><h2 class="h3">{E(c['title'])}</h2><p class="pc-price">{c['price']} €</p><span class="more">Ver ficha {ic("arrow")}</span></div></a>""" for c in pcs)
    body = head_band([("index.html", "Inicio"), (None, "PC Gaming a medida")], "PC Gaming a medida", "Explora las configuraciones AMD e Intel de VRPC. Montamos los equipos bajo pedido.") + f"""<section class="wrap sec"><search class="catalog-tools" aria-label="Filtrar y ordenar equipos PC Gaming"><div class="filters" id="filters"><button type="button" class="chip on" data-f="all" aria-pressed="true">Todos</button><button type="button" class="chip" data-f="AMD" aria-pressed="false">AMD Ryzen</button><button type="button" class="chip" data-f="Intel" aria-pressed="false">Intel</button></div>
<div class="searchrow"><label for="q">Buscar</label><div><input id="q" type="search" placeholder="Por ejemplo, Ryzen 7 o RTX 5070"><span id="count" role="status">{len(pcs)} resultados</span></div></div>
<div class="sortrow" id="sortrow" hidden><label for="orden">Ordenar</label><select id="orden" name="orden"><option value="">Orden habitual</option><option value="asc">Precio: de menor a mayor</option><option value="desc">Precio: de mayor a menor</option></select></div></search>
<p class="muted pc-note">Precios de referencia (última actualización conocida: <span class="nw">31-07-26</span>). Confirma disponibilidad y plazo de entrega al pedir cita.</p>
<div class="g4" id="grid">{cards}</div>
<div id="grid-empty" class="card empty-state" hidden>
<h2>No hay equipos con esos filtros</h2>
<p>Prueba a limpiar la búsqueda o cuéntanos qué presupuesto y uso tienes para montarte un PC Gaming a medida.</p>
<div class="btns"><button type="button" class="btn ghost" id="grid-reset">Ver todos los equipos</button><button type="button" class="btn" data-open-contact data-contact-topic="PC Gaming a medida">{ic("mail")}Pedir PC Gaming a medida</button></div>
</div></section>"""
    body = responsive_imgs(body, sizes="(max-width: 480px) calc(100vw - 62px), (max-width: 960px) calc(50vw - 49px), min(22vw, 385px)", eager=4)
    write("pc-gaming.html", page("", "PC Gaming a medida | VRPC", "Configuraciones de PC Gaming AMD Ryzen e Intel montadas bajo pedido en L'Hospitalet.", body, "pc-gaming.html"))
    for c in pcs:
        specs = [x.strip() for x in re.split(r"(?<!\b[A-Z])\.\s+", c["desc"]) if x.strip()]
        body = head_band([("../index.html", "Inicio"), ("../pc-gaming.html", "PC Gaming"), (None, E(c["title"]))], E(c["title"])) + f"""<section class="wrap sec two"><article class="card prose"><img class="cover contain" src="../{asset_img(c['img'])}" alt="Caja del equipo {E(c['title'])}" fetchpriority="high" style="view-transition-name:pc-{c['slug']}"{img_dims(c['img'])}>
<p class="price">{c['price']} € <small>precio sin descuento</small></p><ul class="list">{"".join(f"<li>{E(x.rstrip('.'))}</li>" for x in specs)}</ul>
<ul class="list"><li>Montaje bajo pedido</li><li>Windows 11 Pro licencia oficial (según configuración)</li></ul><p class="muted">Precios de referencia (última actualización conocida: 31-07-26). Confirma disponibilidad y plazo de entrega al pedir cita.</p></article>
<aside class="card side"><h2 class="h3">Pide cita para este equipo</h2><p>Te confirmamos precio, plazo de entrega y posibles cambios de componentes.</p><a class="btn" href="{wa(f"Hola, me interesa el equipo {c['title']} ({c['price']} €). ¿Está disponible?")}">{ic("wa")}Consultar por WhatsApp</a><a class="btn ghost" href="{TEL_LINK}">{ic("phone")}Llamar ahora</a></aside></section>"""
        pc_title = f"{c['title']} | PC Gaming VRPC"
        if len(pc_title) > 60:
            pc_title = f"{c['title']} | VRPC"
        body = responsive_imgs(body, sizes="min(92vw, 340px)")
        write(f"pc/{c['slug']}.html", page("", pc_title, trim_meta(c["desc"]), body, "pc-gaming.html", 1, img=asset_img(c["img"]), img_alt=f"Caja del equipo {c['title']}"))

    # ---- Blog
    bc = "".join(f"""<a class="card post" href="blog/{b['slug']}.html"><img src="{asset_img(b['img'])}" alt="" loading="lazy" style="view-transition-name:post-{b['slug']}"{img_dims(b['img'])}><div class="pc-b"><span class="cat">{b['cat']}</span><h2 class="h3">{b['t']}</h2><p>{b['d']}</p></div></a>""" for b in BLOG)
    body = head_band([("index.html", "Inicio"), (None, "Blog")], "Blog", "Guías de VRPC para cuidar, mejorar y entender tu PC Gaming.") + f'<section class="wrap sec"><div class="g3">{bc}</div></section>'
    body = responsive_imgs(body, sizes="(max-width: 760px) calc(100vw - 42px), (max-width: 960px) 45vw, 30vw", eager=3)
    write("blog.html", page("", "Blog | VRPC", "Guías para cuidar, mejorar y entender tu PC Gaming.", body, "blog.html"))
    for b in BLOG:
        more = "".join(f'<a class="more row" href="{o["slug"]}.html">{o["t"]} {ic("arrow")}</a>' for o in BLOG if o is not b)
        secs = "".join(f"<h2>{h}</h2><p>{t}</p>" for h, t in b["sections"])
        body = head_band([("../index.html", "Inicio"), ("../blog.html", "Blog"), (None, b["cat"])], b["t"], b["d"]) + f"""<section class="wrap sec two"><article class="card prose"><img class="cover" src="../{asset_img(b['img'])}" alt="{E(b['alt'])}" fetchpriority="high" style="view-transition-name:post-{b['slug']}"{img_dims(b['img'])}>{secs}<p><a class="btn" href="{wa(f"Hola, he leído la guía «{b['t']}» y quiero consultar por mi equipo.")}">{ic("cal")}Solicitar cita previa</a></p></article><aside class="card side"><h3>Más guías</h3>{more}</aside></section>""" + \
            ld({"@context": "https://schema.org", "@type": "BlogPosting", "headline": b["t"], "description": b["d"],
                "image": f"{SITE}/{asset_img(b['img'])}", "url": "%%URL%%",
                "mainEntityOfPage": {"@type": "WebPage", "@id": "%%URL%%"}, "inLanguage": "es",
                "author": {"@id": SITE + "/#negocio"}, "publisher": {"@id": SITE + "/#negocio"}})
        body = responsive_imgs(body, sizes="min(92vw, 780px)", eager=1)
        write(f"blog/{b['slug']}.html", page("", f"{b['t']} | Blog VRPC", b["d"], body, "blog.html", 1, extra_head=negocio_ld(), img=asset_img(b["img"]), og_type="article", img_alt=b["alt"]))

    # ---- Contacto / ubicación / legales
    body = head_band([("index.html", "Inicio"), (None, "Contacto")], "Contacto", "Contacta con VRPC para concertar una cita antes de traer tu ordenador.") + f"""<section class="wrap sec"><div class="g2"><div class="card box"><h2>Pide cita</h2><p>Ten a mano el modelo del equipo y una descripción de la avería o de la mejora que quieres hacer.</p><div class="btns"><a class="btn" href="{wa(chr(10).join(["Hola, quiero pedir cita.", "Equipo (modelo): ", "Qué le pasa o qué quiero mejorar: "]))}">{ic("wa")}Pedir cita por WhatsApp</a><a class="btn ghost" href="{TEL_LINK}">{ic("phone")}{TEL}</a></div><div class="fh-row ct-copy-tel"><span class="muted">Teléfono: <strong id="ct-tel">{TEL}</strong></span>{copy_btn_html("ct-tel", f"Copiar teléfono {TEL}")}</div></div>
<div class="card box"><h2>Cómo llegar</h2><p>{DIR}<br>Atención con cita previa.</p><a class="btn ghost" href="{E(MAPS)}" rel="noopener">{ic("pin")}Abrir mapa</a></div>
<div class="card box"><h2>Correo</h2><div class="fh-row"><a id="ct-mail" class="fh-big" href="mailto:{MAIL}">{MAIL}</a>{copy_btn_html("ct-mail", f"Copiar correo {MAIL}")}</div><div class="btns"><button type="button" class="btn ghost" data-open-contact>{ic("mail")}Abrir formulario de consulta</button></div></div></div></section>""" + faq_block(["precio_antes", "plazo", "remota", "pago"])
    write("contacto.html", page("", "Contacto | VRPC", "Contacto y cita previa en VENTAREPARACIONPC, L'Hospitalet de Llobregat.", body, "contacto.html", extra_head=negocio_ld()))
    body = head_band([("index.html", "Inicio"), (None, "Ubicación")], "Ubicación") + f'<section class="wrap sec"><div class="card box"><p>{DIR}</p><p>Atención con cita previa. Teléfono: <a href="{TEL_LINK}">{TEL}</a></p><a class="btn" href="{E(MAPS)}" rel="noopener">{ic("pin")}Abrir mapa</a></div></section>'
    write("ubicacion.html", page("", "Ubicación | VRPC", "Dónde está VentaReparacionPC: Carrer de les Aigües del Llobregat, 115, interior, 08906 L'Hospitalet de Llobregat. Atención con cita previa.", body, extra_head=negocio_ld()))
    # Textos legales: ver tools/legal.py (datos del titular en DATOS; lo que falte sale marcado como PENDIENTE)
    legal.PENDIENTES.clear()
    for slug, t, fn in (("aviso-legal", "Aviso legal", legal.aviso_legal), ("politica-de-cookies", "Política de cookies", legal.cookies)):
        body = head_band([("index.html", "Inicio"), (None, t)], t) + fn()
        write(f"{slug}.html", page("", f"{t} | VRPC", t, body))

    # ---- 404 (fuera de sitemap, sin canonical, noindex siempre, rutas resueltas via <base>)
    body = '<section class="band"><div class="wrap"><h1>Página no encontrada</h1><p>La dirección que buscas no existe o ha cambiado de ubicación.</p></div></section>' \
           '<section class="wrap sec"><div class="card box"><p>Puedes volver al inicio o ir directamente a las secciones principales del taller y de equipos PC Gaming.</p>' \
           '<div class="btns"><a class="btn" href="index.html">Ir al inicio</a><a class="btn ghost" href="servicios.html">Servicios</a><a class="btn ghost" href="pc-gaming.html">PC Gaming</a><a class="btn ghost" href="blog.html">Blog</a><a class="btn ghost" href="contacto.html">Contacto</a></div></div></section>'
    write("404.html", page("", "Página no encontrada | VRPC", "La página solicitada no existe en VentaReparacionPC.", body, is_404=True))

    # logo independiente de fuentes del sistema + manifest.webmanifest
    write("assets/img/logo.svg", f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 140 42" width="140" height="42" color="#1d5fd1">{LOGO_PATHS.replace("var(--brand-sub, #0f2a5c)", "#0f2a5c")}</svg>')
    write("manifest.webmanifest", json.dumps({
        "name": "VentaReparacionPC",
        "short_name": "VRPC",
        "description": "Servicio técnico, mantenimiento y PC Gaming a medida en L'Hospitalet de Llobregat.",
        "start_url": "./index.html",
        "display": "standalone",
        "background_color": "#f6f9ff",
        "theme_color": "#1d5fd1",
        "lang": "es",
        "icons": [
            {"src": "assets/icons/icon-192.png", "sizes": "192x192", "type": "image/png"},
            {"src": "assets/icons/icon-512.png", "sizes": "512x512", "type": "image/png"},
        ],
    }, ensure_ascii=False, indent=2))
    # ---- redirecciones desde las URLs antiguas, sitemap y robots
    redirects = dict(REDIRECTS)
    for c in pcs:
        if c.get("old"):
            redirects[c["old"]] = f"pc/{c['slug']}.html"
    # variante "-a" que figuraba en el sitemap antiguo: misma configuración
    redirects.setdefault("ryzen-7-7800x3d-rtx5070-32-gb-1-tb-r.l.-a.html", "pc/ryzen-7-7800x3d-rtx5070-32-gb-1-tb-r-l.html")
    for old, new in redirects.items():
        write_redirect(old, new)
    def _has_pendiente(val):
        if isinstance(val, str):
            return "[PENDIENTE:" in val
        if isinstance(val, dict):
            return any(_has_pendiente(v) for v in val.values())
        if isinstance(val, (list, tuple, set)):
            return any(_has_pendiente(v) for v in val)
        return False

    legales = {"aviso-legal.html", "politica-de-cookies.html"} if legal.PENDIENTES else set()   # con datos pendientes: fuera del sitemap
    sobre_mi_pend = _has_pendiente(JOSE_BIO)
    if sobre_mi_pend:
        legales.add("sobre-mi.html")
    urls = "".join(f"<url><loc>{url_of(x)}</loc></url>\n" for x in SITEMAP if x not in legales)
    if legal.PENDIENTES:
        print("AVISO legal: faltan datos del titular en tools/legal.py ->", ", ".join(legal.PENDIENTES))
    if sobre_mi_pend:
        print("AVISO sobre-mi: faltan datos de José en JOSE_BIO (excluida de sitemap.xml)")
    if not RESENAS or not RES["fecha"] or not RES["escribir"]:
        print("AVISO reseñas: pendiente en build.py -> " + ", ".join(k for k, v in (("RESENAS (textos reales)", RESENAS), ("RES['fecha']", RES["fecha"]), ("RES['escribir']", RES["escribir"])) if not v))
    write("sitemap.xml", f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}</urlset>\n')
    write("robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n")
    write(".nojekyll", "", sitemap=False)
    print("ok", len(pcs), "PCs ·", len(SITEMAP), "páginas ·", len(redirects), "redirecciones ·", "INDEXABLE" if INDEXAR else "noindex")

if __name__ == "__main__":
    build()
