# DNS: servidor del router, filtro StevenBlack (adlist) y bloqueo de servidores DoH
# Exportado de RouterOS 7.25 y anonimizado: las IPs son de ejemplo.
# Revisa nombres de interfaces y direcciones antes de importar (/import file-name=...).

/ip dns set allow-remote-requests=yes cache-size=32768KiB servers=1.1.1.1,1.0.0.1
/ip dns adlist add url=https://raw.githubusercontent.com/StevenBlack/hosts/master/hosts
/ip dns static add comment=DoH-Claude match-subdomain=yes name=use-application-dns.net type=NXDOMAIN
/ip dns static add comment=DoH-Claude match-subdomain=yes name=dns.google type=NXDOMAIN
/ip dns static add comment=DoH-Claude match-subdomain=yes name=dns.google.com type=NXDOMAIN
/ip dns static add comment=DoH-Claude match-subdomain=yes name=cloudflare-dns.com type=NXDOMAIN
/ip dns static add comment=DoH-Claude match-subdomain=yes name=one.one.one.one type=NXDOMAIN
/ip dns static add comment=DoH-Claude match-subdomain=yes name=dns.quad9.net type=NXDOMAIN
/ip dns static add comment=DoH-Claude match-subdomain=yes name=doh.opendns.com type=NXDOMAIN
/ip dns static add comment=DoH-Claude match-subdomain=yes name=dns.opendns.com type=NXDOMAIN
/ip dns static add comment=DoH-Claude match-subdomain=yes name=dns.nextdns.io type=NXDOMAIN
/ip dns static add comment=DoH-Claude match-subdomain=yes name=dns.adguard-dns.com type=NXDOMAIN
/ip dns static add comment=DoH-Claude match-subdomain=yes name=dns.adguard.com type=NXDOMAIN
/ip dns static add comment=DoH-Claude match-subdomain=yes name=doh.cleanbrowsing.org type=NXDOMAIN
/ip dns static add comment=DoH-Claude match-subdomain=yes name=dns.controld.com type=NXDOMAIN
/ip dns static add comment=DoH-Claude match-subdomain=yes name=doh.mullvad.net type=NXDOMAIN
/ip dns static add comment=DoH-Claude match-subdomain=yes name=dns.mullvad.net type=NXDOMAIN
/ip dns static add comment=DoH-Claude match-subdomain=yes name=doh.dns.sb type=NXDOMAIN
/ip dns static add comment=DoH-Claude match-subdomain=yes name=dns.alidns.com type=NXDOMAIN
/ip dns static add comment=DoH-Claude match-subdomain=yes name=doh.pub type=NXDOMAIN
