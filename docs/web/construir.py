"""
Arma docs/web/index.html a partir de plantilla.html: incrusta los logos (docs/diagramas/logos) como data URI
y agrega la cabecera HTML completa, para que la página funcione sola (GitHub Pages o abriéndola con doble clic).

Uso: python construir.py
"""
import base64
import json
from pathlib import Path

AQUI = Path(__file__).resolve().parent
LOGOS = AQUI.parent / "diagramas" / "logos"

mapa = {p.stem: "data:image/svg+xml;base64," + base64.b64encode(p.read_bytes()).decode() for p in sorted(LOGOS.glob("*.svg"))}
cuerpo = (AQUI / "plantilla.html").read_text(encoding="utf-8").replace("__LOGOS__", json.dumps(mapa))

pagina = ("<!doctype html>\n<html lang=\"es\">\n<head>\n<meta charset=\"utf-8\">\n"
          "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1, viewport-fit=cover\">\n"
          "<meta name=\"description\" content=\"Red doméstica segmentada en 9 VLANs con tráfico emulado, reglas por segmento "
          "y simulaciones de ataque, corte del proveedor y equipo desconocido.\">\n"
          "<style>*,*::before,*::after{box-sizing:border-box}body{margin:0}img{max-width:100%}[hidden]{display:none!important}"
          ":root{padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}</style>\n"
          "</head>\n<body>\n" + cuerpo + "\n</body>\n</html>\n")
(AQUI / "index.html").write_text(pagina, encoding="utf-8", newline="\n")
print(f"index.html listo ({len(mapa)} logos, {len(pagina.encode()) // 1024} KB)")
