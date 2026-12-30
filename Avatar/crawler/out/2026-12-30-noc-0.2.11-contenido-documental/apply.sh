#!/usr/bin/env bash
set -euo pipefail
test "$(id -u)" = 0
src=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
base=/opt/fox-ask-jeeves/0.2.0
api=fox-ask-jeeves-api.service
timer=fox-ask-jeeves-tick.timer
tick=fox-ask-jeeves-tick.service
files=(worker.py api.py observatory.py live_views.py rag.py guild_bridge.py tag_engine.py)
(cd "$src" && sha256sum -c MANIFEST.sha256)
(cd "$base" && sha256sum -c "$src/base.sha256")
test ! -e "$base/fox_crawler/documents.py"
systemctl is-active --quiet "$timer"
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
cp -a "$base"/{fox_crawler,data,dist,tests,simulate.py,cobertura.py,library_import.py,fox_rag.py,model_web.py} "$stage/"
for f in "${files[@]}" documents.py; do install -m644 "$src/$f" "$stage/fox_crawler/$f"; done
install -m644 "$src/test_documents.py" "$stage/tests/"
(cd "$stage" && PYTHONDONTWRITEBYTECODE=1 "$base/.venv/bin/python" -m unittest discover -s tests -q)
backup=/var/backups/fox-noc/doc-content-$(date +%Y%m%d-%H%M%S)
install -d -m700 "$backup"
for f in "${files[@]}"; do cp -a "$base/fox_crawler/$f" "$backup/"; done
regen(){
 (cd "$base" && runuser -u fox-crawler -- env PYTHONDONTWRITEBYTECODE=1 "$base/.venv/bin/python" -m fox_crawler.worker init >/dev/null)
}
changed=0
rollback(){
 rc=$?
 trap - EXIT
 if ((rc && changed)); then
    for f in "${files[@]}"; do cp -a "$backup/$f" "$base/fox_crawler/"; done
    rm -f "$base/fox_crawler/documents.py" "$base/tests/test_documents.py"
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
for i in {1..310}; do
    if [[ $(systemctl show -p ActiveState --value "$tick") =~ ^(inactive|failed)$ ]]; then break; fi
    sleep 1
done
[[ $(systemctl show -p ActiveState --value "$tick") =~ ^(inactive|failed)$ ]]
changed=1
for f in "${files[@]}" documents.py; do install -m644 "$src/$f" "$base/fox_crawler/$f"; done
install -m644 "$src/test_documents.py" "$base/tests/"
restorecon "$base/fox_crawler/"*.py "$base/tests/test_documents.py"
regen
systemctl restart "$api"
for i in {1..15}; do
 if curl -fsS --max-time 3 http://127.0.0.1:8790/health >"$stage/health.json" 2>/dev/null; then break; fi
 sleep 1
done
python3 -c 'import json,sys;assert json.load(open(sys.argv[1]))["version"]=="0.2.11"' "$stage/health.json"
curl -4fsS --max-time 20 --resolve fox.ask-jeeves.pro:443:127.0.0.1 https://fox.ask-jeeves.pro/observatorio.json >"$stage/public.json"
python3 - "$stage/public.json" <<'PY'
import json,sys
d=json.load(open(sys.argv[1]));assert 'documentCount' in d
print('Referencias:',d['totalDistinct'],'· fichas API:',d['enrichedCount'],'· contenido documental:',d['documentCount'])
PY
systemctl start "$timer"
systemctl start --no-block "$tick"
echo "FOX 0.2.11 · ENRIQUECIMIENTO DOCUMENTAL ACTIVO · copia $backup"
