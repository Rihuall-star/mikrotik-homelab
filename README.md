# ¿Qué tan protegido estás en tu casa?

Hoy los ataques llegan a todos los niveles: empresas, gobiernos, bancos. Pero hay un entorno del que casi nadie habla: **la red de tu casa**. Ahí conviven la PC con la que trabajas, los celulares de tu familia, la Smart TV, el Chromecast y, cada vez más, cámaras, electrodomésticos y cerraduras conectadas. Y en la mayoría de los hogares todos esos equipos están en la misma red, sin firewall, con el usuario `admin` y sin que nadie sepa qué está pasando.

Este repositorio documenta cómo convertí una red doméstica real en una red **protegida, segmentada y observada**, usando un router **MikroTik hEX de unos USD 60** y herramientas gratuitas.

![Arquitectura de la red](docs/arquitectura.png)

## Demo en vivo
https://github.com/user-attachments/assets/aa233386-0fc0-4e73-aeed-dfb2b6cbe544


![Demo: el firewall bloquea un ataque desde el IoT y el respaldo entra en acción cuando cae el proveedor](docs/demo.gif)

- **Página interactiva:** [rihuall-star.github.io/mikrotik-homelab/web](https://rihuall-star.github.io/mikrotik-homelab/web/). Toca un segmento para ver qué puede alcanzar, y simula un ataque, un corte del proveedor o un equipo desconocido. También se abre localmente con doble clic en [`docs/web/index.html`](docs/web/index.html).
- **Video de 40 segundos** con sonido: [`docs/video/red-casa-linkedin.mp4`](docs/video/red-casa-linkedin.mp4).

El tráfico, las tasas y los equipos de las VLAN 40 a 90 de la demo son emulados.

## El punto de partida

| Antes | Después |
| --- | --- |
| Sin firewall | Firewall de entrada y de paso; gestión solo desde la red interna |
| SNMP abierto con la comunidad `public` | Servicios inseguros apagados; SSH solo con llave |
| Todo con el usuario `admin` | Usuario de solo lectura para los scripts |
| Todos los equipos en una sola red | PC de trabajo aislada; IoT restringido |
| Cero visibilidad | Métricas en Grafana, alertas en Telegram, registro DNS por equipo |
| Sin copias de seguridad | Copias semanales automáticas con rotación |

## Qué hace

- **Firewall** de entrada y de paso, con la administración del router solo desde la red confiable.
- **Segmentación**: la PC de trabajo en su propia red; ningún equipo Wi-Fi puede iniciarle conexiones.
- **IoT restringido**: la TV y el Chromecast solo pueden pedirle DNS y DHCP al router.
- **DNS forzado con filtro** de publicidad y malware (lista [StevenBlack](https://github.com/StevenBlack/hosts), más de 80 000 dominios) y **bloqueo de DNS cifrado** (DoH/DoT) para que nadie se lo salte.
- **QoS**: ancho de banda garantizado para la TV aunque alguien descargue algo pesado.
- **Métricas** cada minuto a Grafana Cloud: tráfico, latencia, CPU, temperatura, bloqueos.
- **Alertas en Telegram**: internet caído y restablecido (con la duración del corte), reinicios, accesos al router, intentos fallidos y equipos nuevos.
- **Alerta externa**: si el router deja de reportar (corte de luz, router colgado), Grafana avisa por su cuenta.
- **Respaldo por el celular**: si cae el proveedor, solo el tráfico del propio router sale por los datos móviles, para que las alertas sigan llegando.
- **Registro DNS** persistente en una memoria USB y **reporte HTML** de dominios por equipo.

## Arquitectura objetivo: 9 VLANs

Además de lo implementado, el repositorio incluye una **arquitectura objetivo** con nueve segmentos, cada uno con sus reglas: confiable, personal, invitados, IoT de entretenimiento, IoT del hogar (refrigeradora, lavadora), impresión, videovigilancia, telefonía IP y control de acceso (lectora biométrica y cerradura). Esos equipos son **emulados** en los diagramas, para mostrar cómo se segmentaría un hogar más conectado. Ver [`docs/diagramas`](docs/diagramas).

## Estructura

```
router/config/    configuración exportada y anonimizada, por tema (redes, firewall, DNS, QoS, monitoreo)
router/scripts/   scripts de RouterOS: alertas Telegram, métricas Grafana, copias, reversión
grafana/          dashboard para importar en Grafana Cloud
reporte/          reporte HTML de dominios por equipo (Python + SQLite)
docs/diagramas/   diagramas draw.io (actual, con marcas, segmentado, futurista con tráfico animado) y sus generadores
docs/web/         página interactiva (index.html) y el script que la arma desde la plantilla
docs/video/       video para LinkedIn y los scripts que lo graban y le sintetizan la banda sonora
docs/lecciones-routeros.md   lo que aprendí a golpes con el lenguaje de scripts de RouterOS
```

## Requisitos

- Router MikroTik con **RouterOS 7.25 o superior** (las versiones anteriores pueden fallar validando certificados de Grafana).
- Un bot de Telegram (creado con [@BotFather](https://t.me/BotFather)) y tu chat ID.
- Una cuenta gratuita de [Grafana Cloud](https://grafana.com).
- Opcional: memoria USB en el router, Python 3 en la PC para el reporte.

## Instalación

> Las IPs del repositorio son **de ejemplo** (`10.10.10.0/24` red confiable, `10.10.20.0/24` Wi-Fi, `192.0.2.1` módem). Adáptalas a tu red y revisa los nombres de interfaces (`ether1` WAN, `ether2` confiable, `BRIDGE-lAN`) antes de importar. Aplica los cambios de firewall **con la red local conectada** y, si puedes, en Safe Mode.

1. **Configuración base**: revisa e importa en orden los archivos de `router/config/` (`/import file-name=01-redes.rsc`, etc.).
2. **Tokens**: nunca van en los scripts. Guárdalos en archivos del router, fuera de `/export`:
   ```
   /file add name=flash/telegram.token contents="TOKEN_DE_TU_BOT"
   /file add name=flash/grafana.token  contents="TOKEN_DE_GRAFANA"
   ```
3. **Variables**: reemplaza `TU_CHAT_ID` (en `tg-check.rsc`), `TU_USUARIO_GRAFANA` y `TU-ENDPOINT-INFLUX` (en `grafana-push.rsc`) y la IP de tu PC de administración.
4. **Scripts**: los `.rsc` con emojis o tildes deben pasar por `ros_escape.py` antes de subirlos (RouterOS no acepta esos bytes tal cual):
   ```
   python router/scripts/ros_escape.py tg-check.rsc tg-check.esc
   ```
   Luego `tg-setup.rsc` crea las tareas, la vigilancia de internet y la cola de mensajes.
5. **Grafana**: importa `grafana/dashboard-mikrotik.json` y crea la alerta "sin datos" sobre `mikrotik_uptime`.

## Lecciones

El lenguaje de scripts de RouterOS tiene reglas poco documentadas que me obligaron a rediseñar las alertas tres veces: los scripts programados no ven las variables globales, un emoji como argumento rompe la sintaxis, los IDs del log se reinician tras un reboot... Están todas en [`docs/lecciones-routeros.md`](docs/lecciones-routeros.md).

Y una lección de diagnóstico: el cuello de botella de mi internet no era el proveedor, sino el enlace inalámbrico entre la antena y el módem.

## Seguridad de este repositorio

No contiene tokens, llaves, IPs reales, MACs ni nombres de equipos. Si lo usas como base, no subas nunca `flash/*.token`, tus llaves SSH, las copias `.backup` ni el historial de dominios: contiene la navegación de las personas de tu casa.

## Créditos

- Filtro DNS: [StevenBlack/hosts](https://github.com/StevenBlack/hosts).
- Íconos de los diagramas: [draw.io](https://www.drawio.com); logos: [Simple Icons](https://simpleicons.org) (marcas registradas de sus respectivos dueños, usadas solo para identificar productos).
- Diseño, scripts y depuración con la ayuda de [Claude Code](https://claude.com/claude-code).

Licencia [MIT](LICENSE).
