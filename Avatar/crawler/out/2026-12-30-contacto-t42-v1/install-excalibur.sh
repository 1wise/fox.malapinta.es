#!/usr/bin/env bash
set -euo pipefail
test "$(id -u)" = 0
src=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
ip=${1:?Uso: sudo bash install-excalibur.sh IP_PRIVADA_SMTP}
python3 - "$ip" <<'PY'
import ipaddress,sys
a=ipaddress.ip_address(sys.argv[1])
assert a.version==4 and a.is_private and not a.is_loopback and not a.is_unspecified, 'Se requiere la IP privada local del SMTP'
PY
ip -4 addr show | grep -F " $ip/" >/dev/null
(cd "$src" && sha256sum -c MANIFEST.sha256 && PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -q test_contact)
dst=/opt/t42-contact/1.0.0
unit=/etc/systemd/system/t42-contact.service
conf=/etc/nginx/conf.d/t42.conf
index=/var/www/t42.pro/index.html
test ! -e "$dst" && test ! -e "$unit"
test -f "$conf"
! ss -H -ltn 'sport = :8792' | grep -q .
systemctl is-active --quiet postfix-t42
backup=/var/backups/t42-contact/$(date +%Y%m%d-%H%M%S)
install -d -m700 "$backup"
cp -a "$conf" "$backup/t42.conf"
if [[ -f "$index" && ! -L "$index" ]]; then cp -a "$index" "$backup/index.html"; fi
port_added=0
rollback(){
  rc=$?
  trap - EXIT
  if ((rc)); then
    echo "Restauración: $backup" >&2
    cp -a "$backup/t42.conf" "$conf"
    if [[ -f "$backup/index.html" ]]; then cp -a "$backup/index.html" "$index"; fi
    nginx -t && systemctl reload nginx || true
    systemctl disable --now t42-contact.service || true
    rm -f "$unit"
    systemctl daemon-reload
    rm -rf "$dst"
    if ((port_added)); then semanage port -d -t http_port_t -p tcp 8792 || true; fi
  fi
  exit "$rc"
}
trap rollback EXIT
install -d -m755 "$dst"
install -m644 "$src/contact.py" "$dst/contact.py"
cat > "$unit" <<EOF
[Unit]
Description=T42 formulario institucional
Requires=postfix-t42.service
After=network-online.target postfix-t42.service
[Service]
Type=simple
DynamicUser=yes
Environment=PYTHONDONTWRITEBYTECODE=1
Environment=T42_CONTACT_SMTP_IP=$ip
Environment=SSL_CERT_FILE=/etc/pki/ca-trust/extracted/pem/tls-ca-bundle.pem
ExecStart=/usr/bin/python3 $dst/contact.py
Restart=on-failure
RestartSec=5
NoNewPrivileges=yes
PrivateTmp=yes
ProtectSystem=strict
ProtectHome=yes
RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6
IPAddressDeny=any
IPAddressAllow=localhost $ip/32
UMask=0077
[Install]
WantedBy=multi-user.target
EOF
if command -v restorecon >/dev/null; then restorecon -RF "$dst" "$unit"; fi
if command -v getenforce >/dev/null && [[ $(getenforce) != Disabled ]]; then
  if ! semanage port -l | grep -E '^http_port_t[[:space:]]+tcp[[:space:]].*\b8792\b' >/dev/null; then
    semanage port -a -t http_port_t -p tcp 8792
    port_added=1
  fi
fi
python3 - "$conf" "$index" <<'PY'
from pathlib import Path
import sys,re
p=Path(sys.argv[1]); s=p.read_text()
assert 'zone=t42_contact_rate:' not in s and 'location = /contacto/' not in s, 'Ya hay configuración de contacto'
pat=r'(?m)^([ \t]*server_name[ \t]+t42\.pro[ \t]+www\.t42\.pro;\s*\n[ \t]*root[ \t]+/var/www/t42\.pro;)'
assert len(re.findall(pat,s))==1,'No se reconoce el vhost principal, no se modifica'
block='''
    location = /contacto { return 308 https://t42.pro/contacto/; }
    location = /contacto/ {
        limit_req zone=t42_contact_rate burst=3 nodelay;
        limit_req_status 429;
        limit_conn t42_contact_conn 2;
        limit_conn_status 429;
        client_max_body_size 8k;
        client_body_timeout 10s;
        proxy_pass http://127.0.0.1:8792;
        proxy_http_version 1.1;
        proxy_set_header Connection "";
        proxy_set_header Host $host;
        proxy_set_header X-T42-Client-IP $remote_addr;
        proxy_set_header X-T42-Referrer $http_referer;
        proxy_connect_timeout 3s;
        proxy_read_timeout 25s;
        access_log off;
    }
'''
s=re.sub(pat,lambda m:m.group(1)+block,s,count=1)
s='limit_req_zone $binary_remote_addr zone=t42_contact_rate:1m rate=3r/m;\nlimit_conn_zone $binary_remote_addr zone=t42_contact_conn:1m;\n'+s
p.write_text(s)
i=Path(sys.argv[2])
if i.is_file() and not i.is_symlink():
    t=i.read_text()
    if '</body>' in t.lower() and 'id="t42-contact-links"' not in t:
        links='<p id="t42-contact-links" style="text-align:center;padding:1rem"><a href="/contacto/?origen=t42&amp;pagina=/">Contacto</a> · <a href="https://github.com/1wise">GitHub · 1wise</a></p>'
        t=re.sub(r'</body>',lambda m:links+m.group(0),t,count=1,flags=re.I)
        i.write_text(t)
        print('Enlaces añadidos a la portada T42')
PY
nginx -t
systemctl daemon-reload
systemctl enable --now t42-contact.service
for i in {1..10}; do
  if curl -fsS --max-time 2 http://127.0.0.1:8792/contacto/ >/dev/null 2>&1; then break; fi
  sleep 1
done
curl -fsS http://127.0.0.1:8792/contacto/ | grep -q 'Correspondencia T42'
systemctl reload nginx
sleep 2
curl -4fsS --resolve t42.pro:443:127.0.0.1 'https://t42.pro/contacto/?origen=fox-ask-jeeves&pagina=/contacto.html' | grep -q 'Correspondencia T42'
echo "FORMULARIO T42 ACTIVO | https://t42.pro/contacto/ | copia de seguridad $backup"
