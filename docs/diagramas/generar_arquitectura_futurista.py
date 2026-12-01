"""
Genera docs/arquitectura-futurista.drawio: la arquitectura segmentada (9 VLANs) con estilo futurista
(fondo oscuro, neón) y TRÁFICO EMULADO: conexiones animadas (flowAnimation) coloreadas por clase de tráfico.

Las tasas de tráfico son valores de ejemplo, no mediciones. Los equipos emulados llevan borde punteado.
Uso: python generar_arquitectura_futurista.py logos
Logos: Simple Icons (marcas registradas de sus dueños). Sin datos identificables.
"""
import base64
import sys
from pathlib import Path
from xml.sax.saxutils import escape

LOGOS = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("logos")
SALIDA = Path(__file__).with_name("arquitectura-futurista.drawio")
celdas, _n = [], [0]

# ---------------------------------------------------------------- paleta neón
FONDO, PANEL, PANEL2 = "#070B1A", "#0D1530", "#090F24"
TEXTO, SUAVE = "#E6F1FF", "#8FA3C7"
CIAN, MAGENTA, LIMA, AMBAR, VIOLETA, ROJO, AZUL = "#00E5FF", "#FF2BD6", "#39FF14", "#FFB000", "#9D7BFF", "#FF3B5C", "#3D8BFF"
ORBITRON = "fontFamily=Orbitron;fontSource=https%3A%2F%2Ffonts.googleapis.com%2Fcss%3Ffamily%3DOrbitron;"

SVG_REFRI = (f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 50 80'><rect x='2' y='2' width='46' height='76' rx='5' "
             f"fill='#0E1A3A' stroke='{CIAN}' stroke-width='3'/><line x1='2' y1='30' x2='48' y2='30' stroke='{CIAN}' "
             f"stroke-width='3'/><rect x='38' y='10' width='4' height='14' rx='2' fill='{CIAN}'/><rect x='38' y='38' "
             f"width='4' height='22' rx='2' fill='{CIAN}'/></svg>")
SVG_LAVADORA = (f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 60 70'><rect x='2' y='2' width='56' height='66' rx='5' "
                f"fill='#0E1A3A' stroke='{CIAN}' stroke-width='3'/><line x1='2' y1='16' x2='58' y2='16' stroke='{CIAN}' "
                f"stroke-width='3'/><circle cx='12' cy='9' r='3' fill='{CIAN}'/><circle cx='22' cy='9' r='3' fill='{CIAN}'/>"
                f"<circle cx='30' cy='42' r='17' fill='#070B1A' stroke='{CIAN}' stroke-width='3'/><circle cx='30' cy='42' "
                f"r='10' fill='none' stroke='{MAGENTA}' stroke-width='2'/></svg>")


def nid(p):
    _n[0] += 1
    return f"{p}{_n[0]}"


def uri_svg(texto=None, marca=None):
    datos = texto.encode() if texto else (LOGOS / f"{marca}.svg").read_bytes()
    return "data:image/svg+xml," + base64.b64encode(datos).decode()


def esc(t):
    return escape(t, {'"': "&quot;"})


def etiqueta(titulo, detalle=""):
    t = f"<b>{titulo}</b>"
    if detalle:
        t += f"<br><font color='{SUAVE}' style='font-size: 10px;'>{detalle}</font>"
    return esc(t)


