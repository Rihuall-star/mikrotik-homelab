"""
Reporte de navegación por equipo a partir del registro DNS del MikroTik.

Cada ejecución:
  1. Lee por SSH el registro DNS del router (consultas "query from ...") y los equipos del DHCP.
  2. Guarda lo nuevo en una base SQLite local (el router solo retiene ~10.000 líneas en memoria).
  3. Genera el reporte HTML del día: por equipo, sitios más consultados, bloqueos y actividad por hora.

Uso:
  python reporte_dns.py                 # recolectar + reporte de hoy
  python reporte_dns.py --fecha 2026-11-29
  python reporte_dns.py --solo-recolectar

Solo usa la biblioteca estándar de Python y el cliente `ssh` de Windows.
"""
import argparse
import datetime as dt
import html
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

# --- Configuración ----------------------------------------------------------------------------
ROUTER = "10.10.20.1"  # IP de tu MikroTik
USUARIO = "monitor"  # usuario de solo lectura en el router
LLAVE = Path.home() / ".ssh" / "mikrotik-monitor"
HOST_KEY_ALIAS = ROUTER  # nombre con el que guardaste la llave del router en known_hosts
LISTA_BLOQUEO_URL = "https://raw.githubusercontent.com/StevenBlack/hosts/master/hosts"

BASE = Path(__file__).resolve().parent
DATOS = BASE / "datos"
REPORTES = BASE / "reportes"
DB = DATOS / "dns.sqlite"
LISTA_LOCAL = DATOS / "lista_bloqueo.txt"

# Nombres amigables para equipos sin nombre en el DHCP (IP -> nombre)
NOMBRES_MANUALES = {
    "10.10.20.1": "MikroTik (router)",
    "10.10.10.9": "PC por cable (red Confiable)",
}

# Consultas técnicas que no son navegación
RUIDO = re.compile(r"(\.arpa$|\.local$|^_|^wpad\.|^localhost)", re.I)

SLD_PAISES = {"com", "net", "org", "gob", "edu", "co", "ac", "gov", "mil", "nom", "or", "ne", "go"}

