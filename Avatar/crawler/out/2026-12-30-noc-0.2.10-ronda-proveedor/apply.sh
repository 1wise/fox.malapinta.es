#!/usr/bin/env bash
set -euo pipefail
test "$(id -u)" = 0
src=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
base=/opt/fox-ask-jeeves/0.2.0
api=fox-ask-jeeves-api.service
timer=fox-ask-jeeves-tick.timer
tick=fox-ask-jeeves-tick.service
drop=/etc/systemd/system/fox-ask-jeeves-tick.service.d/90-provider-round.conf
files=(worker.py api.py observatory.py live_views.py)
tests=(test_worker.py test_sources.py test_vendors.py test_details.py test_round.py)
(cd "$src" && sha256sum -c MANIFEST.sha256)
(cd "$base" && sha256sum -c "$src/base.sha256")
test ! -e "$drop"
systemctl is-active --quiet "$timer"
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
cp -a "$base"/{fox_crawler,data,dist,tests,simulate.py,cobertura.py,library_import.py,fox_rag.py,model_web.py} "$stage/"
for f in "${files[@]}"; do install -m644 "$src/$f" "$stage/fox_crawler/$f"; done
python3 "$src/patch_details.py" "$stage/fox_crawler/details.py"
for f in "${tests[@]}"; do install -m644 "$src/$f" "$stage/tests/$f"; done
(cd "$stage" && PYTHONDONTWRITEBYTECODE=1 "$base/.venv/bin/python" -m unittest discover -s tests -q)
backup=/var/backups/fox-noc/provider-round-$(date +%Y%m%d-%H%M%S)
install -d -m700 "$backup/tests"
for f in "${files[@]}" details.py; do cp -a "$base/fox_crawler/$f" "$backup/"; done
for f in "${tests[@]}"; do if [[ -f "$base/tests/$f" ]]; then cp -a "$base/tests/$f" "$backup/tests/"; fi; done
regen(){
 (cd "$base" && runuser -u fox-crawler -- env PYTHONDONTWRITEBYTECODE=1 "$base/.venv/bin/python" -m fox_crawler.worker init >/dev/null)
}
changed=0
rollback(){
 rc=$?
 trap - EXIT
 if ((rc && changed)); then
    for f in "${files[@]}" details.py; do cp -a "$backup/$f" "$base/fox_crawler/"; done
    for f in "${tests[@]}"; do if [[ -f "$backup/tests/$f" ]]; then cp -a "$backup/tests/$f" "$base/tests/"; else rm -f "$base/tests/$f"; fi; done
    rm -f "$drop"
    systemctl daemon-reload
    restorecon "$base/fox_crawler/"*.py || true
    regen || true
    systemctl restart "$api" || true
 fi
 systemctl start "$timer" || true
 rm -rf "$stage"
 exit "$rc"
}
trap rollback EXIT
systemctl stop "$timer"
# Complete an existing slot rather than interrupt it.
for i in {1..100}; do
    if [[ $(systemctl show -p ActiveState --value "$tick") =~ ^(inactive|failed)$ ]]; then break; fi
    sleep 1
done
[[ $(systemctl show -p ActiveState --value "$tick") =~ ^(inactive|failed)$ ]]
changed=1
for f in "${files[@]}" details.py; do install -m644 "$stage/fox_crawler/$f" "$base/fox_crawler/$f"; done
for f in "${tests[@]}"; do install -m644 "$src/$f" "$base/tests/$f"; done
install -d -m755 "$(dirname "$drop")"
printf '[Service]\nTimeoutStartSec=300\n' >"$drop"
chmod 644 "$drop"
restorecon "$base/fox_crawler/"*.py "$base/tests/"*.py "$(dirname "$drop")" "$drop"
systemctl daemon-reload
regen
systemctl restart "$api"
for i in {1..15}; do
 if curl -fsS --max-time 3 http://127.0.0.1:8790/health >"$stage/health.json" 2>/dev/null; then break; fi
 sleep 1
done
python3 -c 'import json,sys;assert json.load(open(sys.argv[1]))["version"]=="0.2.10"' "$stage/health.json"
curl -4fsS --max-time 15 --resolve fox.ask-jeeves.pro:443:127.0.0.1 https://fox.ask-jeeves.pro/observatorio.json >"$stage/public.json"
python3 - "$stage/public.json" <<'PY'
import json,sys
d=json.load(open(sys.argv[1]));assert len(d['enabledSourceIds'])==14
assert all('provider' in x for x in d['channelStatus'])
print('Canales:',len(d['enabledSourceIds']),'· proveedores:',len({x['provider'] for x in d['channelStatus']}),'· referencias:',d['totalDistinct'])
PY
systemctl start "$timer"
systemctl start --no-block "$tick"
echo "FOX 0.2.10 · RONDA POR PROVEEDOR ENCOLADA · copia $backup"