def vertice(valor, estilo, x, y, w, h, padre="1", prefijo="v"):
    i = nid(prefijo)
    celdas.append(f'<mxCell id="{i}" value="{valor}" style="{estilo}" vertex="1" parent="{padre}">'
                  f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')
    return i


ICONO = (f"html=1;outlineConnect=0;fillColor=#0E1A3A;strokeColor={CIAN};gradientColor=none;strokeWidth=2;"
         f"verticalLabelPosition=bottom;verticalAlign=top;labelPosition=center;align=center;fontSize=11;"
         f"fontColor={TEXTO};shape=mxgraph.networks.")
IMAGEN = f"shape=image;html=1;imageAspect=1;aspect=fixed;verticalLabelPosition=bottom;verticalAlign=top;fontSize=11;fontColor={TEXTO};"


def insignia(marca, x, y, padre):
    """Logo sobre un círculo blanco, para que se lea en fondo oscuro."""
    vertice("", f"ellipse;html=1;fillColor=#FFFFFF;strokeColor={CIAN};strokeWidth=1;", x, y, 26, 26, padre, "b")
    vertice("", f"shape=image;html=1;imageAspect=1;aspect=fixed;image={uri_svg(marca=marca)};", x + 5, y + 5, 16, 16, padre, "l")


def equipo(forma, titulo, detalle, x, y, w, h, padre="1", marca=None, emulado=False, color=CIAN):
    estilo = ICONO + forma + f";strokeColor={color};" + ("dashed=1;dashPattern=4 3;" if emulado else "")
    i = vertice(etiqueta(titulo, detalle), estilo, x, y, w, h, padre, "d")
    if marca:
        insignia(marca, x + w - 12, y - 14, padre)
    return i


def pictograma(svg, titulo, detalle, x, y, w, h, padre, marca=None):
    i = vertice(etiqueta(titulo, detalle), IMAGEN + f"image={uri_svg(texto=svg)};", x, y, w, h, padre, "p")
    if marca:
        insignia(marca, x + w - 12, y - 14, padre)
    return i


def logo_servicio(marca, titulo, detalle, x, y, lado=56, padre="1"):
    vertice("", f"rounded=1;arcSize=20;html=1;fillColor=#FFFFFF;strokeColor={CIAN};strokeWidth=2;", x - 6, y - 6,
            lado + 12, lado + 12, padre, "b")
    return vertice(etiqueta(titulo, detalle), IMAGEN + f"image={uri_svg(marca=marca)};spacingTop=8;", x, y, lado, lado, padre, "s")


def zona(titulo, x, y, w, h, color, padre="1", punteada=False):
    estilo = (f"swimlane;whiteSpace=wrap;html=1;rounded=1;arcSize=5;startSize=30;fontSize=12;fontStyle=1;"
              f"fillColor={PANEL};swimlaneFillColor={PANEL};strokeColor={color};fontColor={color};strokeWidth=2;"
              f"{ORBITRON}{'dashed=1;dashPattern=6 3;' if punteada else ''}")
    return vertice(esc(titulo), estilo, x, y, w, h, padre, "z")


def caja(html, x, y, w, h, borde=CIAN, extra="", padre="1", relleno=PANEL):
    estilo = (f"rounded=1;whiteSpace=wrap;html=1;arcSize=4;align=left;verticalAlign=top;spacing=12;fontSize=11;"
              f"fillColor={relleno};strokeColor={borde};strokeWidth=2;fontColor={TEXTO};{extra}")
    return vertice(esc(html), estilo, x, y, w, h, padre, "c")


def nota(texto, x, y, w, padre, color=SUAVE):
    vertice(esc(texto), f"text;html=1;align=left;verticalAlign=top;fontSize=10;fontColor={color};whiteSpace=wrap;",
            x, y, w, 34, padre, "n")


def flujo(o, d, texto="", color=CIAN, ancho=2, animado=True, punteada=False, extra="", padre="1"):
    estilo = (f"edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;strokeWidth={ancho};strokeColor={color};endArrow=block;"
              f"endFill=1;fontSize=10;fontColor={color};labelBackgroundColor={FONDO};"
              f"{'flowAnimation=1;' if animado else ''}{'dashed=1;' if punteada else ''}{extra}")
    celdas.append(f'<mxCell id="{nid("e")}" value="{esc(texto)}" style="{estilo}" edge="1" parent="{padre}" '
                  f'source="{o}" target="{d}"><mxGeometry relative="1" as="geometry"/></mxCell>')


# ================================================================= título
vertice(esc(f"<span style='font-size: 24px;'>RED DOMÉSTICA · SEGMENTADA · OBSERVADA</span><br>"
            f"<font color='{SUAVE}' style='font-size: 12px; font-family: Helvetica;'>9 VLANs · firewall entre segmentos · "
            f"DNS filtrado · QoS · Grafana Cloud · Telegram — tráfico emulado</font>"),
        f"text;html=1;align=left;verticalAlign=middle;fontColor={CIAN};fontStyle=1;{ORBITRON}", 40, 20, 1200, 64)

# ================================================================= borde de la red
internet = vertice(etiqueta("INTERNET", "fibra"), f"html=1;shape=mxgraph.networks.cloud;fillColor=#0E1A3A;strokeColor={CIAN};"
                   f"strokeWidth=2;verticalLabelPosition=bottom;verticalAlign=top;fontSize=11;fontColor={TEXTO};", 40, 120, 120, 70)
huawei = equipo("wireless_modem", "Módem Huawei", "ONT del proveedor", 230, 108, 90, 76, marca="huawei")
litebeam = equipo("satellite_dish", "Ubiquiti LiteBeam M5", "antena 5 GHz", 410, 108, 76, 76, marca="ubiquiti")
router = equipo("router", "MIKROTIK hEX", "RouterOS 7.25 · núcleo", 600, 128, 160, 46, marca="mikrotik", color=AZUL)
celular = equipo("mobile", "Celular Android", "respaldo USB", 450, 255, 34, 68, marca="android")
usb = equipo("usb_stick", "Memoria USB", "log DNS + copias", 820, 220, 30, 66)

funciones = caja(f"<b style='color: {CIAN};'>NÚCLEO · SERVICIOS</b><br>• Firewall entre VLANs (denegar por defecto)<br>"
                 "• DHCP + DNS filtrado por VLAN<br>• Bloqueo de DoH / DoT<br>• QoS: voz &gt; video &gt; resto<br>"
                 "• Scripts: alertas, métricas, copias", 900, 98, 300, 128, borde=AZUL)

grafana = logo_servicio("grafana", "Grafana Cloud", "métricas cada minuto", 1340, 100)
telegram = logo_servicio("telegram", "Bot de Telegram", "alertas en tiempo real", 1520, 100)

switch = equipo("switch", "Switch PoE gestionable", "propuesto · troncal cableada", 600, 330, 160, 40, emulado=True, color=AZUL)
ap = equipo("wireless_hub", "Access Point con VLAN", "propuesto: hAP ax lite · 1 SSID por VLAN", 950, 296, 90, 76,
            marca="mikrotik", emulado=True, color=AZUL)

flujo(internet, huawei, "fibra", CIAN, 3)
flujo(huawei, litebeam, "Wi-Fi 5 GHz · ≈ 60 Mbps (cuello de botella)", ROJO, 3, punteada=True)
flujo(litebeam, router, "WAN", CIAN, 3)
flujo(celular, router, "respaldo", AMBAR, 2, punteada=True, extra="exitX=1;exitY=0.3;entryX=0.2;entryY=1;")
flujo(router, usb, "", SUAVE, 1, animado=False, extra="exitX=1;exitY=0.8;entryX=0.5;entryY=0;")
flujo(router, funciones, "", AZUL, 2, animado=False, extra="endArrow=none;")
flujo(funciones, grafana, "métricas · HTTPS", AMBAR, 2)
flujo(grafana, telegram, "si el router calla", AMBAR, 2, punteada=True)
flujo(funciones, telegram, "alertas · HTTPS", CIAN, 2, extra="exitX=1;exitY=0.85;entryX=0.5;entryY=1;")
flujo(router, switch, "troncal VLAN 10–90", AZUL, 4)
flujo(switch, ap, "troncal", AZUL, 3, punteada=True)

# ================================================================= segmentos + buses troncales
seg = zona("SEGMENTOS (VLAN) · cada flujo pasa por el firewall del núcleo", 40, 450, 1240, 800, "#2B3A6B")
flujo(ap, seg, "SSIDs: Personal · IoT · Invitados", AZUL, 2, punteada=True, extra="exitX=0.5;exitY=1;entryX=0.8;entryY=0;")

W, H = 370, 230
col = [15, 433, 851]
fila = [50, 300, 550]
bus_a = vertice(esc("<b>BUS A</b>"), f"rounded=1;html=1;fillColor={CIAN};strokeColor=none;opacity=70;fontColor={CIAN};"
                f"labelPosition=center;verticalLabelPosition=top;verticalAlign=bottom;fontSize=10;{ORBITRON}", 405, 50, 8, 730, seg, "u")
bus_b = vertice(esc("<b>BUS B</b>"), f"rounded=1;html=1;fillColor={CIAN};strokeColor=none;opacity=70;fontColor={CIAN};"
                f"labelPosition=center;verticalLabelPosition=top;verticalAlign=bottom;fontSize=10;{ORBITRON}", 823, 50, 8, 730, seg, "u")
flujo(bus_a, switch, "", CIAN, 3, extra="exitX=0.5;exitY=0;entryX=0.15;entryY=1;")
flujo(bus_b, switch, "", CIAN, 3, extra="exitX=0.5;exitY=0;entryX=0.85;entryY=1;")
ENTRADA = [0.16, 0.5, 0.84]   # altura relativa de cada fila sobre los buses


def al_bus(z, bus, f, color, izquierda):
    lado = "exitX=0;entryX=1;" if izquierda else "exitX=1;entryX=0;"
    flujo(z, bus, "", color, 3, extra=f"{lado}exitY=0.5;entryY={ENTRADA[f]};")


# --- fila 1
z10 = zona("VLAN 10 · CONFIABLE", col[0], fila[0], W, H, CIAN, seg)
equipo("desktop_pc", "PC de trabajo", "administra la red", 50, 55, 80, 70, z10)
equipo("laptop", "Laptop", "", 230, 68, 90, 50, z10, emulado=True)
nota("Tráfico emulado: navegación y trabajo · ≈ 8 Mbps · datos (cian)", 15, 185, 340, z10, CIAN)
al_bus(z10, bus_a, 0, CIAN, False)

z20 = zona("VLAN 20 · PERSONAL", col[1], fila[0], W, H, CIAN, seg)
equipo("mobile", "Samsung", "", 45, 55, 36, 72, z20, marca="samsung")
equipo("mobile", "Xiaomi", "", 150, 55, 36, 72, z20, marca="xiaomi")
equipo("tablet", "Tablet", "iPad", 250, 62, 80, 56, z20, marca="apple")
nota("Tráfico emulado: redes sociales y video · ≈ 12 Mbps · datos (cian)", 15, 185, 340, z20, CIAN)
al_bus(z20, bus_b, 0, CIAN, False)

z90 = zona("VLAN 90 · INVITADOS", col[2], fila[0], W, H, SUAVE, seg, punteada=True)
equipo("users", "Visitas", "", 60, 50, 64, 72, z90, emulado=True, color=SUAVE)
nota("Solo internet, tope de 10 Mbps. No ve ningún otro segmento.", 160, 70, 190, z90)
nota("Tráfico emulado: ≈ 3 Mbps · datos (gris)", 15, 185, 340, z90)
al_bus(z90, bus_b, 0, SUAVE, True)

# --- fila 2
z30 = zona("VLAN 30 · IoT ENTRETENIMIENTO", col[0], fila[1], W, H, MAGENTA, seg)
equipo("monitor", "Smart TV", "", 60, 60, 72, 58, z30, marca="samsung", color=MAGENTA)
equipo("monitor", "Chromecast", "QoS 15 Mbps garantizados", 230, 60, 72, 58, z30, marca="google", color=MAGENTA)
nota("Tráfico emulado: streaming 1080p · ≈ 8 Mbps · video (magenta)", 15, 185, 340, z30, MAGENTA)
al_bus(z30, bus_a, 1, MAGENTA, False)

z40 = zona("VLAN 40 · IoT HOGAR", col[1], fila[1], W, H, AMBAR, seg, punteada=True)
pictograma(SVG_REFRI, "Refrigeradora", "", 40, 50, 46, 74, z40, marca="lg")
pictograma(SVG_LAVADORA, "Lavadora", "", 160, 55, 58, 68, z40, marca="bosch")
logo_servicio("googlehome", "Altavoz", "asistente de voz", 292, 62, 40, z40)
nota("Tráfico emulado: telemetría a la nube · ≈ 50 kbps · IoT (ámbar)", 15, 185, 340, z40, AMBAR)
al_bus(z40, bus_b, 1, AMBAR, False)

z70 = zona("VLAN 70 · IMPRESIÓN", col[2], fila[1], W, H, VIOLETA, seg, punteada=True)
equipo("printer", "Impresora", "", 60, 45, 80, 80, z70, marca="hp", color=VIOLETA)
nota("Recibe trabajos de VLAN 10 y 20. Sin internet.", 170, 70, 180, z70)
nota("Tráfico emulado: trabajos de impresión · ráfagas · impresión (violeta)", 15, 185, 340, z70, VIOLETA)
al_bus(z70, bus_b, 1, VIOLETA, True)

# --- fila 3
z50 = zona("VLAN 50 · VIDEOVIGILANCIA", col[0], fila[2], W, H, MAGENTA, seg, punteada=True)
c1 = equipo("security_camera", "Cámara", "entrada", 15, 55, 66, 50, z50, emulado=True, color=MAGENTA)
c2 = equipo("security_camera", "Cámara", "patio", 100, 55, 66, 50, z50, emulado=True, color=MAGENTA)
c3 = equipo("security_camera", "Timbre", "con cámara", 185, 55, 66, 50, z50, marca="ring", emulado=True, color=MAGENTA)
nvr = equipo("nas_filer", "NVR", "grabador local", 275, 140, 80, 30, z50, emulado=True, color=MAGENTA)
for c in (c1, c2, c3):
    flujo(c, nvr, "", MAGENTA, 2, extra="exitX=0.5;exitY=1;entryX=0;entryY=0.5;")
nota("Tráfico emulado: 3 × 4 Mbps → NVR · video local, SIN internet", 15, 188, 340, z50, MAGENTA)
al_bus(z50, bus_a, 2, MAGENTA, False)

z60 = zona("VLAN 60 · TELEFONÍA IP", col[1], fila[2], W, H, LIMA, seg, punteada=True)
t1 = equipo("phone_2", "Teléfono IP", "sala", 50, 55, 66, 60, z60, marca="cisco", emulado=True, color=LIMA)
t2 = equipo("phone_2", "Teléfono IP", "estudio", 220, 55, 66, 60, z60, marca="cisco", emulado=True, color=LIMA)
flujo(t1, t2, "llamada interna", LIMA, 2, extra="exitX=1;exitY=0.5;entryX=0;entryY=0.5;startArrow=block;startFill=1;")
nota("Tráfico emulado: ≈ 100 kbps por llamada · voz (lima) · prioridad máxima", 15, 185, 340, z60, LIMA)
al_bus(z60, bus_b, 2, LIMA, False)

z80 = zona("VLAN 80 · CONTROL DE ACCESO", col[2], fila[2], W, H, ROJO, seg, punteada=True)
lector = equipo("biometric_reader", "Lectora biométrica", "huella", 50, 48, 44, 74, z80, emulado=True, color=ROJO)
puerta = equipo("secured", "Cerradura eléctrica", "puerta principal", 230, 50, 56, 70, z80, emulado=True, color=ROJO)
flujo(lector, puerta, "abrir", ROJO, 2, extra="exitX=1;exitY=0.5;entryX=0;entryY=0.5;")
nota("Aislada. Cada apertura o intento fallido → alerta a Telegram.", 15, 185, 340, z80, ROJO)
al_bus(z80, bus_b, 2, ROJO, True)

# --- un intento bloqueado, para mostrar la segmentación en acción
flujo(z30, z10, "✕ BLOQUEADO · IoT → Confiable", ROJO, 3, animado=False, punteada=True,
      extra="exitX=0.2;exitY=0;entryX=0.2;entryY=1;endArrow=cross;endFill=0;")

# ================================================================= panel de reglas y leyenda de tráfico
caja(f"<b style='color: {CIAN}; font-size: 13px;'>REGLAS ENTRE SEGMENTOS</b><br><br>"
     f"<table style='font-size: 10px; color: {TEXTO};' cellpadding='3'>"
     "<tr><td><b>Origen</b></td><td><b>Puede llegar a</b></td></tr>"
     "<tr><td>10 Confiable</td><td>Todos (administración)</td></tr>"
     "<tr><td>20 Personal</td><td>Internet · 70 · 30 (transmitir)</td></tr>"
     "<tr><td>30 IoT entret.</td><td>Solo internet</td></tr>"
     "<tr><td>40 IoT hogar</td><td>Solo la nube del fabricante</td></tr>"
     "<tr><td>50 Video</td><td>Solo el NVR</td></tr>"
     "<tr><td>60 Telefonía</td><td>Solo el proveedor SIP</td></tr>"
     "<tr><td>70 Impresión</td><td>Nada (solo responde)</td></tr>"
     "<tr><td>80 Acceso</td><td>Nada (aislada)</td></tr>"
     "<tr><td>90 Invitados</td><td>Solo internet · 10 Mbps</td></tr></table><br>"
     "• DNS filtrado y DoH bloqueado en todas<br>• Solo la VLAN 10 administra el router<br>"
     "• Equipo nuevo en cualquier VLAN → alerta", 1310, 450, 400, 470, borde=CIAN)

caja(f"<b style='color: {CIAN}; font-size: 13px;'>TRÁFICO EMULADO</b><br><br>"
     f"<font color='{LIMA}'>━━━</font>  Voz IP · prioridad máxima<br>"
     f"<font color='{MAGENTA}'>━━━</font>  Video (TV, cámaras)<br>"
     f"<font color='{CIAN}'>━━━</font>  Datos de usuarios<br>"
     f"<font color='{AMBAR}'>━━━</font>  Telemetría IoT y métricas<br>"
     f"<font color='{VIOLETA}'>━━━</font>  Impresión<br>"
     f"<font color='{ROJO}'>━ ━ ✕</font>  Bloqueado por el firewall<br><br>"
     f"<font color='{SUAVE}'>Líneas animadas = flujo activo. Las tasas son de ejemplo, no mediciones.<br>"
     "Borde punteado = equipo emulado o propuesto.<br>"
     "<span style='font-size: 9px;'>Logos: Simple Icons · marcas registradas de sus dueños.</span></font>",
     1310, 940, 400, 260, borde=MAGENTA)

xml = (f'<mxfile host="app.diagrams.net" agent="Claude Code"><diagram id="arquitectura-futurista" name="Arquitectura futurista">'
       f'<mxGraphModel dx="1760" dy="1300" grid="0" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" fold="1" '
       f'page="1" pageScale="1" pageWidth="1760" pageHeight="1300" background="{FONDO}" math="0" shadow="0"><root>'
       f'<mxCell id="0"/><mxCell id="1" parent="0"/>' + "".join(celdas) + "</root></mxGraphModel></diagram></mxfile>")
SALIDA.write_text(xml, encoding="utf-8")
print(f"Generado: {SALIDA.name} ({len(celdas)} elementos, {SALIDA.stat().st_size // 1024} KB)")
