# Copia semanal de la configuración en la USB. Guarda .backup (restauración completa) y .rsc (legible, sin token).
:local d [/system clock get date]
:local base ("usb1-part1/backups/auto-" . $d)
/system backup save name=$base dont-encrypt=yes
/export file=$base
:delay 3s
# Rotación: conservar los 16 archivos más recientes (8 semanas). Los arrays con clave se ordenan solos.
:local m [:toarray ""]
:foreach f in=[/file find where name~"usb1-part1/backups/auto-"] do={ :set ($m->[/file get $f name]) $f }
:local sobran ([:len $m] - 16)
:foreach n,id in=$m do={ :if ($sobran > 0) do={ /file remove $id; :set sobran ($sobran - 1) } }
:log info ("Backup semanal guardado: " . $base)

