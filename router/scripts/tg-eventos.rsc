# Scripts de eventos (Claude). Cada uno solo escribe un mensaje en la cola flash/tgq/ (lo envía tg-check).
# Se instalan como /system script; netwatch y el scheduler de arranque solo los llaman por nombre.

#@tg-ev-inet-down
# Respaldo: el tráfico propio del router (Telegram, Grafana, DNS) pasa a salir por el celular, si está conectado
/ip firewall mangle enable [find comment~"MOVIL-Claude"]
/file add name="flash/tg-inet-down.txt" contents=[:tonum [:timestamp]]
/file add name=("flash/tgq/" . [:tonum [:timestamp]] . "-1.txt") contents=("🔴 Internet caído\\n1.1.1.1 no responde. Te aviso cuando vuelva.\\n🕒 " . [/system clock get date] . " " . [:pick [/system clock get time] 0 5])

#@tg-ev-inet-up
# Volvió el proveedor: el router deja de usar los datos del celular
/ip firewall mangle disable [find comment~"MOVIL-Claude"]
:local dur ""
:do { :local s ([:tonum [:timestamp]] - [:tonum [/file get [find name="flash/tg-inet-down.txt"] contents]]); :set dur ("\\nEstuvo caído: " . ($s / 3600) . " h " . (($s % 3600) / 60) . " min"); /file remove [find name="flash/tg-inet-down.txt"] } on-error={}
:if ([:len $dur] > 0) do={ /file add name=("flash/tgq/" . [:tonum [:timestamp]] . "-2.txt") contents=("🟢 Internet restablecido" . $dur . "\\n🕒 " . [/system clock get date] . " " . [:pick [/system clock get time] 0 5]) }

#@tg-ev-huawei-down
/file add name="flash/tg-huawei-down.txt" contents=[:tonum [:timestamp]]
/file add name=("flash/tgq/" . [:tonum [:timestamp]] . "-3.txt") contents=("📡 Se cayó el enlace con el Huawei\\nEl Huawei está apagado o su Wi-Fi no responde (la antena LiteBeam sí).\\n🕒 " . [/system clock get date] . " " . [:pick [/system clock get time] 0 5])

#@tg-ev-huawei-up
:local dur ""
:do { :local s ([:tonum [:timestamp]] - [:tonum [/file get [find name="flash/tg-huawei-down.txt"] contents]]); :set dur ("\\nEstuvo caído: " . ($s / 3600) . " h " . (($s % 3600) / 60) . " min"); /file remove [find name="flash/tg-huawei-down.txt"] } on-error={}
:if ([:len $dur] > 0) do={ /file add name=("flash/tgq/" . [:tonum [:timestamp]] . "-4.txt") contents=("📡 Enlace con el Huawei restablecido" . $dur . "\\n🕒 " . [/system clock get date] . " " . [:pick [/system clock get time] 0 5]) }

#@tg-ev-boot
/file add name=("flash/tgq/" . [:tonum [:timestamp]] . "-5.txt") contents=("🔄 El router se reinició\\nPosible corte de luz o reinicio manual.\\n🕒 " . [/system clock get date] . " " . [:pick [/system clock get time] 0 5])
