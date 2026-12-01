# Instalación de las alertas Telegram v2 (Claude): cola en archivos. Se ejecuta con /import.
# Limpieza de la versión 1 (funciones globales, que netwatch/scheduler no ven)
/system script remove [find name=tg-lib]
/system script environment remove [find name~"^tg"]
/system scheduler remove [find name~"^tg-"]
/tool netwatch remove [find comment~"^TG:"]

# Carpetas de la cola
:do { /file add name=flash/tgq type=directory } on-error={}
:do { /file add name=flash/tgnew type=directory } on-error={}

# Equipos ya conocidos (todas las MAC con IP asignada hoy), para avisar solo de los nuevos
:local k ""
:foreach l in=[/ip dhcp-server lease find] do={ :set k ($k . [/ip dhcp-server lease get $l mac-address] . "\n") }
:if ([:len [/file find name="flash/tg-known.txt"]] = 0) do={ /file add name="flash/tg-known.txt" contents=$k }

# Revisión cada minuto (envía la cola, accesos, equipos nuevos, temperatura)
/system scheduler add name=tg-check interval=1m on-event="/system script run tg-check" policy=read,write,test,ftp comment="Telegram-Claude: revision y envio cada minuto"
/system scheduler add name=tg-boot start-time=startup on-event=":delay 30s; /system script run tg-ev-boot" policy=read,write,test,ftp comment="Telegram-Claude: aviso de reinicio"

# Vigilancia: internet y enlace con el Huawei
/tool netwatch add host=1.1.1.1 type=icmp interval=30s packet-count=5 packet-interval=200ms thr-loss-percent=80 comment="TG: internet" down-script="/system script run tg-ev-inet-down" up-script="/system script run tg-ev-inet-up"
/tool netwatch add host=192.0.2.1 type=icmp interval=30s packet-count=5 packet-interval=200ms thr-loss-percent=80 comment="TG: enlace Huawei" down-script="/system script run tg-ev-huawei-down" up-script="/system script run tg-ev-huawei-up"

# DHCP: cada IP entregada deja un archivo; tg-check decide si el equipo es nuevo
/ip dhcp-server set [find name=dhcp-lan] lease-script=":if (\$leaseBound = \"1\") do={ /file add name=(\"flash/tgnew/\" . [:tonum [:timestamp]] . \"-\" . [:rndnum from=1000 to=9999] . \".txt\") contents=(\$leaseActMAC . \" IP: \" . \$leaseActIP . \" | Nombre: \" . \$\"lease-hostname\" . \" | Red: Wi-Fi\") }"
/ip dhcp-server set [find name=dhcp-confiable] lease-script=":if (\$leaseBound = \"1\") do={ /file add name=(\"flash/tgnew/\" . [:tonum [:timestamp]] . \"-\" . [:rndnum from=1000 to=9999] . \".txt\") contents=(\$leaseActMAC . \" IP: \" . \$leaseActIP . \" | Nombre: \" . \$\"lease-hostname\" . \" | Red: Confiable\") }"
