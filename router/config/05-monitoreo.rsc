# Monitoreo: registro DNS en USB, vigilancia de internet, tareas programadas
# Exportado de RouterOS 7.25 y anonimizado: las IPs son de ejemplo.
# Revisa nombres de interfaces y direcciones antes de importar (/import file-name=...).

/system logging action add disk-file-count=150 disk-file-name=usb1-part1/dnslog/dns disk-lines-per-file=50000 name=dnsusb target=disk

/system logging action add disk-file-count=150 disk-file-name=usb1-part1/dnslog/dns disk-lines-per-file=50000 name=dnsusb target=disk
/system logging add action=dnsusb regex="query from" topics=dns,!packet

/tool netwatch add comment="TG: internet" down-script="/system script run tg-ev-inet-down" host=1.1.1.1 interval=30s packet-count=5 packet-interval=200ms thr-loss-percent=80% type=icmp up-script="/system script run tg-ev-inet-up"
/tool netwatch add comment="TG: enlace Huawei" down-script="/system script run tg-ev-huawei-down" host=192.0.2.1 interval=30s packet-count=5 packet-interval=200ms thr-loss-percent=80% type=icmp up-script="/system script run tg-ev-huawei-up"

/system scheduler add comment="Adlist-Claude: actualizar lista diaria" !days interval=1d name=adlist-update on-event="/ip dns adlist reload" policy=ftp,reboot,read,write,policy,test,password,sniff,sensitive,romon start-date=2026-11-29 start-time=04:30:00
/system scheduler add comment="Grafana-Claude: enviar metricas cada minuto" !days interval=1m name=grafana-push on-event="/system script run grafana-push" policy=read,write,test start-date=2026-11-29 start-time=22:18:20
/system scheduler add comment="Backup-Claude: domingos 03:00" !days interval=1w name=backup-semanal on-event="/system script run backup-semanal" policy=ftp,read,write,policy,test,sensitive start-date=2026-12-06 start-time=03:00:00
/system scheduler add comment="SEG-Claude: quitar proxy-arp temporal" !days name=proxyarp-off on-event="/interface bridge set BRIDGE-lAN arp=enabled; /log info \"SEG-Claude: proxy-arp desactivado\"; /system scheduler remove [find name=proxyarp-off]" policy=ftp,reboot,read,write,policy,test,password,sniff,sensitive,romon start-date=2026-12-01 start-time=23:50:00
/system scheduler add comment="Telegram-Claude: revision y envio cada minuto" !days interval=1m name=tg-check on-event="/system script run tg-check" policy=ftp,read,write,test start-date=2026-11-30 start-time=00:44:45
/system scheduler add comment="Telegram-Claude: aviso de reinicio" !days name=tg-boot on-event=":delay 30s; /system script run tg-ev-boot" policy=ftp,read,write,test start-time=startup
