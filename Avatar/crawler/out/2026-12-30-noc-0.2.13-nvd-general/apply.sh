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
files=(worker.py api.py observatory.py live_views.py rag.py tag_engine.py library.py)
data=(permisos-canales.json rag-tags-v1.3.json)
tests=(test_round.py test_vendors.py test_library.py)
(cd "$src" && sha256sum -c MANIFEST.sha256)
(cd "$base" && sha256sum -c "$src/base.sha256")
# Older production bundles did not install this optional historical test.
if [[ -e "$base/tests/test_library.py" ]]; then
 (cd "$base" && printf '%s\n' '0639657478488bce71b9a5da291543d9354e327c7cd7ac1639b6cb7eaf7af508  tests/test_library.py' | sha256sum -c -)
fi
test ! -e "$base/tests/test_nvd_general.py"
systemctl is-active --quiet "$timer"
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
cp -a "$base"/{fox_crawler,data,dist,tests,simulate.py,cobertura.py,library_import.py,fox_rag.py,model_web.py} "$stage/"
for f in "${files[@]}"; do install -m644 "$src/$f" "$stage/fox_crawler/$f"; done
for f in "${data[@]}"; do install -m644 "$src/$f" "$stage/data/$f"; done
for f in "${tests[@]}" test_nvd_general.py; do install -m644 "$src/$f" "$stage/tests/$f"; done
(cd "$stage" && PYTHONDONTWRITEBYTECODE=1 "$base/.venv/bin/python" -m unittest discover -s tests -q)
python3 - "$config" <<'PY'
import json,sys
d=json.load(open(sys.argv[1]))
assert len(d['enabledSources'])==19 and set(d['enabledSources'])=={'fr-cert-avis','fr-cert-recommandations','eu-cert-security-advisories','eu-cert-security-guidance','eu-cert-threat-intelligence','us-cisa','eff','letsencrypt','intel-security','amd-security','arm-security','oracle-security-alerts','mongodb-security-bulletins','redhat-nvd','debian-dsa','debian-dla','fedora-security','alpine-main','alpine-community'},'Configuración distinta de la versión activa verificada.'
PY
backup=/var/backups/fox-noc/nvd-general-$(date +%Y%m%d-%H%M%S)
install -d -m700 "$backup"/{fox_crawler,data,tests}
for f in "${files[@]}"; do cp -a "$base/fox_crawler/$f" "$backup/fox_crawler/"; done
for f in "${data[@]}"; do cp -a "$base/data/$f" "$backup/data/"; done
for f in "${tests[@]}"; do if [[ -e "$base/tests/$f" ]]; then cp -a "$base/tests/$f" "$backup/tests/"; fi; done
cp -a "$config" "$backup/config.json"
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
    cp -a "$backup/fox_crawler/." "$base/fox_crawler/"
    cp -a "$backup/data/." "$base/data/"
    cp -a "$backup/tests/." "$base/tests/"
    cp -a "$backup/config.json" "$config"
    rm -f "$base/tests/test_nvd_general.py"
    if [[ ! -e "$backup/tests/test_library.py" ]]; then rm -f "$base/tests/test_library.py"; fi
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
for f in "${files[@]}"; do install -m644 "$src/$f" "$base/fox_crawler/$f"; done
for f in "${data[@]}"; do install -m644 "$src/$f" "$base/data/$f"; done
for f in "${tests[@]}" test_nvd_general.py; do install -m644 "$src/$f" "$base/tests/$f"; done
python3 - "$config" <<'PY'
import json,os,sys,tempfile
from pathlib import Path
p=Path(sys.argv[1]);d=json.loads(p.read_text());s=p.stat()
d['enabledSources']+=['nvd-cve']
with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',dir=p.parent,delete=False) as f:
    json.dump(d,f,ensure_ascii=False,indent=2);f.write('\n');tmp=f.name
os.chown(tmp,s.st_uid,s.st_gid);os.chmod(tmp,s.st_mode&0o777);os.replace(tmp,p)
PY
restorecon "$config" "$base/fox_crawler/"*.py "$base/data/"*.json "$base/tests/"*.py
regen
restart_services
for i in {1..15}; do
 if curl -fsS --max-time 3 http://127.0.0.1:8790/health >"$stage/health.json" 2>/dev/null; then break; fi
 sleep 1
done
python3 -c 'import json,sys;assert json.load(open(sys.argv[1]))["version"]=="0.2.13"' "$stage/health.json"
for host in fox.ask-jeeves.pro fox.malapinta.es; do
 prefix=""; [[ $host == fox.malapinta.es ]] && prefix=noc-
 curl -4fsS --max-time 45 --resolve "$host:443:127.0.0.1" "https://$host/${prefix}observatorio.json" -o "$stage/$host.json"
done
python3 - "$stage" <<'PY'
import json,sys
from pathlib import Path
p=Path(sys.argv[1]);a=json.loads((p/'fox.ask-jeeves.pro.json').read_text());b=json.loads((p/'fox.malapinta.es.json').read_text())
assert a==b and len(a['enabledSourceIds'])==20 and 'nvd-cve' in a['enabledSourceIds']
assert a['totalDistinct']==a['publicCount'] and a['publicLimit'] is None
assert len(a['entries'])<=30
print('Misma instantánea · Canales:',len(a['enabledSourceIds']),'· Consultables:',a['publicCount'],'· Páginas:',a['pages'])
print('CISA:',a['sourceCounts'].get('us-cisa',0),'Intel:',a['sourceCounts'].get('intel-security',0))
PY
systemctl start "$timer"
systemctl start --no-block "$tick"
echo "FOX 0.2.13 · NVD GENERAL Y ADAPTADOR SECDB REVISADO · copia $backup"
