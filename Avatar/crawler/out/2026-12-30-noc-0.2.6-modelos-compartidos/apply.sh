#!/usr/bin/env bash
set -euo pipefail
test "$(id -u)" = 0
src=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
base=/opt/fox-ask-jeeves/0.2.0
api=fox-ask-jeeves-api.service
model_ip=${1:?Uso: sudo bash apply.sh IP_PRIVADA_MODELOS RED_PRIVADA_AUTORIZADA}
client=${2:?Falta red privada autorizada}
python3 - "$model_ip" "$client" <<'PY'
import ipaddress,sys
a=ipaddress.ip_address(sys.argv[1]);n=ipaddress.ip_network(sys.argv[2],strict=False)
assert a.version==4 and a.is_private and not a.is_loopback and n.version==4 and n.is_private and n.prefixlen>=24,'IP y red privadas necesarias'
PY
unit=/etc/systemd/system/fox-noc-models.service
conf=/etc/nginx/conf.d/fox.ask-jeeves.pro.conf
mapfile -t gconfs < <(grep -lF 'root /srv/www/fox.malapinta.es/guild-native-current;' /etc/nginx/conf.d/*.conf || true)
[[ ${#gconfs[@]} = 1 ]] || { echo 'No se reconoce el vhost Guild'; exit 1; }
gconf=${gconfs[0]}
(cd "$src" && sha256sum -c MANIFEST.sha256)
(cd "$base" && sha256sum -c "$src/base.sha256")
test ! -e "$unit" && test ! -e "$base/model_web.py" && test ! -e "$base/data/rag-tags-v1.3.json"
! ss -H -ltn 'sport = :8793' | grep -q .
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
cp -a "$base"/{fox_crawler,data,dist,tests,simulate.py,cobertura.py,library_import.py,fox_rag.py} "$stage/"
for f in api.py rag.py guild_bridge.py; do install -m644 "$src/$f" "$stage/fox_crawler/$f"; done
install -m644 "$src/rag-tags-v1.3.json" "$stage/data/"
install -m644 "$src/model_web.py" "$stage/"
install -m644 "$src/"{test_web.py,test_bridge.py} "$stage/tests/"
(cd "$stage" && PYTHONDONTWRITEBYTECODE=1 "$base/.venv/bin/python" -m unittest discover -s tests -q)
backup=/var/backups/fox-noc/model-web-$(date +%Y%m%d-%H%M%S)
install -d -m700 "$backup"
cp -a "$base/fox_crawler/"{api.py,rag.py,guild_bridge.py} "$backup/"
cp -a "$conf" "$backup/noc.conf"
cp -a "$gconf" "$backup/guild.conf"
port_added=0
rollback(){
  rc=$?
  trap - EXIT
  if ((rc)); then
    systemctl disable --now fox-noc-models.service || true
    rm -f "$unit" "$base/model_web.py" "$base/data/rag-tags-v1.3.json"
    systemctl daemon-reload
    cp -a "$backup/"{api.py,rag.py,guild_bridge.py} "$base/fox_crawler/"
    cp -a "$backup/noc.conf" "$conf"
    cp -a "$backup/guild.conf" "$gconf"
    systemctl restart "$api" || true
    nginx -t && systemctl reload nginx || true
    if ((port_added)); then semanage port -d -t http_port_t -p tcp 8793 || true; fi
  fi
  rm -rf "$stage"
  exit "$rc"
}
trap rollback EXIT
python3 - "$conf" "$gconf" <<'PY'
import sys
from pathlib import Path
p=Path(sys.argv[1]);s=p.read_text();mark=r'  location ~ ^/[a-z0-9_-]+\.html$ {'
assert s.count(mark)==1 and 'location = /consultar-rag.html' not in s
block='''  location = /consultar-rag.html {
      limit_req zone=fox_model_rate burst=4 nodelay;
      limit_req_status 429;
      limit_conn fox_model_conn 2;
      limit_conn_status 429;
      client_max_body_size 16k;
      client_body_buffer_size 32k;
      proxy_request_buffering on;
      proxy_pass http://127.0.0.1:8793;
      proxy_pass_request_headers off;
      proxy_set_header Host $host;
      proxy_set_header Origin $http_origin;
      proxy_set_header X-FOX-Client-IP $remote_addr;
      proxy_set_header Content-Type $content_type;
      proxy_set_header Content-Length $content_length;
      proxy_set_header Connection "";
      proxy_connect_timeout 3s;
      proxy_read_timeout 265s;
      access_log off;
  }
'''
p.write_text('limit_req_zone $binary_remote_addr zone=fox_model_rate:1m rate=4r/m;\nlimit_conn_zone $binary_remote_addr zone=fox_model_conn:1m;\n'+s.replace(mark,block+mark,1))
p=Path(sys.argv[2]);s=p.read_text();mark='    root /srv/www/fox.malapinta.es/guild-native-current;'
assert s.count(mark)==1 and 'noc-guild.css' not in s
block=r'''
    location = /noc-guild.css {
        alias /opt/fox-ask-jeeves/0.2.0/dist/noc.css;
    }
    location ~ ^/noc-biblioteca(?:-[a-z0-9_-]+)?\.html$ {
        limit_req zone=fox_requests burst=10 nodelay;
        limit_except GET { deny all; }
        proxy_pass_request_headers off;
        proxy_pass_request_body off;
        proxy_set_header Content-Length "";
        proxy_set_header Host $host;
        proxy_pass http://127.0.0.1:8790;
        proxy_connect_timeout 3s;
        proxy_read_timeout 10s;
    }
'''
p.write_text(s.replace(mark,mark+'\n'+block,1))
PY
if command -v getenforce >/dev/null && [[ $(getenforce) != Disabled ]]; then
  if ! semanage port -l | grep -E '^http_port_t[[:space:]]+tcp[[:space:]].*\b8793\b' >/dev/null; then semanage port -a -t http_port_t -p tcp 8793;port_added=1; fi
fi
nginx -t
for f in api.py rag.py guild_bridge.py; do install -m644 "$src/$f" "$base/fox_crawler/$f"; done
install -m644 "$src/rag-tags-v1.3.json" "$base/data/"
install -m644 "$src/model_web.py" "$base/"
cat > "$unit" <<EOF
[Unit]
Description=FOX consulta RAG monomodel con BYOK
Requires=fox-ask-jeeves-api.service
After=network-online.target fox-ask-jeeves-api.service
Wants=network-online.target
[Service]
Type=simple
DynamicUser=yes
Environment=PYTHONDONTWRITEBYTECODE=1
Environment=FOX_LOCAL_HOST=$model_ip
Environment=FOX_LOCAL_CLIENTS=$client,127.0.0.1/32
Environment=SSL_CERT_FILE=/etc/pki/ca-trust/extracted/pem/tls-ca-bundle.pem
WorkingDirectory=$base
ExecStart=$base/.venv/bin/python $base/model_web.py
Restart=on-failure
RestartSec=5
NoNewPrivileges=yes
PrivateTmp=yes
ProtectSystem=strict
ProtectHome=yes
RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6
UMask=0077
[Install]
WantedBy=multi-user.target
EOF
restorecon "$base/fox_crawler/"{api.py,rag.py,guild_bridge.py} "$base/data/rag-tags-v1.3.json" "$base/model_web.py" "$unit"
systemctl daemon-reload
systemctl restart "$api"
systemctl enable --now fox-noc-models.service
for i in {1..12}; do
  if curl -fsS --max-time 2 http://127.0.0.1:8793/consultar-rag.html >"$stage/form.html" 2>/dev/null; then break; fi
  sleep 1
done
grep -q 'type="password"' "$stage/form.html"
systemctl reload nginx
sleep 2
curl -4fsS --resolve fox.ask-jeeves.pro:443:127.0.0.1 https://fox.ask-jeeves.pro/consultar-rag.html -o "$stage/model.html"
grep -q 'Contar tokens' "$stage/model.html"
curl -4fsS --resolve fox.malapinta.es:443:127.0.0.1 https://fox.malapinta.es/noc-biblioteca.html -o "$stage/guild.html"
grep -q '/noc-biblioteca-editor-ccn-cert.html' "$stage/guild.html"
curl -4fsS --resolve fox.malapinta.es:443:127.0.0.1 https://fox.malapinta.es/noc-guild.css -o "$stage/guild.css"
curl -4fsS --resolve fox.malapinta.es:443:127.0.0.1 https://fox.malapinta.es/noc-observatorio.json -o "$stage/guild.json"
curl -4fsS --resolve fox.ask-jeeves.pro:443:127.0.0.1 https://fox.ask-jeeves.pro/observatorio.json -o "$stage/noc.json"
python3 - "$stage/guild.json" "$stage/noc.json" <<'PY'
import sys,json
a,b=[json.load(open(f)) for f in sys.argv[1:]]
if a['generatedAt']==b['generatedAt']:
    assert a['entries']==b['entries'] and a['totalDistinct']==b['totalDistinct']
    print('MISMA INSTANTÁNEA, MISMOS DATOS:',a['totalDistinct'],a.get('enrichedCount'))
else:print('El timer actualizó entre las lecturas; ambos consumen la misma API.')
PY
echo 'FOX 0.2.6 · FORMULARIO DE MODELOS, CONTADOR, BASE COMPARTIDA Y TAGS AVATAR ACTIVOS'
