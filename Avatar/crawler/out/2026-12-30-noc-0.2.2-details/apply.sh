#!/usr/bin/env bash
set -euo pipefail
test "$(id -u)" = 0 || { echo 'Ejecutar con sudo'; exit 1; }
src=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
base=/opt/fox-ask-jeeves/0.2.0
timer=fox-ask-jeeves-tick.timer
service=fox-ask-jeeves-tick.service
api=fox-ask-jeeves-api.service
files=(api.py worker.py observatory.py live_views.py details.py)
(cd "$src" && sha256sum -c PATCH.sha256)
(cd "$base" && sha256sum -c "$src/base.sha256")
test ! -e "$base/fox_crawler/details.py"
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
cp -a "$base"/{fox_crawler,data,dist,tests,simulate.py,cobertura.py} "$stage/"
for f in "${files[@]}"; do install -m644 "$src/$f" "$stage/fox_crawler/$f"; done
install -m644 "$src/"{test_live_www.py,test_details.py} "$stage/tests/"
(cd "$stage" && PYTHONDONTWRITEBYTECODE=1 "$base/.venv/bin/python" simulate.py)
backup="/var/backups/fox-noc/0.2.1-$(date +%Y%m%d-%H%M%S)"
install -d -m700 "$backup"
cp -a "$base/fox_crawler/"{api.py,worker.py,observatory.py,live_views.py} "$backup/"
was_active=0
if systemctl is-active --quiet "$timer"; then was_active=1; fi
systemctl stop "$timer"
state=$(systemctl show "$service" -p ActiveState --value)
if [[ "$state" != inactive && "$state" != failed ]]; then
  ((was_active==0)) || systemctl start "$timer"
  echo 'Consulta en curso; espera y repite.'
  exit 1
fi
rollback() {
  rc=$?
  trap - EXIT
  if ((rc!=0)); then
    echo "Restaurando código anterior desde $backup"
    cp -a "$backup/"{api.py,worker.py,observatory.py,live_views.py} "$base/fox_crawler/"
    rm -f "$base/fox_crawler/details.py"
    fox-noc init >/dev/null || true
    systemctl restart "$api" || true
  fi
  ((was_active==0)) || systemctl start "$timer"
  rm -rf "$stage"
  exit "$rc"
}
trap rollback EXIT
for f in "${files[@]}"; do install -m644 "$src/$f" "$base/fox_crawler/$f"; restorecon -v "$base/fox_crawler/$f"; done
fox-noc init >/dev/null
systemctl restart "$api"
for i in {1..10}; do
  if curl -fsS http://127.0.0.1:8790/health >/dev/null 2>&1; then break; fi
  sleep 1
done
curl -fsS http://127.0.0.1:8790/health | python3 -c 'import json,sys; d=json.load(sys.stdin); assert d["version"]=="0.2.2"; print("API 0.2.2 OK")'
curl -4fsS --resolve fox.ask-jeeves.pro:443:127.0.0.1 https://fox.ask-jeeves.pro/observatorio.json | python3 -c 'import json,sys; d=json.load(sys.stdin); print("Referencias",d["totalDistinct"],"Enriquecidas",d["enrichedCount"],"Canales",d["enabledSourceIds"])'
echo "FOX 0.2.2 ACTIVO · instantánea regenerada sin consulta externa · próximo turno del timer enriquecerá un aviso si procede."
