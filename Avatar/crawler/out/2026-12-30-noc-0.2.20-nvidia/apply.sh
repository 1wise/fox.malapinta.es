#!/usr/bin/env bash
set -euo pipefail
[[ $(id -u) == 0 ]]
src=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
base=/opt/fox-ask-jeeves/0.2.0
config=/etc/fox-ask-jeeves/config.json
api=fox-ask-jeeves-api.service
timer=fox-ask-jeeves-tick.timer
tick=fox-ask-jeeves-tick.service
exporttimer=fox-git-export.timer
exportsvc=fox-git-export.service
models=fox-noc-models.service
files=(worker.py observatory.py tag_engine.py rag.py guild_bridge.py api.py library.py git_feed.py live_views.py)
tests=(test_round.py test_vendors.py)
data=(data/international.json data/permisos-canales.json data/rag-tags-v1.3.json dist/biblioteca.json)
(cd "$src" && sha256sum -c MANIFEST.sha256)
version=$(curl -fsS --max-time 10 http://127.0.0.1:8790/health | python3 -c 'import sys,json;print(json.load(sys.stdin)["version"])')
if [[ "$version" == 0.2.20 ]]; then echo 'FOX 0.2.20 ya instalada';exit 0;fi
[[ "$version" == 0.2.19 ]]
(cd "$base" && sha256sum -c "$src/base.sha256")
[[ ! -e "$base/fox_crawler/nvidia.py" && ! -e "$base/tests/test_nvidia.py" ]]
stage=$(mktemp -d);trap 'rm -rf "$stage"' EXIT
cp -a "$base"/{fox_crawler,data,dist,tests,simulate.py,cobertura.py,library_import.py,fox_rag.py,model_web.py} "$stage/"
cp -a "$config" "$stage/config.json"
(cd "$base" && sha256sum "${data[@]}") >"$stage/catalog-before.sha256"
sha256sum "$config" >"$stage/config-before.sha256"
for f in "${files[@]}" nvidia.py; do install -m644 "$src/$f" "$stage/fox_crawler/$f"; done
for f in "${tests[@]}" test_nvidia.py; do install -m644 "$src/$f" "$stage/tests/$f"; done
python3 "$src/configure.py" "$stage" "$stage/config.json"
(cd "$stage" && PYTHONDONTWRITEBYTECODE=1 "$base/.venv/bin/python" -m unittest discover -s tests -q)
(cd "$base" && sha256sum -c "$stage/catalog-before.sha256")
sha256sum -c "$stage/config-before.sha256"
backup=$(mktemp -d /var/backups/fox-noc/nvidia-XXXXXX)
chmod 700 "$backup"
for rel in "${data[@]}"; do mkdir -p "$backup/$(dirname "$rel")";cp -a "$base/$rel" "$backup/$rel";done
mkdir -p "$backup"/{fox_crawler,tests}
for f in "${files[@]}"; do cp -a "$base/fox_crawler/$f" "$backup/fox_crawler/";done
for f in "${tests[@]}"; do cp -a "$base/tests/$f" "$backup/tests/";done
cp -a "$config" "$backup/config.json"
timer_active=0; export_active=0;models_active=0
systemctl is-active --quiet "$timer" && timer_active=1
systemctl is-active --quiet "$exporttimer" && export_active=1
systemctl is-active --quiet "$models" && models_active=1
changed=0
regen(){ (cd "$base" && runuser -u fox-crawler -- env PYTHONDONTWRITEBYTECODE=1 "$base/.venv/bin/python" -m fox_crawler.worker init >/dev/null); }
services(){ systemctl restart "$api"; if ((models_active)); then systemctl restart "$models";fi; }
finish(){
 rc=$?;trap - EXIT
 if ((rc && changed)); then
   echo 'Revirtiendo código y catálogos, sin purgar datos' >&2
   for f in "${files[@]}";do cp -a "$backup/fox_crawler/$f" "$base/fox_crawler/";done
   for f in "${tests[@]}";do cp -a "$backup/tests/$f" "$base/tests/";done
   for rel in "${data[@]}";do cp -a "$backup/$rel" "$base/$rel";done
   cp -a "$backup/config.json" "$config"
   rm -f "$base/fox_crawler/nvidia.py" "$base/tests/test_nvidia.py"
   restorecon "$config" "$base/fox_crawler/"*.py "$base/data/"*.json "$base/dist/biblioteca.json" || true
   regen || true;services || true
 fi
 if ((timer_active));then systemctl start "$timer" || true;fi
 if ((export_active));then systemctl start "$exporttimer" || true;fi
 rm -rf "$stage"
 exit "$rc"
}
trap finish EXIT
systemctl stop "$timer" "$exporttimer"
for i in {1..310};do
  if [[ $(systemctl show -p ActiveState --value "$tick") =~ ^(inactive|failed)$ && $(systemctl show -p ActiveState --value "$exportsvc") =~ ^(inactive|failed)$ ]];then break;fi
  sleep 1
done
[[ $(systemctl show -p ActiveState --value "$tick") =~ ^(inactive|failed)$ && $(systemctl show -p ActiveState --value "$exportsvc") =~ ^(inactive|failed)$ ]]
# Ensure no local editorial/conf changes during preflight.
for rel in "${data[@]}";do cmp -s "$backup/$rel" "$base/$rel";done
cmp -s "$backup/config.json" "$config"
(cd "$base" && sha256sum -c "$src/base.sha256")
changed=1
for f in "${files[@]}" nvidia.py;do install -m644 "$stage/fox_crawler/$f" "$base/fox_crawler/$f";done
for f in "${tests[@]}" test_nvidia.py;do install -m644 "$stage/tests/$f" "$base/tests/$f";done
for rel in "${data[@]}";do cp -a "$stage/$rel" "$base/$rel";done
cp -a "$stage/config.json" "$config"
restorecon "$config" "$base/fox_crawler/"*.py "$base/tests/"*.py "$base/data/"*.json "$base/dist/biblioteca.json"
regen;services
for i in {1..20};do
 if curl -fsS --max-time 3 http://127.0.0.1:8790/health >"$stage/health.json" 2>/dev/null;then break;fi
 sleep 1
done
python3 -c 'import json,sys;assert json.load(open(sys.argv[1]))["version"]=="0.2.20"' "$stage/health.json"
for h in fox.ask-jeeves.pro fox.malapinta.es;do
 p=observatorio.json;[[ "$h" != fox.malapinta.es ]] || p=noc-observatorio.json
 curl -4fsS --max-time 45 --resolve "$h:443:127.0.0.1" "https://$h/$p" -o "$stage/$h.json"
done
python3 - "$stage" <<'PY'
import json,sys
from pathlib import Path
p=Path(sys.argv[1]);a=json.loads((p/'fox.ask-jeeves.pro.json').read_text());b=json.loads((p/'fox.malapinta.es.json').read_text())
assert a==b and all(f'nvidia-psirt-{y}' in a['enabledSourceIds'] for y in range(2022,2027))
print('Dos webs, misma instantánea:',a['totalDistinct'],'referencias')
PY
echo "FOX 0.2.20 · NVIDIA PSIRT ACTIVO; histórico se incorpora por rondas. Copia: $backup"
