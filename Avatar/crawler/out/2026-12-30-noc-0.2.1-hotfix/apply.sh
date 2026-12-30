#!/usr/bin/env bash
set -euo pipefail
test "$(id -u)" = 0 || { echo 'Ejecutar con sudo'; exit 1; }
src=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
base=/opt/fox-ask-jeeves/0.2.0
conf=/etc/nginx/conf.d/fox.ask-jeeves.pro.conf
timer=fox-ask-jeeves-tick.timer
service=fox-ask-jeeves-tick.service
api=fox-ask-jeeves-api.service
(cd "$src" && sha256sum -c PATCH.sha256)
(cd "$base" && sha256sum -c "$src/base.sha256")
cmp -s "$conf" "$base/deploy/nginx-production.conf.example" || { echo 'El vhost no coincide exactamente con la edición instalada; no se modifica'; exit 1; }
test ! -e "$base/fox_crawler/live_views.py"
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
cp -a "$base"/{fox_crawler,data,dist,tests,simulate.py,cobertura.py} "$stage/"
install -m644 "$src/"{api.py,observatory.py,live_views.py} "$stage/fox_crawler/"
install -m644 "$src/test_live_www.py" "$stage/tests/"
(cd "$stage" && PYTHONDONTWRITEBYTECODE=1 "$base/.venv/bin/python" simulate.py)
backup="/var/backups/fox-noc/0.2.0-$(date +%Y%m%d-%H%M%S)"
install -d -m700 "$backup"
cp -a "$base/fox_crawler/"{api.py,observatory.py} "$backup/"
cp -a "$conf" "$backup/nginx.conf"
was_active=0
if systemctl is-active --quiet "$timer"; then was_active=1; fi
systemctl stop "$timer"
state=$(systemctl show "$service" -p ActiveState --value)
if [[ "$state" != inactive && "$state" != failed ]]; then
  ((was_active==0)) || systemctl start "$timer"
  echo 'Hay una consulta en curso; espera a que termine y repite.'
  exit 1
fi
rollback() {
  rc=$?
  trap - EXIT
  if ((rc!=0)); then
    echo "Error: restaurando 0.2.0 desde $backup"
    cp -a "$backup/"{api.py,observatory.py} "$base/fox_crawler/"
    rm -f "$base/fox_crawler/live_views.py"
    cp -a "$backup/nginx.conf" "$conf"
    fox-noc init >/dev/null || true
    systemctl restart "$api" || true
    nginx -t && systemctl reload nginx || true
  fi
  ((was_active==0)) || systemctl start "$timer"
  rm -rf "$stage"
  exit "$rc"
}
trap rollback EXIT
install -m644 "$src/"{api.py,observatory.py,live_views.py} "$base/fox_crawler/"
restorecon -v "$base/fox_crawler/"{api.py,observatory.py,live_views.py}
# Only regenerate from SQLite; never requests the feed in this operation.
fox-noc init >/dev/null
systemctl restart "$api"
for i in {1..10}; do
  if curl -fsS http://127.0.0.1:8790/health >/dev/null 2>&1; then break; fi
  sleep 1
done
curl -fsS http://127.0.0.1:8790/health | python3 -c 'import json,sys; d=json.load(sys.stdin); assert d["version"]=="0.2.1"; print("API 0.2.1 OK")'
install -m644 "$src/nginx.conf" "$conf"
nginx -t
systemctl reload nginx
for path in /observatorio.json /informe.json /index.html /informe.html /tags.html /crawler.html; do
  curl -4fsS --resolve fox.ask-jeeves.pro:443:127.0.0.1 "https://fox.ask-jeeves.pro$path" -o /dev/null
done
test "$(curl -4sS --resolve fox.ask-jeeves.pro:443:127.0.0.1 -o /dev/null -w '%{http_code}' https://fox.ask-jeeves.pro/api/v1/status)" = 404
curl -4fsS --resolve fox.ask-jeeves.pro:443:127.0.0.1 https://fox.ask-jeeves.pro/observatorio.json | python3 -c 'import sys,json; d=json.load(sys.stdin); print("Referencias públicas:",d["totalDistinct"],"Etiquetas:",d["tagCounts"])'
echo "FOX 0.2.1 ACTIVO · estado y configuración conservados · copia $backup"
