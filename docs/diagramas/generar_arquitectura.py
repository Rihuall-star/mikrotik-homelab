"""
Genera docs/arquitectura-marcas.drawio: la arquitectura de la red con íconos de dispositivos de draw.io
y los logos de cada marca incrustados (data URI), para que el archivo se vea igual sin internet.

Uso: python generar_arquitectura.py <carpeta_con_logos_svg>
Logos: Simple Icons (https://simpleicons.org), marcas registradas de sus dueños; uso solo para identificar productos.
Sin datos identificables (IPs, MACs, nombres de equipos o de redes Wi-Fi): apto para publicar.
"""
import base64
import sys
from pathlib import Path
from xml.sax.saxutils import escape

LOGOS = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("logos")
SALIDA = Path(__file__).with_name("arquitectura-marcas.drawio")

celdas = []
_n = 0


def nid(prefijo):
    global _n
    _n += 1
    return f"{prefijo}{_n}"


def logo(nombre):
    datos = (LOGOS / f"{nombre}.svg").read_bytes()
    return "data:image/svg+xml," + base64.b64encode(datos).decode()


def etiqueta(titulo, detalle=""):
    t = f"<b>{titulo}</b>"
    if detalle:
        t += f"<br><font color='#555555' style='font-size: 11px;'>{detalle}</font>"
    return escape(t, {'"': "&quot;"})


def vertice(id_, valor, estilo, x, y, w, h, padre="1"):
    celdas.append(
        f'<mxCell id="{id_}" value="{valor}" style="{estilo}" vertex="1" parent="{padre}">'
        f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>'
    )
    return id_


ESTILO_ICONO = ("html=1;outlineConnect=0;fillColor=#CCCCCC;strokeColor=#6881B3;gradientColor=none;"
                "gradientDirection=north;strokeWidth=2;verticalLabelPosition=bottom;verticalAlign=top;"
                "labelPosition=center;align=center;fontSize=12;whiteSpace=wrap;shape=mxgraph.networks.")


def dispositivo(forma, titulo, detalle, x, y, w, h, marca=None, padre="1"):
    """Ícono de draw.io con su etiqueta debajo y, opcional, el logo de la marca en la esquina."""
    i = vertice(nid("d"), etiqueta(titulo, detalle), ESTILO_ICONO + forma + ";", x, y, w, h, padre)
    if marca:
        insignia(marca, x + w - 12, y - 14, 28, padre)
    return i


def insignia(marca, x, y, lado, padre="1"):
    estilo = f"shape=image;html=1;imageAspect=1;aspect=fixed;image={logo(marca)};"
    return vertice(nid("l"), "", estilo, x, y, lado, lado, padre)


def servicio(marca, titulo, detalle, x, y, lado=64):
    estilo = (f"shape=image;html=1;imageAspect=1;aspect=fixed;verticalLabelPosition=bottom;verticalAlign=top;"
              f"fontSize=12;whiteSpace=wrap;image={logo(marca)};")
    return vertice(nid("s"), etiqueta(titulo, detalle), estilo, x, y, lado, lado)


def zona(titulo, x, y, w, h, relleno, borde, padre="1"):
    estilo = (f"swimlane;whiteSpace=wrap;html=1;rounded=1;arcSize=4;startSize=30;fontSize=13;"
              f"fillColor={relleno};strokeColor={borde};swimlaneFillColor={relleno};")
    return vertice(nid("z"), escape(titulo, {'"': "&quot;"}), estilo, x, y, w, h, padre)


def caja(html, x, y, w, h, relleno="#ffffff", borde="#999999", extra=""):
    estilo = (f"rounded=1;whiteSpace=wrap;html=1;arcSize=6;align=left;verticalAlign=top;spacing=10;"
              f"fontSize=12;fillColor={relleno};strokeColor={borde};{extra}")
    return vertice(nid("c"), escape(html, {'"': "&quot;"}), estilo, x, y, w, h)


def arista(origen, destino, texto="", color="#6881B3", punteada=False, extra=""):
    estilo = (f"edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;strokeWidth=2;strokeColor={color};"
              f"endArrow=block;endFill=1;fontSize=11;labelBackgroundColor=#ffffff;"
              f"{'dashed=1;' if punteada else ''}{extra}")
    celdas.append(
        f'<mxCell id="{nid("e")}" value="{escape(texto, {chr(34): "&quot;"})}" style="{estilo}" edge="1" '
        f'parent="1" source="{origen}" target="{destino}"><mxGeometry relative="1" as="geometry"/></mxCell>'
    )


# ---------------------------------------------------------------- título
caja("<b style='font-size: 20px;'>Red doméstica: un MikroTik de USD 60 protege, segmenta y vigila</b>"
     "<br><font color='#555555'>Firewall · DNS filtrado · QoS · métricas en Grafana Cloud · alertas en Telegram</font>",
     40, 20, 900, 60, relleno="none", borde="none")

# ---------------------------------------------------------------- entrada a internet
internet = vertice(nid("d"), etiqueta("Internet", "fibra del proveedor"),
                   "html=1;shape=mxgraph.networks.cloud;fillColor=#CCCCCC;strokeColor=#6881B3;strokeWidth=2;"
                   "verticalLabelPosition=bottom;verticalAlign=top;fontSize=12;whiteSpace=wrap;",
                   40, 120, 130, 75)
