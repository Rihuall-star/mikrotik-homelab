# Envía métricas del router a Grafana Cloud (Influx line protocol). Solo números, sin dominios.
# El token vive en el archivo flash/grafana.token (no se incluye en /export ni en las copias .rsc).
:local url "https://TU-ENDPOINT-INFLUX.grafana.net/api/v1/push/influx/write"
:local user "TU_USUARIO_GRAFANA"
:local token ""
:do { :set token [/file get [find name="flash/grafana.token"] contents] } on-error={}
:local dry false
:if ([:typeof $grafanaDry] = "bool") do={ :set dry $grafanaDry }
:local h "host=hex"
:local cpu [/system resource get cpu-load]
:local mfree [/system resource get free-memory]
:local mtot [/system resource get total-memory]
:local up [:tonum [/system resource get uptime]]
:local temp 0
:do { :set temp [/system health get [find name=temperature] value] } on-error={}
:local leases [:len [/ip dhcp-server lease find where status=bound]]
:local conns [:len [/ip firewall connection find]]
:local adl 0
:do { :set adl [/ip dns adlist get [find] match-count] } on-error={}
:local data ("mikrotik," . $h . " cpu=" . $cpu . ",mem_free=" . $mfree . ",mem_total=" . $mtot . ",uptime=" . $up . ",temp=" . $temp . ",dhcp_leases=" . $leases . ",conexiones=" . $conns . ",adlist_bloqueos=" . $adl . "\n")
:foreach i in={"ether1";"BRIDGE-lAN"} do={
  :set data ($data . "mikrotik_if," . $h . ",iface=" . $i . " rx_bytes=" . [/interface get $i rx-byte] . ",tx_bytes=" . [/interface get $i tx-byte] . "\n")
}
:foreach q in=[/queue simple find] do={
  :local b [/queue simple get $q bytes]
  :local p [:find $b "/"]
  :set data ($data . "mikrotik_queue," . $h . ",cola=" . [/queue simple get $q name] . " up_bytes=" . [:pick $b 0 $p] . ",down_bytes=" . [:pick $b ($p+1) [:len $b]] . "\n")
}
:local fwin [/ip firewall filter get [find comment="FW-Claude: bloquear resto (WAN)"] packets]
:local fwfw [/ip firewall filter get [find comment="FW-Claude: bloquear nuevas desde WAN"] packets]
:local doh 0
:foreach r in=[/ip firewall filter find comment~"DoH-Claude"] do={ :set doh ($doh + [/ip firewall filter get $r packets]) }
:set data ($data . "mikrotik_fw," . $h . " wan_input_drop=" . $fwin . ",wan_forward_drop=" . $fwfw . ",doh_bloqueos=" . $doh . "\n")
:local ok 0
:local sum 0
:foreach r in=[/ping 1.1.1.1 count=5 interval=200ms as-value] do={
  :if ([:typeof ($r->"time")] = "time") do={ :set ok ($ok + 1); :set sum ($sum + [:tonum (($r->"time") * 1000000)]) }
}
:local rtt 0
:if ($ok > 0) do={ :set rtt ($sum / $ok) }
:set data ($data . "mikrotik_ping," . $h . ",destino=1.1.1.1 rtt_us=" . $rtt . ",perdida_pct=" . ((5 - $ok) * 20) . "\n")
:if ($dry) do={ :put $data; :return "" }
:if ([:len $token] < 20) do={ :log warning "Grafana: falta el token (archivo flash/grafana.token)"; :return "" }
:local auth [:convert to=base64 ($user . ":" . $token)]
:do {
  /tool fetch url=$url http-method=post check-certificate=yes output=none http-header-field=("Authorization: Basic " . $auth . ",Content-Type: text/plain") http-data=$data
} on-error={ :log warning "Grafana: fallo el envio de metricas" }

