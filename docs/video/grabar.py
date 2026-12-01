"""
Graba la página interactiva (arquitectura-interactiva.html) en 1920x1080 con un guion de clics,
para el video de LinkedIn. Guarda el video crudo (.webm) y los tiempos de cada evento (eventos.json),
que luego usa sonido.py para sincronizar los efectos.

Uso: python grabar.py   (requiere playwright con Chrome instalado: channel="chrome")
"""
import json
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

AQUI = Path(__file__).resolve().parent
PAGINA = (AQUI.parent / "web" / "index.html").as_uri()
SALIDA = AQUI / "crudo"
SALIDA.mkdir(exist_ok=True)

# Ajustes solo para la grabación: todo entra en 1080 px, portada, tarjeta final y cursor visible
CSS = """
.wrap { max-width: 1880px !important; gap: 10px !important; }
.sub, .nota { display: none !important; }
header { gap: 8px !important; }
.stage svg { height: calc(100vh - 250px) !important; width: auto !important; max-width: 100% !important; min-width: 0 !important; margin: 0 auto; }
aside { max-height: calc(100vh - 250px); overflow: hidden; }
#portada, #cierre { position: fixed; inset: 0; z-index: 50; display: grid; place-content: center; gap: 22px; text-align: center;
  background: radial-gradient(900px 500px at 50% 40%, rgba(0,229,255,.16), rgba(7,11,26,.97) 70%); transition: opacity .9s ease; }
#portada h2, #cierre h2 { font-family: Orbitron, sans-serif; font-size: 64px; line-height: 1.15; margin: 0; color: #E6F1FF;
  text-shadow: 0 0 30px rgba(0,229,255,.6); max-width: 18ch; text-wrap: balance; justify-self: center; }
#portada p, #cierre p { font-family: 'IBM Plex Sans', sans-serif; font-size: 26px; color: #8FA3C7; margin: 0; }
#cierre .url { font-family: 'JetBrains Mono', monospace; font-size: 30px; color: #00E5FF; }
#cursor { position: fixed; z-index: 60; width: 22px; height: 22px; margin: -11px 0 0 -11px; border-radius: 50%;
  border: 2px solid #00E5FF; box-shadow: 0 0 16px #00E5FF; pointer-events: none; transition: transform .15s; left: 960px; top: 600px; }
#cursor.clic { transform: scale(.6); background: rgba(0,229,255,.5); }
"""

JS = """
() => {
  const s = document.createElement('style'); s.textContent = %s; document.head.append(s);
  const portada = document.createElement('div'); portada.id = 'portada';
  portada.innerHTML = '<h2>¿Qué tan protegido estás en tu casa?</h2><p>Una red doméstica segmentada, observada y con alertas</p>';
  document.body.append(portada);
  const c = document.createElement('div'); c.id = 'cursor'; document.body.append(c);
  addEventListener('mousemove', e => { c.style.left = e.clientX + 'px'; c.style.top = e.clientY + 'px'; });
  addEventListener('mousedown', () => c.classList.add('clic')); addEventListener('mouseup', () => c.classList.remove('clic'));
}
""" % json.dumps(CSS)

CIERRE = """
() => {
  const d = document.createElement('div'); d.id = 'cierre'; d.style.opacity = 0;
  d.innerHTML = '<h2>Tu casa también es un perímetro</h2><p>Firewall · segmentación · DNS filtrado · Grafana · Telegram</p>' +
                '<div class="url">github.com/Rihuall-star/mikrotik-homelab</div>';
  document.body.append(d); requestAnimationFrame(() => requestAnimationFrame(() => d.style.opacity = 1));
}
"""

eventos = []


def main():
    with sync_playwright() as p:
        nav = p.chromium.launch(channel="chrome", headless=True)
        inicio_video = time.monotonic()
        ctx = nav.new_context(viewport={"width": 1920, "height": 1080}, record_video_dir=str(SALIDA),
                              record_video_size={"width": 1920, "height": 1080})
        page = ctx.new_page()
        page.goto(PAGINA, wait_until="networkidle")
        page.evaluate("document.fonts.ready")
        page.evaluate(JS)
        page.wait_for_timeout(1500)  # deja que arranque el tráfico detrás de la portada
        t0 = time.monotonic()
        recorte = t0 - inicio_video

        def marca(tipo):
            eventos.append({"t": round(time.monotonic() - t0, 3), "tipo": tipo})

        def esperar_hasta(seg):
            falta = seg - (time.monotonic() - t0)
            if falta > 0:
                page.wait_for_timeout(int(falta * 1000))

        def clic(selector, tipo="clic", pasos=28):
            caja = page.locator(selector).first.bounding_box()
            x, y = caja["x"] + caja["width"] / 2, caja["y"] + min(caja["height"] / 2, 40)
            page.mouse.move(x, y, steps=pasos)
            page.mouse.down(); marca(tipo); page.wait_for_timeout(90); page.mouse.up()

        marca("portada")
        esperar_hasta(3.2)
        page.evaluate("document.getElementById('portada').style.opacity = 0"); marca("revela")
        esperar_hasta(4.4)
        page.evaluate("document.getElementById('portada').remove()")

        esperar_hasta(6.0); clic('g.zone[aria-label="VLAN 80 · CONTROL DE ACCESO"]', "escaneo")
        esperar_hasta(9.5); clic("#b-limpiar")
        esperar_hasta(11.0); clic('g.zone[aria-label="VLAN 20 · PERSONAL"]', "escaneo")
        esperar_hasta(14.2); clic("#b-limpiar")
        esperar_hasta(15.6); clic("#b-ataque", "ataque")
        page.wait_for_timeout(450); marca("impacto")
        esperar_hasta(19.2); clic("#b-corte", "corte")
        esperar_hasta(19.2 + 7.15); marca("restablecido")      # la página restablece a los 7 s
        esperar_hasta(27.8); clic("#b-nuevo", "nuevo")
        esperar_hasta(30.6); clic('g[aria-label="MIKROTIK hEX"]')
        esperar_hasta(33.4); page.evaluate(CIERRE); marca("cierre")
        esperar_hasta(39.0); marca("fin")

        video = page.video
        ctx.close(); nav.close()
        ruta = video.path()

    (AQUI / "eventos.json").write_text(json.dumps({"recorte": round(recorte, 3), "video": str(ruta), "eventos": eventos},
                                                   ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"video crudo: {ruta} | recorte inicial: {recorte:.2f} s | {len(eventos)} eventos")


if __name__ == "__main__":
    main()
