#!/usr/bin/env bash
set -euo pipefail
test "$(id -u)" = 0
src=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
base=/opt/fox-ask-jeeves/0.2.0
api=fox-ask-jeeves-api.service
timer=fox-ask-jeeves-tick.timer
tick=fox-ask-jeeves-tick.service
config=/etc/fox-ask-jeeves/config.json
files=(worker.py api.py observatory.py rag.py tag_engine.py live_views.py guild_bridge.py)
(cd "$src" && sha256sum -c MANIFEST.sha256)
(cd "$base" && sha256sum -c "$src/base.sha256")
systemctl is-active --quiet "$timer"
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
cp -a "$base"/{fox_crawler,data,dist,tests,simulate.py,cobertura.py,library_import.py,fox_rag.py,model_web.py} "$stage/"
for f in "${files[@]}"; do install -m644 "$src/$f" "$stage/fox_crawler/$f"; done
install -m644 "$src/"{rag-tags-v1.3.json,permisos-canales.json} "$stage/data/"
install -m644 "$src/"{test_worker.py,test_sources.py,test_vendors.py} "$stage/tests/"
(cd "$stage" && PYTHONDONTWRITEBYTECODE=1 "$base/.venv/bin/python" -m unittest discover -s tests -q)
# Fail before any write if the pilot state differs from tested configuration.
python3 - "$config" <<'PY'
import json,sys
d=json.load(open(sys.argv[1]));assert set(d['enabledSources'])=={'fr-cert-avis','fr-cert-recommandations','eu-cert-security-advisories','eu-cert-security-guidance','eu-cert-threat-intelligence','us-cisa'},'Configuración distinta del piloto activo'
PY
backup=/var/backups/fox-noc/sources-$(date +%Y%m%d-%H%M%S)
install -d -m700 "$backup"
for f in "${files[@]}"; do cp -a "$base/fox_crawler/$f" "$backup/"; done
cp -a "$base/data/"{rag-tags-v1.3.json,permisos-canales.json} "$backup/"
cp -a "$base/tests/"{test_worker.py,test_sources.py} "$backup/" 
cp -a "$config" "$backup/config.json"
regen(){
 (cd "$base" && runuser -u fox-crawler -- env PYTHONDONTWRITEBYTECODE=1 "$base/.venv/bin/python" -m fox_crawler.worker init >/dev/null)
}
changed=0
rollback(){
 rc=$?
 trap - EXIT
 if ((rc && changed)); then
    for f in "${files[@]}"; do cp -a "$backup/$f" "$base/fox_crawler/"; done
    cp -a "$backup/"{rag-tags-v1.3.json,permisos-canales.json} "$base/data/"
    cp -a "$backup/"{test_worker.py,test_sources.py} "$base/tests/"
    cp -a "$backup/config.json" "$config"
    rm -f "$base/tests/test_vendors.py"
    restorecon "$config" "$base/fox_crawler/"*.py "$base/data/"{rag-tags-v1.3.json,permisos-canales.json} || true
    regen || true
    systemctl restart "$api" fox-noc-models.service || true
 fi
 systemctl start "$timer" || true
 rm -rf "$stage"
 exit "$rc"
}
trap rollback EXIT
systemctl stop "$timer"
# Avoid interrupting a current request.
for i in {1..100}; do
    if [[ $(systemctl show -p ActiveState --value "$tick") =~ ^(inactive|failed)$ ]]; then break; fi
    sleep 1
done
[[ $(systemctl show -p ActiveState --value "$tick") =~ ^(inactive|failed)$ ]]
changed=1
for f in "${files[@]}"; do install -m644 "$src/$f" "$base/fox_crawler/$f"; done
install -m644 "$src/"{rag-tags-v1.3.json,permisos-canales.json} "$base/data/"
install -m644 "$src/"{test_worker.py,test_sources.py,test_vendors.py} "$base/tests/"
python3 - "$config" <<'PY'
import json,os,sys,tempfile
from pathlib import Path
p=Path(sys.argv[1]);d=json.loads(p.read_text());s=p.stat()
d['enabledSources']+=['eff','letsencrypt','intel-security','amd-security','arm-security','oracle-security-alerts','mongodb-security-bulletins','redhat-nvd']
with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',dir=p.parent,delete=False) as f:
    json.dump(d,f,ensure_ascii=False,indent=2);f.write('\n');tmp=f.name
os.chown(tmp,s.st_uid,s.st_gid);os.chmod(tmp,s.st_mode&0o777);os.replace(tmp,p)
PY
restorecon "$config" "$base/fox_crawler/"*.py "$base/data/"{rag-tags-v1.3.json,permisos-canales.json} "$base/tests/"{test_worker.py,test_sources.py,test_vendors.py}
regen
systemctl restart "$api" fox-noc-models.service
for i in {1..15}; do
 if curl -fsS --max-time 3 http://127.0.0.1:8790/health >"$stage/health.json" 2>/dev/null; then break; fi
 sleep 1
done
python3 -c 'import json,sys;assert json.load(open(sys.argv[1]))["version"]=="0.2.9"' "$stage/health.json"
for host in fox.ask-jeeves.pro fox.malapinta.es; do
 prefix=""; [[ $host == fox.malapinta.es ]] && prefix=noc-
 curl -4fsS --max-time 25 --resolve "$host:443:127.0.0.1" "https://$host/${prefix}observatorio.json" -o "$stage/$host.json"
done
python3 - "$stage" <<'PY'
import json,sys
from pathlib import Path
p=Path(sys.argv[1]);a=json.loads((p/'fox.ask-jeeves.pro.json').read_text());b=json.loads((p/'fox.malapinta.es.json').read_text())
assert a==b and len(a['enabledSourceIds'])==14
print('Canales activos:',', '.join(a['enabledSourceIds']),'· Referencias existentes:',a['totalDistinct'])
PY
systemctl start "$timer"
systemctl is-active --quiet "$timer"
echo "FOX 0.2.9 · CATORCE CANALES HABILITADOS · primera consulta según turno · copia $backup"
