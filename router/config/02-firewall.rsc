# Firewall: entrada/paso, IoT restringido, segmentación, bloqueo DoH, respaldo por celular
# Exportado de RouterOS 7.25 y anonimizado: las IPs son de ejemplo.
# Revisa nombres de interfaces y direcciones antes de importar (/import file-name=...).

/ip firewall address-list add address=1.1.1.1 comment=DoH-Claude list=doh-servers
/ip firewall address-list add address=1.0.0.1 comment=DoH-Claude list=doh-servers
/ip firewall address-list add address=8.8.8.8 comment=DoH-Claude list=doh-servers
/ip firewall address-list add address=8.8.4.4 comment=DoH-Claude list=doh-servers
/ip firewall address-list add address=9.9.9.9 comment=DoH-Claude list=doh-servers
/ip firewall address-list add address=149.112.112.112 comment=DoH-Claude list=doh-servers
/ip firewall address-list add address=208.67.222.222 comment=DoH-Claude list=doh-servers
/ip firewall address-list add address=208.67.220.220 comment=DoH-Claude list=doh-servers
/ip firewall address-list add address=94.140.14.14 comment=DoH-Claude list=doh-servers
/ip firewall address-list add address=94.140.15.15 comment=DoH-Claude list=doh-servers
/ip firewall address-list add address=45.90.28.0/24 comment=DoH-Claude list=doh-servers
/ip firewall address-list add address=45.90.30.0/24 comment=DoH-Claude list=doh-servers
/ip firewall address-list add address=76.76.2.0/24 comment=DoH-Claude list=doh-servers
/ip firewall address-list add address=76.76.10.0/24 comment=DoH-Claude list=doh-servers
/ip firewall address-list add address=185.228.168.0/24 comment=DoH-Claude list=doh-servers
/ip firewall address-list add address=194.242.2.0/24 comment=DoH-Claude list=doh-servers
/ip firewall address-list add address=185.222.222.222 comment=DoH-Claude list=doh-servers
/ip firewall address-list add address=45.11.45.11 comment=DoH-Claude list=doh-servers
/ip firewall address-list add address=10.10.20.197 comment="Chromecast TV" list=iot
/ip firewall address-list add address=10.10.20.200 comment="Samsung (TV\?)" list=iot

/ip firewall filter add action=accept chain=input comment="FW-Claude: input establecidas" connection-state=established,related,untracked
/ip firewall filter add action=drop chain=input comment="FW-Claude: input invalidas" connection-state=invalid
/ip firewall filter add action=accept chain=input comment="FW-Claude: ICMP" protocol=icmp
/ip firewall filter add action=accept chain=input comment="IoT-Claude: IoT solo DNS/DHCP al router (UDP)" dst-port=53,67 protocol=udp src-address-list=iot
/ip firewall filter add action=accept chain=input comment="IoT-Claude: IoT solo DNS al router (TCP)" dst-port=53 protocol=tcp src-address-list=iot
/ip firewall filter add action=drop chain=input comment="IoT-Claude: bloquear IoT hacia el router (SSH/Winbox/web)" src-address-list=iot
/ip firewall filter add action=accept chain=input comment="FW-Claude: acceso desde LAN" in-interface-list=LAN
/ip firewall filter add action=drop chain=input comment="FW-Claude: bloquear resto (WAN)"
/ip firewall filter add action=reject chain=forward comment="DoH-Claude: bloquear DoH/DoT TCP" dst-address-list=doh-servers dst-port=443,853 in-interface-list=LAN protocol=tcp reject-with=tcp-reset
/ip firewall filter add action=reject chain=forward comment="DoH-Claude: bloquear DoH3/DoQ UDP" dst-address-list=doh-servers dst-port=443,853 in-interface-list=LAN protocol=udp reject-with=icmp-port-unreachable
/ip firewall filter add action=reject chain=forward comment="DoH-Claude: bloquear DNS-over-TLS (853)" dst-port=853 in-interface-list=LAN protocol=tcp reject-with=tcp-reset
/ip firewall filter add action=reject chain=forward comment="DoH-Claude: bloquear DNS-over-QUIC (853)" dst-port=853 in-interface-list=LAN protocol=udp reject-with=icmp-port-unreachable
/ip firewall filter add action=drop chain=forward comment="SEG-Claude: Wi-Fi no puede iniciar conexiones hacia la red Confiable" connection-state=new in-interface=BRIDGE-lAN out-interface=ether2
/ip firewall filter
add action=drop chain=forward comment="MOVIL-Claude: los equipos de la casa NO usan los datos del celular" out-interface=lte1
/ip firewall filter add action=accept chain=forward comment="FW-Claude: forward establecidas" connection-state=established,related,untracked
/ip firewall filter add action=drop chain=forward comment="FW-Claude: forward invalidas" connection-state=invalid
/ip firewall filter add action=drop chain=forward comment="FW-Claude: bloquear nuevas desde WAN" connection-nat-state=!dstnat connection-state=new in-interface-list=WAN

/ip firewall nat add action=masquerade chain=srcnat out-interface=ether1
/ip firewall nat add action=redirect chain=dstnat comment="DNS-Claude: forzar DNS del router (UDP)" dst-port=53 in-interface-list=LAN protocol=udp to-ports=53
/ip firewall nat add action=redirect chain=dstnat comment="DNS-Claude: forzar DNS del router (TCP)" dst-port=53 in-interface-list=LAN protocol=tcp to-ports=53
/ip firewall nat
add action=masquerade chain=srcnat comment="MOVIL-Claude: NAT hacia el celular" out-interface=lte1

/ip firewall mangle add action=mark-routing chain=output comment="MOVIL-Claude: HTTPS del router (Telegram/Grafana) por el celular" disabled=yes dst-port=443 new-routing-mark=movil passthrough=no protocol=tcp
/ip firewall mangle add action=mark-routing chain=output comment="MOVIL-Claude: DNS del router por el celular" disabled=yes dst-port=53 new-routing-mark=movil passthrough=no protocol=udp
/ip firewall mangle add action=mark-routing chain=output comment="MOVIL-Claude: DNS TCP del router por el celular" disabled=yes dst-port=53 new-routing-mark=movil passthrough=no protocol=tcp

/routing table add comment="MOVIL-Claude: salida por el celular" fib name=movil

/ip route add comment="MOVIL-Claude: ruta por el celular" dst-address=0.0.0.0/0 gateway=198.51.100.1 routing-table=movil
/ip route add comment="MOVIL-Claude: netwatch mide solo el internet del proveedor" distance=1 dst-address=1.1.1.1/32 gateway=192.0.2.1
/ip route add blackhole comment="MOVIL-Claude: sin el proveedor, 1.1.1.1 no se busca por el celular" distance=2 dst-address=1.1.1.1/32