huawei = dispositivo("wireless_modem", "Módem Huawei", "ONT del proveedor · NAT #1", 250, 110, 100, 85, "huawei")
litebeam = dispositivo("satellite_dish", "Ubiquiti LiteBeam M5", "antena 5 GHz · modo bridge", 470, 110, 85, 85, "ubiquiti")
mikrotik = dispositivo("router", "MikroTik hEX (RB750Gr3)", "RouterOS 7.25 · NAT #2", 690, 130, 170, 50, "mikrotik")

funciones = caja(
    "<b>Lo que hace el router</b><br>"
    "• Firewall de entrada y de paso<br>"
    "• Segmentación: Confiable / Wi-Fi / IoT<br>"
    "• DNS forzado + filtro de 80 000 dominios<br>"
    "• Bloqueo de DNS cifrado (DoH / DoT)<br>"
    "• QoS: banda garantizada para la TV<br>"
    "• Scripts: alertas, métricas, copias<br>"
    "• Respaldo por el celular (solo el router)",
    660, 240, 250, 170, relleno="#dae8fc", borde="#2563eb", extra="strokeWidth=2;")

usb = dispositivo("usb_stick", "Memoria USB", "registro DNS + copias semanales", 960, 250, 36, 80)
celular = dispositivo("mobile", "Celular Android", "respaldo por anclaje USB", 500, 270, 40, 80, "android")

grafana = servicio("grafana", "Grafana Cloud", "métricas cada minuto + alerta «router sin reportar»", 1130, 100)
telegram = servicio("telegram", "Bot de Telegram", "alertas en el celular", 1130, 270)

arista(internet, huawei, "fibra", color="#666666")
arista(huawei, litebeam, "Wi-Fi 5 GHz<br>≈ 60 Mbps reales (cuello de botella)", color="#b85450", punteada=True)
arista(litebeam, mikrotik, "ether1 (WAN)", color="#666666")
arista(celular, mikrotik, "lte1 · solo tráfico del router", color="#666666", punteada=True,
       extra="exitX=1;exitY=0.3;entryX=0.2;entryY=1;")
arista(mikrotik, funciones, "", color="#2563eb", extra="endArrow=none;")
arista(mikrotik, usb, "", color="#666666", extra="exitX=1;exitY=0.8;entryX=0.5;entryY=0;")
arista(mikrotik, grafana, "HTTPS · Influx line protocol", color="#F46800")
arista(mikrotik, telegram, "HTTPS · Bot API", color="#26A5E4", extra="exitX=1;exitY=0.5;")
arista(grafana, telegram, "si el router calla 5 min", color="#F46800", punteada=True)

# ---------------------------------------------------------------- redes internas
confiable = zona("Red Confiable · cable (ether2)", 40, 470, 300, 230, "#d5e8d4", "#82b366")
dispositivo("desktop_pc", "PC de trabajo", "aislada: el Wi-Fi no puede iniciarle conexiones", 105, 60, 90, 80, padre=confiable)

wifi = zona("Red Wi-Fi · access point (ether3)", 400, 470, 960, 420, "#ffe6cc", "#d79b00")
ap = dispositivo("wireless_hub", "TP-Link TL-WR840N", "Access Point · canal 11 / 20 MHz", 30, 55, 100, 85, "tplink", padre=wifi)
dispositivo("mobile", "Celular Samsung", "", 230, 55, 40, 80, "samsung", padre=wifi)
dispositivo("mobile", "Celular Xiaomi", "", 350, 55, 40, 80, "xiaomi", padre=wifi)
dispositivo("tablet", "Tablet", "iPad", 470, 60, 90, 63, "apple", padre=wifi)
dispositivo("laptop", "Laptop", "", 640, 65, 100, 55, padre=wifi)

iot = zona("IoT · solo DNS y DHCP hacia el router", 30, 210, 900, 180, "#f8cecc", "#b85450", padre=wifi)
dispositivo("monitor", "Smart TV", "Samsung", 200, 50, 80, 65, "samsung", padre=iot)
dispositivo("monitor", "Chromecast", "prioridad QoS · 15 Mbps garantizados", 560, 50, 80, 65, "google", padre=iot)

arista(funciones, confiable, "ether2", color="#82b366", extra="exitX=0.2;exitY=1;")
arista(funciones, wifi, "ether3", color="#d79b00", extra="exitX=0.6;exitY=1;")
arista(wifi, confiable, "✕ bloqueado", color="#b85450", punteada=True,
       extra="endArrow=cross;endFill=0;fontColor=#b85450;exitX=0;exitY=0.3;entryX=1;entryY=0.5;")

# ---------------------------------------------------------------- leyenda
caja("<b>Leyenda</b><br>Línea continua: cable · Punteada: inalámbrico, respaldo o restricción<br>"
     "Azul: router · Verde: red Confiable · Naranja: red Wi-Fi · Rojo: IoT restringido<br>"
     "<font color='#888888' style='font-size: 10px;'>Logos: Simple Icons. Marcas registradas de sus respectivos dueños.</font>",
     40, 730, 300, 110, relleno="#ffffff", borde="#cccccc")

xml = (
    '<mxfile host="app.diagrams.net" agent="Claude Code"><diagram id="arquitectura-marcas" name="Arquitectura">'
    '<mxGraphModel dx="1400" dy="950" grid="1" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" '
    'fold="1" page="1" pageScale="1" pageWidth="1400" pageHeight="950" math="0" shadow="0"><root>'
    '<mxCell id="0"/><mxCell id="1" parent="0"/>' + "".join(celdas) + "</root></mxGraphModel></diagram></mxfile>"
)
SALIDA.write_text(xml, encoding="utf-8")
print(f"Generado: {SALIDA} ({len(celdas)} elementos, {SALIDA.stat().st_size // 1024} KB)")
