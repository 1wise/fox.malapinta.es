#!/usr/bin/env bash
set -euo pipefail
test "$(id -u)" = 0
src=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
base=/opt/fox-ask-jeeves/0.2.0
config=/etc/fox-ask-jeeves/config.json
api=fox-ask-jeeves-api.service
timer=fox-ask-jeeves-tick.timer
tick=fox-ask-jeeves-tick.service
models=fox-noc-models.service
files=(worker.py api.py observatory.py rag.py tag_engine.py guild_bridge.py documents.py live_views.py)
data=()
tests=(test_sources.py)
(cd "$src" && sha256sum -c MANIFEST.sha256)
(cd "$base" && sha256sum -c "$src/base.sha256")
test ! -e "$base/tests/test_enrichment.py"
test ! -e "$base/fox_crawler/enrichment.py"
systemctl is-active --quiet "$timer"
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
cp -a "$base"/{fox_crawler,data,dist,tests,simulate.py,cobertura.py,library_import.py,fox_rag.py,model_web.py} "$stage/"
for f in "${files[@]}" enrichment.py; do install -m644 "$src/$f" "$stage/fox_crawler/$f"; done
python3 "$src/patch_details.py" "$stage/fox_crawler/details.py"
for f in "${data[@]}"; do install -m644 "$src/$f" "$stage/data/$f"; done
for f in "${tests[@]}" test_enrichment.py; do install -m644 "$src/$f" "$stage/tests/$f"; done
(cd "$stage" && PYTHONDONTWRITEBYTECODE=1 "$base/.venv/bin/python" -m unittest discover -s tests -q)
python3 - "$config" <<'PY'
import json,sys
d=json.load(open(sys.argv[1]));assert 'nvd-cve' in d['enabledSources'], 'Primero debe estar instalado NVD general 0.2.13'
PY
backup=/var/backups/fox-noc/enrichment-$(date +%Y%m%d-%H%M%S)
install -d -m700 "$backup"/{fox_crawler,data,tests}
for f in "${files[@]}" details.py; do cp -a "$base/fox_crawler/$f" "$backup/fox_crawler/"; done
for f in "${data[@]}"; do cp -a "$base/data/$f" "$backup/data/"; done
for f in "${tests[@]}"; do if [[ -e "$base/tests/$f" ]]; then cp -a "$base/tests/$f" "$backup/tests/"; fi; done
models_active=0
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
    for f in "${files[@]}" details.py; do cp -a "$backup/fox_crawler/$f" "$base/fox_crawler/$f"; done
    for f in "${tests[@]}"; do cp -a "$backup/tests/$f" "$base/tests/$f"; done
    rm -f "$base/fox_crawler/enrichment.py"
    rm -f "$base/tests/test_enrichment.py"
    restorecon "$config" "$base/fox_crawler/"*.py "$base/data/"*.json || true
    regen || true
    restart_services || true
 fi
 systemctl start "$timer" || true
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
for f in "${files[@]}" enrichment.py; do install -m644 "$src/$f" "$base/fox_crawler/$f"; done
install -m644 "$stage/fox_crawler/details.py" "$base/fox_crawler/details.py"
for f in "${data[@]}"; do install -m644 "$src/$f" "$base/data/$f"; done
for f in "${tests[@]}" test_enrichment.py; do install -m644 "$src/$f" "$base/tests/$f"; done
restorecon "$config" "$base/fox_crawler/"*.py "$base/data/"*.json "$base/tests/"*.py
regen
restart_services
for i in {1..15}; do
 if curl -fsS --max-time 3 http://127.0.0.1:8790/health >"$stage/health.json" 2>/dev/null; then break; fi
 sleep 1
done
python3 -c 'import json,sys;assert json.load(open(sys.argv[1]))["version"]=="0.2.15"' "$stage/health.json"
for host in fox.ask-jeeves.pro fox.malapinta.es; do
 prefix=""; [[ $host == fox.malapinta.es ]] && prefix=noc-
 curl -4fsS --max-time 45 --resolve "$host:443:127.0.0.1" "https://$host/${prefix}observatorio.json" -o "$stage/$host.json"
done
python3 - "$stage" <<'PY'
import json,sys
from pathlib import Path
p=Path(sys.argv[1]);a=json.loads((p/'fox.ask-jeeves.pro.json').read_text());b=json.loads((p/'fox.malapinta.es.json').read_text())
assert a==b and 'nvd-cve' in a['enabledSourceIds']
assert a['totalDistinct']==a['publicCount'] and a['publicLimit'] is None
assert len(a['entries'])<=30 and 'structuredEnrichedCount' in a and 'structuredStatus' in a
print('Misma instantánea · Canales:',len(a['enabledSourceIds']),'· Consultables:',a['publicCount'],'· Páginas:',a['pages'])
print('CISA:',a['sourceCounts'].get('us-cisa',0),'Intel:',a['sourceCounts'].get('intel-security',0))
PY
for host in fox.ask-jeeves.pro fox.malapinta.es; do
 prefix=""; [[ $host == fox.malapinta.es ]] && prefix=noc-
 curl -4fsS --max-time 30 --resolve "$host:443:127.0.0.1" "https://$host/${prefix}observatorio.html?source=nvd-cve" -o "$stage/$host.html"
 grep -q 'Estado NVD:' "$stage/$host.html"
 grep -q 'Última modificación:' "$stage/$host.html"
done
systemctl start "$timer"
echo "FOX 0.2.15 · ENRIQUECIMIENTO POR PROVEEDOR, SIN TECHO GLOBAL · copia $backup"
