/ip firewall filter remove [find comment~"SEG-Claude"]
/ip dhcp-server remove [find name=dhcp-confiable]
/ip dhcp-server network remove [find address="10.10.10.0/24"]
/ip dhcp-server lease remove [find server=dhcp-confiable]
/ip pool remove [find name=pool-confiable]
/ip address remove [find address="10.10.10.1/24"]
/interface list member remove [find interface=ether2]
/interface bridge port add bridge=BRIDGE-lAN interface=ether2
/interface disable ether2
:delay 4s
/interface enable ether2
:log warning "SEG-Claude: ROLLBACK ejecutado, ether2 vuelve al bridge"
/system scheduler remove [find name=seg-rollback]

