# Lecciones aprendidas con RouterOS

Siete cosas que no estaban en la documentación (o estaban bien escondidas) y que costaron horas.

## 1. Los scripts automáticos no ven las variables globales que creas desde la consola

Netwatch, el scheduler y los scripts del DHCP corren en su propio entorno. Una función global definida desde una sesión SSH aparece en `/system script environment`, pero para ellos vale `nothing`.

**Solución:** una cola de mensajes en **archivos** (`flash/tgq/*.txt`). Cada evento escribe un archivo; una tarea cada minuto los envía y borra los que salieron bien. Los archivos los ven todos los scripts y sobreviven a reinicios: si se corta la luz, el aviso igual llega al volver.

## 2. Un emoji escrito como argumento de una función da error de sintaxis

```
[$enviar msg="✅ listo"]      # syntax error
[$enviar msg=("✅ listo")]    # funciona
```

Además, al subir un script con emojis o tildes hay que codificar cada byte no ASCII como `\XX` (ver `router/scripts/ros_escape.py`). Y por SSH, cada línea se interpreta por separado: los bloques `do={ ... }` de varias líneas solo funcionan dentro de un script.

## 3. La hora del log es texto y los IDs del log se reinician

`/log get <id> time` devuelve un texto (`"2026-11-30 19:32:00"`), que no se puede comparar con `[:timestamp]`. Y los IDs internos (`*6F9D`) vuelven a empezar después de un reinicio: usarlos como "último evento revisado" deja de funcionar en silencio.

**Solución:** convertir la hora a un número `AAAAMMDDhhmmss`, que siempre crece gracias a NTP.

## 4. Si la ruta principal desaparece, el tráfico se va por la de respaldo sin avisar

Al perder la IP del módem por DHCP, la ruta del celular (distancia 2) pasó a ser la principal y **toda la casa** empezó a usar los datos móviles. El monitoreo, además, "vio" internet por el celular y anunció un falso "restablecido".

**Solución:** una regla de firewall que impide a la LAN salir por el celular, y una ruta `/32` (con un blackhole de respaldo) que obliga al monitoreo a medir solo el proveedor principal.

## 5. Una máscara /16 solapaba la red nueva

Al separar la PC en `x.x.30.0/24`, los equipos Wi-Fi (con máscara `/16`) creían que la PC estaba en su misma red y le respondían directo, sin pasar por el router. Reducir la red Wi-Fi a `/24` lo resolvió; un proxy-ARP temporal cubrió los equipos mientras renovaban su IP.

## 6. Mantener el firmware al día no es opcional

RouterOS 7.17 rechazaba la cadena de certificados de DigiCert (la de Grafana Cloud) aun con la raíz y el intermedio instalados. Con 7.25, que trae certificados raíz incluidos, funcionó a la primera, con verificación activa.

## 7. Medir antes de culpar al proveedor

El enlace inalámbrico hasta el módem negociaba 150 Mbps físicos con una sola cadena (unos 60 reales) y la antena tiene un puerto de 100 Mbps. El plan era de 100 Mbps: el límite estaba en casa, no en el proveedor.
