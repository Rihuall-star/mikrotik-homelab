"""
Genera docs/arquitectura-segmentada.drawio: arquitectura OBJETIVO de la red con 9 VLANs, incluyendo
equipos IoT emulados (cámaras, telefonía IP, impresora, electrodomésticos, control de acceso).

Lo existente se dibuja con borde continuo; lo emulado o propuesto, con borde punteado.
Uso: python generar_arquitectura_segmentada.py logos
Logos: Simple Icons (marcas registradas de sus dueños, solo para identificar productos). Sin datos identificables.
"""
import base64
import sys
from pathlib import Path
from xml.sax.saxutils import escape

LOGOS = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("logos")
SALIDA = Path(__file__).with_name("arquitectura-segmentada.drawio")
celdas, _n = [], [0]

# Pictogramas propios (draw.io no trae refrigeradora ni lavadora)
SVG_REFRI = ("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 50 80'><rect x='2' y='2' width='46' height='76' rx='5' "
             "fill='#CCCCCC' stroke='#6881B3' stroke-width='3'/><line x1='2' y1='30' x2='48' y2='30' stroke='#6881B3' "
             "stroke-width='3'/><rect x='38' y='10' width='4' height='14' rx='2' fill='#6881B3'/><rect x='38' y='38' "
             "width='4' height='22' rx='2' fill='#6881B3'/></svg>")
SVG_LAVADORA = ("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 60 70'><rect x='2' y='2' width='56' height='66' rx='5' "
                "fill='#CCCCCC' stroke='#6881B3' stroke-width='3'/><line x1='2' y1='16' x2='58' y2='16' stroke='#6881B3' "
                "stroke-width='3'/><circle cx='12' cy='9' r='3' fill='#6881B3'/><circle cx='22' cy='9' r='3' fill='#6881B3'/>"
                "<circle cx='30' cy='42' r='17' fill='#ffffff' stroke='#6881B3' stroke-width='3'/><circle cx='30' cy='42' "
                "r='10' fill='none' stroke='#6881B3' stroke-width='2'/></svg>")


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
        t += f"<br><font color='#555555' style='font-size: 10px;'>{detalle}</font>"
    return esc(t)


