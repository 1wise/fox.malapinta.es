#!/usr/bin/env bash
set -euo pipefail
test "$(id -u)" = 0
src=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
base=/opt/fox-ask-jeeves/0.2.0
api=fox-ask-jeeves-api.service
timer=fox-ask-jeeves-tick.timer
tick=fox-ask-jeeves-tick.service
models=fox-noc-models.service
files=(api.py observatory.py tag_engine.py)
(cd "$src" && sha256sum -c MANIFEST.sha256)
version=$(curl -fsS --max-time 15 http://127.0.0.1:8790/health | python3 -c 'import json,sys;print(json.load(sys.stdin)["version"])')
if [[ "$version" == "0.2.18" ]]; then echo 'FOX 0.2.18 ya activa'; exit 0; fi
[[ "$version" == "0.2.17" ]]
(cd "$base" && sha256sum -c "$src/base.sha256")
test ! -e "$base/tests/test_performance.py"
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
cp -a "$base"/{fox_crawler,data,dist,tests,simulate.py,cobertura.py,library_import.py,fox_rag.py,model_web.py} "$stage/"
for f in "${files[@]}"; do install -m644 "$src/$f" "$stage/fox_crawler/$f"; done
install -m644 "$src/test_performance.py" "$stage/tests/test_performance.py"
(cd "$stage" && PYTHONDONTWRITEBYTECODE=1 "$base/.venv/bin/python" -m unittest discover -s tests -q)
backup=/var/backups/fox-noc/performance-$(date +%Y%m%d-%H%M%S)
install -d -m700 "$backup"
for f in "${files[@]}"; do cp -a "$base/fox_crawler/$f" "$backup/"; done
timer_active=0; models_active=0
if systemctl is-active --quiet "$timer"; then timer_active=1; fi
if systemctl is-active --quiet "$models"; then models_active=1; fi
regen(){
 (cd "$base" && runuser -u fox-crawler -- env PYTHONDONTWRITEBYTECODE=1 "$base/.venv/bin/python" -m fox_crawler.worker init >/dev/null)
}
restart_services(){
 systemctl restart "$api"
 if ((models_active)); then systemctl restart "$models"; fi
}
changed=0
rollback(){
 rc=$?
 trap - EXIT
 if ((rc && changed)); then
   for f in "${files[@]}"; do cp -a "$backup/$f" "$base/fox_crawler/$f"; done
   rm -f "$base/tests/test_performance.py"
   restorecon "$base/fox_crawler/"*.py || true
   regen || true
   restart_services || true
 fi
 if ((timer_active)); then systemctl start "$timer" || true; fi
 rm -rf "$stage"
 exit "$rc"
}
trap rollback EXIT
systemctl stop "$timer"
for i in {1..310}; do
 if [[ $(systemctl show -p ActiveState --value "$tick") =~ ^(inactive|failed)$ ]]; then break; fi
 sleep 1
done
[[ $(systemctl show -p ActiveState --value "$tick") =~ ^(inactive|failed)$ ]]
changed=1
for f in "${files[@]}"; do install -m644 "$src/$f" "$base/fox_crawler/$f"; done
install -m644 "$src/test_performance.py" "$base/tests/test_performance.py"
restorecon "$base/fox_crawler/"*.py "$base/tests/test_performance.py"
regen
restart_services
for i in {1..20}; do
 if curl -fsS --max-time 3 http://127.0.0.1:8790/health >"$stage/health.json" 2>/dev/null; then break; fi
 sleep 1
done
python3 -c 'import json,sys;assert json.load(open(sys.argv[1]))["version"]=="0.2.18"' "$stage/health.json"
for host in fox.ask-jeeves.pro fox.malapinta.es; do
 prefix=""; [[ $host == fox.malapinta.es ]] && prefix=noc-
 curl -4fsS --max-time 20 --resolve "$host:443:127.0.0.1" "https://$host/${prefix}observatorio.json" -o "$stage/$host.json" -w "$host JSON HTTP %{http_code} %{time_total}s\n"
 curl -4fsS --max-time 20 --resolve "$host:443:127.0.0.1" "https://$host/${prefix}observatorio.html?source=openeuler-osv" -o "$stage/$host.html" -w "$host HTML HTTP %{http_code} %{time_total}s\n"
done
python3 - "$stage" <<'PY'
import json,sys
from pathlib import Path
p=Path(sys.argv[1]);a=json.loads((p/'fox.ask-jeeves.pro.json').read_text());b=json.loads((p/'fox.malapinta.es.json').read_text())
assert a==b and len(a['tagConfigurationSha256'])==64
assert a['totalDistinct']==a['publicCount'] and a['publicLimit'] is None
assert a['totalEnrichedCount']+a['pendingEnrichmentCount']==a['totalDistinct']
print('Misma instantánea ·',a['totalDistinct'],'fichas ·',a['totalEnrichedCount'],'enriquecidas')
PY
echo "FOX 0.2.18 · ETIQUETAS PRECALCULADAS · copia $backup"
