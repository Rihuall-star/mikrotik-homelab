# Revisión cada minuto (Claude). Cola de mensajes en archivos flash/tgq/*.txt:
# los ven todos los scripts (netwatch, scheduler, DHCP) y sobreviven a reinicios.
:local hora ([/system clock get date] . " " . [:pick [/system clock get time] 0 5])
:local q do={ /file add name=("flash/tgq/" . [:tonum [:timestamp]] . "-" . [:rndnum from=1000 to=9999] . ".txt") contents=($m . "\\n🕒 " . $h) }

# --- Accesos al router. La hora del log es texto ("2026-11-30 19:32:00") y los IDs internos se reinician
#     con cada reinicio, así que la hora se convierte a número AAAAMMDDhhmmss (siempre creciente con NTP).
#     Se procesan solo los eventos posteriores al último revisado, guardado en flash/tg-lastlog.txt ---
:local ultimo 0
:do { :set ultimo [:tonum [/file get [find name="flash/tg-lastlog.txt"] contents]] } on-error={}
:local mayor $ultimo
:local hoy [/system clock get date]
:foreach e in=[/log find where topics~"account" or topics~"critical"] do={
  :local ts [/log get $e time]
  :if ([:len $ts] = 8) do={ :set ts ($hoy . " " . $ts) }
  :local n [:tonum ([:pick $ts 0 4] . [:pick $ts 5 7] . [:pick $ts 8 10] . [:pick $ts 11 13] . [:pick $ts 14 16] . [:pick $ts 17 19])]
  :if ($n > $ultimo) do={
    :if ($n > $mayor) do={ :set mayor $n }
    :local m [/log get $e message]
    :if ($m~"login failure") do={
      [$q m=("⚠️ Intento de acceso FALLIDO al router\\n" . $m) h=$hora]
    } else={
      :if ($m~"logged in" && !($m~"user monitor") && !($m~"from 10.10.10.9 via ssh")) do={
        [$q m=("🔑 Inicio de sesión en el router\\n" . $m) h=$hora]
      }
    }
  }
}
:if ($mayor > $ultimo) do={
  :if ([:len [/file find name="flash/tg-lastlog.txt"]] = 0) do={ /file add name="flash/tg-lastlog.txt" contents=$mayor } else={ /file set [find name="flash/tg-lastlog.txt"] contents=$mayor }
}

# --- Equipos nuevos: el DHCP deja un archivo por cada IP entregada; aquí se filtran los ya conocidos ---
:local conocidos ""
:do { :set conocidos [/file get [find name="flash/tg-known.txt"] contents] } on-error={}
:foreach f in=[/file find where name~"^flash/tgnew/"] do={
  :local d [/file get $f contents]
  :local mac [:pick $d 0 17]
  :if ([:len $mac] = 17 && [:typeof [:find $conocidos $mac]] = "nil") do={
    :set conocidos ($conocidos . $mac . "\n")
    :local resto [:pick $d 18 [:len $d]]
    [$q m=("🆕 Equipo nuevo en la red\\nMAC: " . $mac . "\\n" . $resto) h=$hora]
  }
  /file remove $f
}
:do { /file set [find name="flash/tg-known.txt"] contents=$conocidos } on-error={}

# --- Temperatura (con estado en archivo para no repetir) ---
:local temp 0
:do { :set temp [/system health get [find name=temperature] value] } on-error={}
:local alta ([:len [/file find name="flash/tg-temp-alta.txt"]] > 0)
:if ($temp > 60 && !$alta) do={
  /file add name="flash/tg-temp-alta.txt" contents="1"
  [$q m=("🌡️ Temperatura alta en el router: " . $temp . " °C\\nRevisa que tenga ventilación.") h=$hora]
}
:if ($temp < 55 && $alta) do={
  /file remove [find name="flash/tg-temp-alta.txt"]
  [$q m=("🌡️ Temperatura normalizada: " . $temp . " °C") h=$hora]
}

# --- Respaldo por el celular: el desvío (MOVIL-Claude) solo tiene sentido si el proveedor está caído Y el celular conectado ---
:local celular false
:do { :set celular [/interface get [find name=lte1] running] } on-error={}
:local win "up"
:do { :set win [/tool netwatch get [find comment="TG: internet"] status] } on-error={}
:if ($celular) do={
  # la IP del celular puede cambiar al reconectarse: se copia su puerta de enlace a la tabla "movil"
  :local gw ""
  :do { :set gw [/ip dhcp-client get [find interface=lte1] gateway] } on-error={}
  :if ([:len $gw] > 0) do={ /ip route set [find comment="MOVIL-Claude: ruta por el celular"] gateway=$gw }
}
:if ($celular && $win = "down") do={ /ip firewall mangle enable [find comment~"MOVIL-Claude"] } else={ /ip firewall mangle disable [find comment~"MOVIL-Claude"] }

# --- Enviar la cola: lo que falla (sin internet) se queda para el próximo minuto ---
:local t ""
:do { :set t [/file get [find name="flash/telegram.token"] contents] } on-error={}
# Sin internet (según netwatch) no se intenta: cada intento fallido tarda varios segundos
:local net "up"
:do { :set net [/tool netwatch get [find comment="TG: internet"] status] } on-error={}
# ...salvo que esté activo el respaldo por el celular (reglas MOVIL-Claude habilitadas)
:local movil false
:foreach r in=[/ip firewall mangle find where comment~"MOVIL-Claude"] do={ :if (![/ip firewall mangle get $r disabled]) do={ :set movil true } }
:if ([:len $t] > 20 && ($net != "down" || $movil)) do={
  :foreach f in=[/file find where name~"^flash/tgq/"] do={
    :local body [/file get $f contents]
    :local ok false
    :do {
      /tool fetch url=("https://api.telegram.org/bot" . $t . "/sendMessage") http-method=post check-certificate=yes output=none http-header-field="Content-Type: application/json" http-data=("{\"chat_id\":TU_CHAT_ID,\"text\":\"" . $body . "\"}")
      :set ok true
    } on-error={}
    :if ($ok) do={ /file remove $f }
  }
}
