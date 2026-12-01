# Redes: listas de interfaces (WAN/LAN), pools y servidores DHCP (Wi-Fi y Confiable)
# Exportado de RouterOS 7.25 y anonimizado: las IPs son de ejemplo.
# Revisa nombres de interfaces y direcciones antes de importar (/import file-name=...).

/interface list add comment=FW-Claude name=WAN
/interface list add comment=FW-Claude name=LAN
/interface list member add interface=ether1 list=WAN
/interface list member add interface=BRIDGE-lAN list=LAN
/interface list member add comment="Red Confiable (Claude)" interface=ether2 list=LAN
/interface list member add comment="Celular (anclaje USB) como WAN de respaldo" interface=lte1 list=WAN

/interface list member add interface=ether1 list=WAN
/interface list member add interface=BRIDGE-lAN list=LAN
/interface list member add comment="Red Confiable (Claude)" interface=ether2 list=LAN
/interface list member add comment="Celular (anclaje USB) como WAN de respaldo" interface=lte1 list=WAN

/ip pool add comment="DHCP LAN (Claude)" name=pool-lan ranges=10.10.20.100-10.10.20.200
/ip pool add comment="Red Confiable (Claude)" name=pool-confiable ranges=10.10.10.100-10.10.10.150

/ip dhcp-server network add address=10.10.20.0/24 comment="DHCP LAN (Claude)" dns-server=10.10.20.1 gateway=10.10.20.1
/ip dhcp-server network add address=10.10.10.0/24 comment="Red Confiable (Claude)" dns-server=10.10.10.1 gateway=10.10.10.1

/ip dhcp-server add address-pool=pool-lan comment="DHCP LAN (Claude)" interface=BRIDGE-lAN lease-script=":if (\$leaseBound = \"1\") do={ /file add name=(\"flash/tgnew/\" . [:tonum [:timestamp]] . \"-\" . [:rndnum from=1000 to=9999] . \".txt\") contents=(\$leaseActMAC . \" IP: \" . \$leaseActIP . \" | Nombre: \" . \$\"lease-hostname\" . \" | Red: Wi-Fi\") }" lease-time=1d name=dhcp-lan
/ip dhcp-server add address-pool=pool-confiable comment="Red Confiable (Claude)" interface=ether2 lease-script=":if (\$leaseBound = \"1\") do={ /file add name=(\"flash/tgnew/\" . [:tonum [:timestamp]] . \"-\" . [:rndnum from=1000 to=9999] . \".txt\") contents=(\$leaseActMAC . \" IP: \" . \$leaseActIP . \" | Nombre: \" . \$\"lease-hostname\" . \" | Red: Confiable\") }" lease-time=1d name=dhcp-confiable
/ip dhcp-server alert add disabled=no interface=BRIDGE-lAN
/ip dhcp-server network add address=10.10.20.0/24 comment="DHCP LAN (Claude)" dns-server=10.10.20.1 gateway=10.10.20.1
/ip dhcp-server network add address=10.10.10.0/24 comment="Red Confiable (Claude)" dns-server=10.10.10.1 gateway=10.10.10.1