# Fecha: "2026-11-29" (registro en memoria) o "Nov/29/2026" (archivos en la USB); puede faltar
RE_LINEA = re.compile(
    r"^\s*(?:(\d{4}-\d{2}-\d{2}|[A-Z][a-z]{2}/\d{2}/\d{4})\s+)?(\d{2}:\d{2}:\d{2})\s+dns\s+"
    r"query from\s+([\d.]+):\s+#(\d+)\s+(\S+?)\.?\s+(.+?)\s*$"
)
MESES = {m: i for i, m in enumerate(
    ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"], 1)}

# Registro permanente en la USB del router
CARPETA_USB = "usb1-part1/dnslog"


def normalizar_fecha(fecha):
    if not fecha:
        return dt.date.today().isoformat()
    if "/" in fecha:
        mes, dia, anio = fecha.split("/")
        return f"{anio}-{MESES[mes]:02d}-{dia}"
    return fecha


# --- Router -----------------------------------------------------------------------------------
def ssh(comando):
    exe = shutil.which("ssh") or r"C:\Windows\System32\OpenSSH\ssh.exe"
    r = subprocess.run(
        [exe, "-i", str(LLAVE), "-o", "BatchMode=yes", "-o", "ConnectTimeout=15",
         "-o", f"HostKeyAlias={HOST_KEY_ALIAS}", f"{USUARIO}@{ROUTER}", comando],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120,
    )
    if r.returncode != 0 and not r.stdout:
        raise RuntimeError(f"SSH falló: {r.stderr.strip()}")
    return r.stdout


def leer_equipos():
    """IP -> {nombre, mac} desde los leases del DHCP."""
    equipos = {}
    for linea in ssh("/ip dhcp-server lease print terse without-paging").splitlines():
        # En formato terse el comentario va sin comillas y puede tener espacios: se extrae aparte
        m = re.search(r"\bcomment=(.*?)\s+address=", linea)
        comentario = m.group(1).strip() if m else ""
        comentario = re.sub(r"\s*\(.*?\)\s*$", "", comentario)  # quita notas entre paréntesis
        if m:
            linea = linea[m.end() - len("address="):]
        campos = dict(re.findall(r'([\w-]+)=("[^"]*"|\S+)', linea))
        campos = {k: v.strip('"') for k, v in campos.items()}
        ip = campos.get("address")
        if not ip:
            continue
        nombre = comentario or campos.get("host-name") or ""
        equipos[ip] = {"nombre": nombre, "mac": campos.get("mac-address", "")}
    for ip, nombre in NOMBRES_MANUALES.items():
        equipos.setdefault(ip, {"nombre": nombre, "mac": ""})
        if not equipos[ip]["nombre"]:
            equipos[ip]["nombre"] = nombre
    return equipos


def parsear(texto):
    filas = []
    for linea in texto.splitlines():
        m = RE_LINEA.match(linea)
        if not m:
            continue
        fecha, hora, ip, qid, dominio, tipo = m.groups()
        filas.append((f"{normalizar_fecha(fecha)} {hora}", ip, int(qid), dominio.lower().rstrip("."), tipo))
    return filas


def leer_consultas_memoria():
    return parsear(ssh('/log print without-paging where topics~"dns" and message~"query from"'))


def archivos_usb():
    """Nombre -> tamaño de los archivos de registro en la USB."""
    salida = ssh(f'/file print terse without-paging where name~"{CARPETA_USB}/dns"')
    archivos = {}
    for linea in salida.splitlines():
        nombre = re.search(r"\bname=(\S+)", linea)
        tam = re.search(r"\bsize=(\S+)", linea)
        mod = re.search(r"\blast-modified=(\S+ \S+)", linea)
        if nombre and nombre.group(1).endswith(".txt"):
            # firma = tamaño + última modificación: si cambia cualquiera, se vuelve a leer
            archivos[nombre.group(1)] = f"{tam.group(1) if tam else ''}|{mod.group(1) if mod else ''}"
    return archivos


def scp_bajar(nombre_remoto, destino):
    exe = shutil.which("scp") or r"C:\Windows\System32\OpenSSH\scp.exe"
    subprocess.run(
        [exe, "-q", "-i", str(LLAVE), "-o", "BatchMode=yes", "-o", f"HostKeyAlias={HOST_KEY_ALIAS}",
         f"{USUARIO}@{ROUTER}:{nombre_remoto}", str(destino)],
        capture_output=True, timeout=300, check=True,
    )


def descargar(nombre_remoto):
    destino = DATOS / "tmp_usb.txt"
    scp_bajar(nombre_remoto, destino)
    texto = destino.read_text(encoding="utf-8", errors="replace")
    destino.unlink(missing_ok=True)
    return texto


BACKUPS_LOCALES = BASE / "backups"


def copiar_backups():
    """Copia a la PC las exportaciones semanales (.rsc, sin secretos) que aún no estén aquí.
    Los .backup completos contienen secretos: el usuario de solo lectura no puede leerlos y se quedan en la USB."""
    BACKUPS_LOCALES.mkdir(exist_ok=True)
    salida = ssh('/file print terse without-paging where name~"usb1-part1/backups/auto-"')
    nuevas = 0
    for nombre in re.findall(r"\bname=(\S+\.rsc)\b", salida):
        local = BACKUPS_LOCALES / Path(nombre).name
        if not local.exists():
            scp_bajar(nombre, local)
            nuevas += 1
    return nuevas


# --- Base de datos ----------------------------------------------------------------------------
def conectar():
    DATOS.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB)
    con.executescript("""
        CREATE TABLE IF NOT EXISTS consultas (
            momento TEXT, ip TEXT, qid INTEGER, dominio TEXT, tipo TEXT,
            UNIQUE (momento, ip, qid, dominio)
        );
        CREATE INDEX IF NOT EXISTS ix_momento ON consultas (momento);
        CREATE TABLE IF NOT EXISTS equipos (
            ip TEXT PRIMARY KEY, nombre TEXT, mac TEXT, visto TEXT
        );
        CREATE TABLE IF NOT EXISTS archivos_usb (nombre TEXT PRIMARY KEY, tam TEXT);
    """)
    return con


def recolectar(con):
    filas = leer_consultas_memoria()
    # Archivos de la USB: solo se descargan los que cambiaron desde la última vez
    conocidos = dict(con.execute("SELECT nombre, tam FROM archivos_usb"))
    try:
        for nombre, tam in archivos_usb().items():
            if conocidos.get(nombre) != tam:
                filas += parsear(descargar(nombre))
                con.execute("INSERT OR REPLACE INTO archivos_usb VALUES (?,?)", (nombre, tam))
    except Exception as e:
        print(f"Aviso: no se pudo leer la USB del router ({e}). Se usa solo la memoria.", file=sys.stderr)
    antes = con.total_changes
    con.executemany("INSERT OR IGNORE INTO consultas VALUES (?,?,?,?,?)", filas)
    nuevas = con.total_changes - antes
    ahora = dt.datetime.now().isoformat(timespec="seconds")
    for ip, e in leer_equipos().items():
        con.execute(
            "INSERT INTO equipos VALUES (?,?,?,?) ON CONFLICT(ip) DO UPDATE SET "
            "nombre=excluded.nombre, mac=excluded.mac, visto=excluded.visto",
            (ip, e["nombre"], e["mac"], ahora),
        )
    con.commit()
    return len(filas), nuevas


# --- Lista de bloqueo (para marcar qué se bloqueó) --------------------------------------------
def lista_bloqueo():
    viejo = not LISTA_LOCAL.exists() or (
        dt.datetime.now() - dt.datetime.fromtimestamp(LISTA_LOCAL.stat().st_mtime)
    ).days >= 1
    if viejo:
        try:
            with urllib.request.urlopen(LISTA_BLOQUEO_URL, timeout=60) as r:
                LISTA_LOCAL.write_bytes(r.read())
        except Exception as e:  # sin internet: se usa la copia anterior si existe
            print(f"Aviso: no se pudo actualizar la lista de bloqueo ({e})")
    dominios = set()
    if LISTA_LOCAL.exists():
        for linea in LISTA_LOCAL.read_text(encoding="utf-8", errors="ignore").splitlines():
            partes = linea.split()
            if len(partes) >= 2 and partes[0] == "0.0.0.0" and partes[1] != "0.0.0.0":
                dominios.add(partes[1].lower())
    return dominios | DOH_BLOQUEADOS


# Servidores DoH bloqueados en el router con DNS estático (no están en la lista de publicidad)
DOH_BLOQUEADOS = {
    "use-application-dns.net", "dns.google", "dns.google.com", "cloudflare-dns.com",
    "mozilla.cloudflare-dns.com", "chrome.cloudflare-dns.com", "one.one.one.one", "dns.quad9.net",
    "doh.opendns.com", "dns.opendns.com", "dns.nextdns.io", "dns.adguard-dns.com", "dns.adguard.com",
    "doh.cleanbrowsing.org", "dns.controld.com", "doh.mullvad.net", "dns.mullvad.net", "doh.dns.sb",
    "dns.alidns.com", "doh.pub",
}


# --- Análisis ---------------------------------------------------------------------------------
def dominio_base(d):
    p = d.split(".")
    if len(p) >= 3 and len(p[-1]) == 2 and p[-2] in SLD_PAISES:
        return ".".join(p[-3:])
    return ".".join(p[-2:]) if len(p) >= 2 else d


def analizar(con, fecha):
    bloqueados = lista_bloqueo()
    equipos = {ip: (n, m) for ip, n, m in con.execute("SELECT ip, nombre, mac FROM equipos")}
    filas = con.execute(
        "SELECT momento, ip, dominio FROM consultas WHERE momento LIKE ? ORDER BY momento",
        (f"{fecha}%",),
    ).fetchall()

    por_equipo = defaultdict(lambda: {
        "sitios": Counter(), "bloq": Counter(), "horas": Counter(), "total": 0,
        "primero": None, "ultimo": None,
    })
    for momento, ip, dominio in filas:
        if RUIDO.search(dominio):
            continue
        e = por_equipo[ip]
        e["total"] += 1
        e["horas"][int(momento[11:13])] += 1
        e["primero"] = e["primero"] or momento[11:16]
        e["ultimo"] = momento[11:16]
        if dominio in bloqueados:
            e["bloq"][dominio_base(dominio)] += 1
        else:
            e["sitios"][dominio_base(dominio)] += 1

    resultado = []
    for ip, e in por_equipo.items():
        nombre, mac = equipos.get(ip, ("", ""))
        e.update(ip=ip, nombre=nombre or "Equipo sin nombre", mac=mac)
        resultado.append(e)
    resultado.sort(key=lambda e: e["total"], reverse=True)
    return resultado, len(filas)


# --- HTML -------------------------------------------------------------------------------------
def barras_horas(horas):
    maximo = max(horas.values(), default=0) or 1
    celdas = []
    for h in range(24):
        n = horas.get(h, 0)
        alto = round(100 * n / maximo)
        celdas.append(
            f'<div class="h" title="{h:02d}:00 · {n} consultas">'
            f'<div class="b" style="height:{alto}%"></div><span>{h if h % 3 == 0 else ""}</span></div>'
        )
    return f'<div class="horas">{"".join(celdas)}</div>'


def tabla(contador, n, vacio):
    if not contador:
        return f'<p class="vacio">{vacio}</p>'
    total = sum(contador.values())
    filas = "".join(
        f'<tr><td>{html.escape(d)}</td><td class="num">{c}</td>'
        f'<td class="barra"><div style="width:{round(100 * c / total)}%"></div></td></tr>'
        for d, c in contador.most_common(n)
    )
    return f'<table><thead><tr><th>Dominio</th><th class="num">Consultas</th><th></th></tr></thead><tbody>{filas}</tbody></table>'


def generar_html(fecha, datos, total_filas):
    tarjetas = []
    for e in datos:
        bloq = sum(e["bloq"].values())
        pct = round(100 * bloq / e["total"]) if e["total"] else 0
        tarjetas.append(f"""
        <section class="equipo">
          <header>
            <div><h2>{html.escape(e["nombre"])}</h2>
              <p class="meta">{e["ip"]} · {html.escape(e["mac"] or "MAC desconocida")} · activo {e["primero"]}–{e["ultimo"]}</p></div>
            <div class="kpis">
              <div><b>{e["total"]:,}</b><span>consultas</span></div>
              <div><b>{len(e["sitios"]):,}</b><span>sitios</span></div>
              <div class="rojo"><b>{bloq:,}</b><span>bloqueadas ({pct}%)</span></div>
            </div>
          </header>
          <h3>Actividad por hora</h3>{barras_horas(e["horas"])}
          <div class="cols">
            <div><h3>Sitios más consultados</h3>{tabla(e["sitios"], 15, "Sin consultas.")}</div>
            <div><h3>Bloqueados por el filtro</h3>{tabla(e["bloq"], 10, "Nada bloqueado.")}</div>
          </div>
        </section>""")

    cuerpo = "".join(tarjetas) or '<p class="vacio">No hay consultas registradas para esta fecha.</p>'
    generado = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    return f"""<!doctype html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Reporte DNS {fecha}</title>
<style>
  :root {{ --fondo:#f6f7f9; --carta:#fff; --texto:#1d2330; --suave:#667085; --linea:#e4e7ec; --acento:#2563eb; --rojo:#d92d20; }}
  @media (prefers-color-scheme: dark) {{ :root {{ --fondo:#0f1218; --carta:#181c25; --texto:#e6e8ee; --suave:#98a2b3; --linea:#2a303c; --acento:#60a5fa; --rojo:#f97066; }} }}
  * {{ box-sizing:border-box }}
  body {{ margin:0; font:15px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif; background:var(--fondo); color:var(--texto); }}
  main {{ max-width:1100px; margin:auto; padding:32px 20px 60px; }}
  h1 {{ margin:0 0 4px; font-size:26px; }}
  .sub {{ color:var(--suave); margin:0 0 28px; }}
  .equipo {{ background:var(--carta); border:1px solid var(--linea); border-radius:12px; padding:22px; margin-bottom:22px; }}
  .equipo header {{ display:flex; justify-content:space-between; gap:20px; flex-wrap:wrap; }}
  h2 {{ margin:0; font-size:19px; }}
  h3 {{ font-size:13px; text-transform:uppercase; letter-spacing:.04em; color:var(--suave); margin:22px 0 8px; }}
  .meta {{ color:var(--suave); margin:2px 0 0; font-size:13px; font-variant-numeric:tabular-nums; }}
  .kpis {{ display:flex; gap:22px; }}
  .kpis div {{ text-align:right; }}
  .kpis b {{ display:block; font-size:22px; font-variant-numeric:tabular-nums; }}
  .kpis span {{ font-size:12px; color:var(--suave); }}
  .kpis .rojo b {{ color:var(--rojo); }}
  .horas {{ display:grid; grid-template-columns:repeat(24,1fr); gap:3px; height:70px; align-items:end; }}
  .h {{ height:100%; display:flex; flex-direction:column; justify-content:flex-end; }}
  .h .b {{ background:var(--acento); border-radius:2px 2px 0 0; min-height:1px; opacity:.85; }}
  .h span {{ font-size:10px; color:var(--suave); height:14px; text-align:center; }}
  .cols {{ display:grid; grid-template-columns:1.4fr 1fr; gap:28px; }}
  @media (max-width:760px) {{ .cols {{ grid-template-columns:1fr; }} }}
  table {{ width:100%; border-collapse:collapse; font-size:14px; }}
  th {{ text-align:left; font-weight:600; color:var(--suave); font-size:12px; border-bottom:1px solid var(--linea); padding:4px 6px; }}
  td {{ padding:4px 6px; border-bottom:1px solid var(--linea); word-break:break-all; }}
  .num {{ text-align:right; font-variant-numeric:tabular-nums; width:80px; }}
  .barra {{ width:90px; }} .barra div {{ height:6px; background:var(--acento); border-radius:3px; opacity:.6; }}
  .cols > div:last-child .barra div {{ background:var(--rojo); }}
  .vacio {{ color:var(--suave); font-style:italic; }}
  footer {{ color:var(--suave); font-size:12px; margin-top:30px; }}
</style></head>
<body><main>
  <h1>Reporte de navegación por equipo</h1>
  <p class="sub">{fecha} · {len(datos)} equipos · {total_filas:,} consultas DNS registradas · generado {generado}</p>
  {cuerpo}
  <footer>Fuente: registro DNS del MikroTik. Muestra dominios consultados, no páginas ni contenido.
  Las consultas de navegadores con DNS cifrado o VPN no aparecen. Información privada de la red: no compartir.</footer>
</main></body></html>"""


# --- Principal --------------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description="Reporte DNS por equipo (MikroTik)")
    ap.add_argument("--fecha", default=dt.date.today().isoformat(), help="AAAA-MM-DD (por defecto hoy)")
    ap.add_argument("--solo-recolectar", action="store_true")
    ap.add_argument("--abrir", action="store_true", help="abrir el reporte en el navegador")
    args = ap.parse_args()

    con = conectar()
    try:
        leidas, nuevas = recolectar(con)
        print(f"Router: {leidas} consultas leídas, {nuevas} nuevas guardadas.")
    except Exception as e:
        print(f"Aviso: no se pudo leer el router ({e}). Se usa lo ya guardado.", file=sys.stderr)
    try:
        n = copiar_backups()
        if n:
            print(f"Backups: {n} copias nuevas del router guardadas en {BACKUPS_LOCALES}")
    except Exception as e:
        print(f"Aviso: no se pudieron copiar los backups ({e}).", file=sys.stderr)

    if args.solo_recolectar:
        return

    datos, total = analizar(con, args.fecha)
    REPORTES.mkdir(parents=True, exist_ok=True)
    salida = REPORTES / f"reporte_{args.fecha}.html"
    salida.write_text(generar_html(args.fecha, datos, total), encoding="utf-8")
    print(f"Reporte: {salida}")
    if args.abrir:
        os.startfile(salida)  # noqa: S606 (solo Windows)


if __name__ == "__main__":
    main()