def vertice(valor, estilo, x, y, w, h, padre="1", prefijo="v"):
    i = nid(prefijo)
    celdas.append(f'<mxCell id="{i}" value="{valor}" style="{estilo}" vertex="1" parent="{padre}">'
                  f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')
    return i


ICONO = ("html=1;outlineConnect=0;fillColor=#CCCCCC;strokeColor=#6881B3;gradientColor=none;strokeWidth=2;"
         "verticalLabelPosition=bottom;verticalAlign=top;labelPosition=center;align=center;fontSize=11;"
         "shape=mxgraph.networks.")
IMAGEN = "shape=image;html=1;imageAspect=1;aspect=fixed;verticalLabelPosition=bottom;verticalAlign=top;fontSize=11;"


def insignia(marca, x, y, padre, lado=24):
    vertice("", f"shape=image;html=1;imageAspect=1;aspect=fixed;image={uri_svg(marca=marca)};", x, y, lado, lado, padre, "l")


def equipo(forma, titulo, detalle, x, y, w, h, padre="1", marca=None, emulado=False):
    estilo = ICONO + forma + ";" + ("dashed=1;dashPattern=4 3;" if emulado else "")
    i = vertice(etiqueta(titulo, detalle), estilo, x, y, w, h, padre, "d")
    if marca:
        insignia(marca, x + w - 10, y - 12, padre)
    return i


def pictograma(svg, titulo, detalle, x, y, w, h, padre, marca=None):
    i = vertice(etiqueta(titulo, detalle), IMAGEN + f"image={uri_svg(texto=svg)};", x, y, w, h, padre, "p")
    if marca:
        insignia(marca, x + w - 10, y - 12, padre)
    return i


def logo_equipo(marca, titulo, detalle, x, y, lado, padre="1"):
    return vertice(etiqueta(titulo, detalle), IMAGEN + f"image={uri_svg(marca=marca)};", x, y, lado, lado, padre, "s")


def zona(titulo, x, y, w, h, relleno, borde, padre="1", punteada=False):
    estilo = (f"swimlane;whiteSpace=wrap;html=1;rounded=1;arcSize=4;startSize=28;fontSize=12;fillColor={relleno};"
              f"strokeColor={borde};swimlaneFillColor={relleno};{'dashed=1;' if punteada else ''}")
    return vertice(esc(titulo), estilo, x, y, w, h, padre, "z")


def caja(html, x, y, w, h, relleno="#ffffff", borde="#999999", extra="", padre="1"):
    estilo = (f"rounded=1;whiteSpace=wrap;html=1;arcSize=4;align=left;verticalAlign=top;spacing=10;fontSize=11;"
              f"fillColor={relleno};strokeColor={borde};{extra}")
    return vertice(esc(html), estilo, x, y, w, h, padre, "c")


def nota(texto, x, y, w, padre):
    vertice(esc(f"<i>{texto}</i>"), "text;html=1;align=left;verticalAlign=top;fontSize=10;fontColor=#555555;whiteSpace=wrap;",
            x, y, w, 30, padre, "n")


def arista(o, d, texto="", color="#6881B3", punteada=False, extra=""):
    estilo = (f"edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;strokeWidth=2;strokeColor={color};endArrow=block;"
              f"endFill=1;fontSize=10;labelBackgroundColor=#ffffff;{'dashed=1;' if punteada else ''}{extra}")
    celdas.append(f'<mxCell id="{nid("e")}" value="{esc(texto)}" style="{estilo}" edge="1" parent="1" source="{o}" '
                  f'target="{d}"><mxGeometry relative="1" as="geometry"/></mxCell>')


# ------------------------------------------------------------------ título
caja("<b style='font-size: 20px;'>Red doméstica segmentada: 9 VLANs, cada dispositivo en su lugar</b><br>"
     "<font color='#555555' style='font-size: 12px;'>MikroTik como firewall entre segmentos · DNS filtrado · QoS · "
     "métricas en Grafana Cloud · alertas en Telegram</font>", 40, 20, 1100, 60, relleno="none", borde="none")

# ------------------------------------------------------------------ borde de la red (lo existente)
internet = vertice(etiqueta("Internet", "fibra"), "html=1;shape=mxgraph.networks.cloud;fillColor=#CCCCCC;strokeColor=#6881B3;"
                   "strokeWidth=2;verticalLabelPosition=bottom;verticalAlign=top;fontSize=11;", 40, 115, 120, 70)
huawei = equipo("wireless_modem", "Módem Huawei", "ONT del proveedor", 230, 105, 90, 76, marca="huawei")
litebeam = equipo("satellite_dish", "Ubiquiti LiteBeam M5", "antena 5 GHz · bridge", 410, 105, 76, 76, marca="ubiquiti")
router = equipo("router", "MikroTik hEX", "RouterOS 7.25 · firewall entre VLANs", 600, 125, 160, 46, marca="mikrotik")
celular = equipo("mobile", "Celular Android", "respaldo USB", 450, 250, 34, 68, marca="android")
usb = equipo("usb_stick", "Memoria USB", "log DNS + copias", 820, 215, 30, 66)

funciones = caja("<b>Servicios del router</b><br>• Firewall entre VLANs (política por defecto: denegar)<br>"
                 "• DHCP y DNS filtrado por VLAN<br>• Bloqueo de DoH / DoT<br>• QoS: voz IP &gt; video &gt; resto<br>"
                 "• Scripts: alertas, métricas, copias", 900, 95, 300, 125, relleno="#dae8fc", borde="#2563eb",
                 extra="strokeWidth=2;")

grafana = logo_equipo("grafana", "Grafana Cloud", "métricas + alerta «sin datos»", 1340, 95, 56)
telegram = logo_equipo("telegram", "Bot de Telegram", "alertas al celular", 1500, 95, 56)

# ------------------------------------------------------------------ distribución (propuesta)
switch = equipo("switch", "Switch PoE gestionable", "propuesto · cámaras, teléfonos, biometría", 600, 320, 160, 40, emulado=True)
ap = equipo("wireless_hub", "Access Point con VLAN", "propuesto: MikroTik hAP ax lite · 1 SSID por VLAN", 950, 290, 90, 76,
            marca="mikrotik", emulado=True)

arista(internet, huawei, "fibra", "#666666")
arista(huawei, litebeam, "Wi-Fi 5 GHz", "#b85450", punteada=True)
arista(litebeam, router, "WAN", "#666666")
arista(celular, router, "respaldo", "#666666", punteada=True, extra="exitX=1;exitY=0.3;entryX=0.2;entryY=1;")
arista(router, usb, "", "#666666", extra="exitX=1;exitY=0.8;entryX=0.5;entryY=0;")
arista(router, funciones, "", "#2563eb", extra="endArrow=none;")
arista(funciones, grafana, "métricas (HTTPS)", "#F46800")
arista(grafana, telegram, "si el router calla", "#F46800", punteada=True)
arista(funciones, telegram, "alertas (HTTPS)", "#26A5E4", extra="exitX=1;exitY=0.8;entryX=0.5;entryY=1;")
arista(router, switch, "trunk VLAN 10–90", "#2563eb")
arista(switch, ap, "trunk", "#2563eb", punteada=True)

# ------------------------------------------------------------------ segmentos
seg = zona("Segmentos (VLAN) · el firewall del MikroTik decide qué puede hablar con qué", 40, 440, 1240, 790,
           "#fafafa", "#999999")
arista(switch, seg, "VLANs cableadas (PoE)", "#2563eb", extra="exitX=0.5;exitY=1;entryX=0.45;entryY=0;")
arista(ap, seg, "SSIDs: Personal · IoT · Invitados", "#2563eb", punteada=True, extra="exitX=0.5;exitY=1;entryX=0.75;entryY=0;")

W, H = 390, 235
col = [15, 425, 835]
fila = [40, 290, 540]

z10 = zona("VLAN 10 · Confiable (cable)", col[0], fila[0], W, H, "#d5e8d4", "#82b366", seg)
equipo("desktop_pc", "PC de trabajo", "administra la red", 50, 55, 80, 70, z10)
equipo("laptop", "Laptop", "", 230, 68, 90, 50, z10, emulado=True)
nota("Existente: aislada del Wi-Fi.", 15, 190, 360, z10)

z20 = zona("VLAN 20 · Personal (Wi-Fi)", col[1], fila[0], W, H, "#ffe6cc", "#d79b00", seg)
equipo("mobile", "Samsung", "", 45, 55, 36, 72, z20, marca="samsung")
equipo("mobile", "Xiaomi", "", 150, 55, 36, 72, z20, marca="xiaomi")
equipo("tablet", "Tablet", "iPad", 250, 62, 80, 56, z20, marca="apple")
nota("Internet, impresora y transmitir a la TV.", 15, 190, 360, z20)

z90 = zona("VLAN 90 · Invitados (Wi-Fi)", col[2], fila[0], W, H, "#f5f5f5", "#666666", seg, punteada=True)
equipo("users", "Visitas", "", 60, 50, 64, 72, z90, emulado=True)
nota("Solo internet, limitado a 10 Mbps. Sin ver ningún otro segmento.", 160, 70, 210, z90)

z30 = zona("VLAN 30 · IoT entretenimiento", col[0], fila[1], W, H, "#f8cecc", "#b85450", seg)
equipo("monitor", "Smart TV", "", 60, 60, 72, 58, z30, marca="samsung")
equipo("monitor", "Chromecast", "QoS 15 Mbps", 240, 60, 72, 58, z30, marca="google")
nota("Existente: solo DNS y DHCP al router + internet.", 15, 190, 360, z30)

z40 = zona("VLAN 40 · IoT hogar (electrodomésticos)", col[1], fila[1], W, H, "#f8cecc", "#b85450", seg, punteada=True)
pictograma(SVG_REFRI, "Refrigeradora", "", 40, 50, 46, 74, z40, marca="lg")
pictograma(SVG_LAVADORA, "Lavadora", "", 160, 55, 58, 68, z40, marca="bosch")
logo_equipo("googlehome", "Altavoz", "asistente de voz", 290, 62, 48, z40)
nota("Solo internet hacia la nube de cada fabricante.", 15, 190, 360, z40)

z70 = zona("VLAN 70 · Impresión", col[2], fila[1], W, H, "#e1d5e7", "#9673a6", seg, punteada=True)
equipo("printer", "Impresora", "", 60, 45, 80, 80, z70, marca="hp")
nota("Recibe trabajos de VLAN 10 y 20. Sin internet.", 170, 70, 200, z70)

z50 = zona("VLAN 50 · Videovigilancia", col[0], fila[2], W, H, "#fff2cc", "#d6b656", seg, punteada=True)
equipo("security_camera", "Cámara", "entrada", 15, 60, 66, 50, z50, emulado=True)
equipo("security_camera", "Cámara", "patio", 105, 60, 66, 50, z50, emulado=True)
equipo("security_camera", "Timbre", "con cámara", 195, 60, 66, 50, z50, marca="ring", emulado=True)
equipo("nas_filer", "NVR", "grabador", 285, 70, 90, 32, z50, emulado=True)
nota("Sin internet: graban solo al NVR. Se ven desde VLAN 10.", 15, 190, 360, z50)

z60 = zona("VLAN 60 · Telefonía IP", col[1], fila[2], W, H, "#dae8fc", "#6c8ebf", seg, punteada=True)
equipo("phone_2", "Teléfono IP", "sala", 50, 55, 66, 60, z60, marca="cisco", emulado=True)
equipo("phone_2", "Teléfono IP", "estudio", 220, 55, 66, 60, z60, marca="cisco", emulado=True)
nota("Solo hacia el proveedor SIP. QoS de máxima prioridad.", 15, 190, 360, z60)

z80 = zona("VLAN 80 · Control de acceso (aislada)", col[2], fila[2], W, H, "#f8cecc", "#ae4132", seg, punteada=True)
equipo("biometric_reader", "Lectora biométrica", "huella", 50, 48, 44, 74, z80, emulado=True)
equipo("secured", "Cerradura eléctrica", "puerta principal", 230, 50, 56, 70, z80, emulado=True)
nota("Totalmente aislada. Cada apertura o intento fallido → alerta a Telegram.", 15, 190, 360, z80)

# ------------------------------------------------------------------ reglas entre segmentos
caja("<b style='font-size: 13px;'>Reglas del firewall entre segmentos</b><br><br>"
     "<table style='font-size: 10px; border-collapse: collapse;' cellpadding='3'>"
     "<tr><td><b>Origen</b></td><td><b>Puede llegar a</b></td></tr>"
     "<tr><td>10 Confiable</td><td>Todos (administración)</td></tr>"
     "<tr><td>20 Personal</td><td>Internet, 70 Impresión, 30 (transmitir)</td></tr>"
     "<tr><td>30 IoT entret.</td><td>Solo internet</td></tr>"
     "<tr><td>40 IoT hogar</td><td>Solo internet (nube del fabricante)</td></tr>"
     "<tr><td>50 Video</td><td>Solo el NVR (sin internet)</td></tr>"
     "<tr><td>60 Telefonía</td><td>Solo el proveedor SIP</td></tr>"
     "<tr><td>70 Impresión</td><td>Nada (solo responde)</td></tr>"
     "<tr><td>80 Acceso</td><td>Nada (aislada)</td></tr>"
     "<tr><td>90 Invitados</td><td>Solo internet, 10 Mbps</td></tr>"
     "</table><br>"
     "<b>Para todos los segmentos</b><br>• DNS del router con filtro; DoH bloqueado<br>"
     "• Ningún segmento, salvo el 10, administra el router<br>• Equipo nuevo en cualquier VLAN → alerta Telegram<br><br>"
     "<b>Prioridad QoS</b><br>Voz IP (60) &gt; Video y TV (30, 50) &gt; resto", 1310, 440, 370, 560,
     relleno="#ffffff", borde="#2563eb", extra="strokeWidth=2;")

caja("<b>Leyenda</b><br>Borde continuo: equipo existente<br>Borde punteado: equipo emulado o propuesto<br>"
     "Línea punteada: inalámbrica, respaldo o trunk propuesto<br>"
     "<font color='#888888' style='font-size: 9px;'>Logos: Simple Icons. Marcas registradas de sus dueños. "
     "Las marcas de equipos emulados son ilustrativas.</font>", 1310, 1020, 370, 110, relleno="#ffffff", borde="#cccccc")

xml = ('<mxfile host="app.diagrams.net" agent="Claude Code"><diagram id="arquitectura-segmentada" name="Arquitectura segmentada">'
       '<mxGraphModel dx="1720" dy="1260" grid="1" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" fold="1" '
       'page="1" pageScale="1" pageWidth="1720" pageHeight="1260" math="0" shadow="0"><root><mxCell id="0"/>'
       '<mxCell id="1" parent="0"/>' + "".join(celdas) + "</root></mxGraphModel></diagram></mxfile>")
SALIDA.write_text(xml, encoding="utf-8")
print(f"Generado: {SALIDA.name} ({len(celdas)} elementos, {SALIDA.stat().st_size // 1024} KB)")
