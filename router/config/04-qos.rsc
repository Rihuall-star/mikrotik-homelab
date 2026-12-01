# QoS: prioridad y ancho de banda garantizado para la TV
# Exportado de RouterOS 7.25 y anonimizado: las IPs son de ejemplo.
# Revisa nombres de interfaces y direcciones antes de importar (/import file-name=...).

/queue simple add comment="QoS (Claude): limite total de la linea" max-limit=60M/55M name=LAN-total target=10.10.0.0/16
/queue simple add comment="QoS (Claude): TV prioridad maxima" limit-at=2M/15M max-limit=60M/55M name=TV-Chromecast parent=LAN-total priority=1/1 target=10.10.20.197/32
/queue simple add comment="QoS (Claude): resto de equipos, reparto justo" limit-at=1M/5M max-limit=60M/55M name=Resto parent=LAN-total queue=pcq-upload-default/pcq-download-default target=10.10.0.0/16
