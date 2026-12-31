#!/usr/bin/env bash
set -Eeuo pipefail
[[ $(id -u) == 0 && $(hostname -s) == camelot ]] || { echo 'Ejecutar con sudo en Camelot';exit 1; }
mountpoint -q /srv
src=$(cd "$(dirname "$0")" && pwd)
base=/opt/fox-ask-jeeves/0.2.0
api=fox-ask-jeeves-api.service
models=fox-noc-models.service
(cd "$src";sha256sum -c MANIFEST.sha256)
v=$(curl -fsS --max-time 10 http://127.0.0.1:8790/health | python3 -c 'import json,sys;print(json.load(sys.stdin)["version"])')
[[ "$v" = 0.2.28 ]] || { echo "Se requiere FOX 0.2.28; detectada $v";exit 1; }
(cd "$base";sha256sum -c "$src/base.sha256")
old=(fox_crawler/api.py fox_crawler/rag.py fox_crawler/tag_cloud.py fox_crawler/mechanical_map.py data/rag-tags-v1.3.json data/tag-rules.json data/fox-mechanical-map-v1.6.json tests/test_mechanical_map.py)
new=(tests/test_hardware_taxonomy.py)
for f in "${new[@]}";do [[ ! -e "$base/$f" && ! -L "$base/$f" ]] || exit 1;done
install -d -m700 /srv/fox-recovery/patches
stage=$(mktemp -d /srv/fox-recovery/patches/.hardware-stage-XXXXXX)
changed=0;backup='';paused=();models_active=0
systemctl is-active --quiet "$models" && models_active=1 || true
rollback(){
 rc=$?;trap - EXIT
 if ((rc && changed));then
  echo 'Revirtiendo código; fichas, VM y estados no se modifican.'
  systemctl stop "$api" || true
  ((models_active==0)) || systemctl stop "$models" || true
  for f in "${old[@]}";do cp -a "$backup/$f" "$base/$f";done
  for f in "${new[@]}";do rm -f "$base/$f";done
  restorecon -RF "$base/fox_crawler" "$base/data" "$base/tests" || true
  systemctl start "$api" || true
  ((models_active==0)) || systemctl start "$models" || true
 fi
 for t in "${paused[@]}";do systemctl start "$t" || true;done
 rm -rf "$stage";exit "$rc"
}
trap rollback EXIT
cp -a "$base"/{fox_crawler,fox_archive,data,dist,tests,simulate.py,cobertura.py,library_import.py,fox_rag.py,model_web.py,bin} "$stage/"
for f in "${old[@]}" "${new[@]}";do install -m644 "$src/$f" "$stage/$f";done
(cd "$stage";PYTHONDONTWRITEBYTECODE=1 "$base/.venv/bin/python" -m unittest discover -s tests -q)
# Suspend only timers which might write or export a mixed generation; never interrupt their running jobs.
jobs=(fox-ask-jeeves-tick fox-history-tick fox-history-tags fox-history-export fox-git-export fox-reference-index fox-reference-cache fox-bugzilla-cache)
for j in "${jobs[@]}";do
 t=$j.timer
 if systemctl is-active --quiet "$t";then paused+=("$t");systemctl stop "$t";fi
done
ready=0
for i in {1..120};do
 busy=0
 for j in "${jobs[@]}";do
  case $(systemctl show "$j.service" -p ActiveState --value 2>/dev/null) in active|activating|deactivating|reloading) busy=1;;esac
 done
 if ((busy==0));then ready=1;break;fi;sleep 1
done
((ready)) || { echo 'Hay trabajos activos; se conservan y se reintenta después.';exit 1; }
backup=$(mktemp -d /srv/fox-recovery/patches/hardware-XXXXXX)
chmod 700 "$backup"
for f in "${old[@]}";do mkdir -p "$backup/$(dirname "$f")";cp -a "$base/$f" "$backup/$f";done
(cd "$base";sha256sum -c "$src/base.sha256")
changed=1
systemctl stop "$api"
((models_active==0)) || systemctl stop "$models"
for f in "${old[@]}" "${new[@]}";do install -m644 "$stage/$f" "$base/$f.fox29-new";mv -f "$base/$f.fox29-new" "$base/$f";done
restorecon -RF "$base/fox_crawler" "$base/data" "$base/tests"
systemctl start "$api"
fetch(){
 local url=$1 file=$2;shift 2
 for i in {1..20};do
  if curl --noproxy '*' -4fsS --max-time 25 "$@" "$url" >"$file" 2>/dev/null;then return 0;fi;sleep 1
 done
 echo "No responde $url" >&2;return 1
}
fetch http://127.0.0.1:8790/health "$stage/health.json"
python3 -c 'import json,sys;assert json.load(open(sys.argv[1]))["version"]=="0.2.29"' "$stage/health.json"
for host in fox.ask-jeeves.pro fox.malapinta.es;do
 fetch "https://$host/noc-etiquetas.json" "$stage/$host.json" --resolve "$host:443:127.0.0.1"
 python3 - "$stage/$host.json" <<'PY'
import json,sys
d=json.load(open(sys.argv[1]));n=d['mechanicalNavigation']
assert len(d['tags'])==180 and len(d['groups'])==12 and sum(map(len,d['groups'].values()))==180
assert n['candidateTagsActive'] is True and len(n['activatedHardwareTags'])==40 and not n['pendingTags']
assert n['branches']==48 and n['connections']==67 and d['mechanicalMap']['status']=='active_contextual'
print('Nube: 180 activas/12 grupos; histórico nueva generación',d['coverage']['archiveIndexed'],'/',d['coverage']['archivePublic'])
PY
 fetch "https://$host/noc-etiquetas.json?tag=nvme" "$stage/$host-tag.json" --resolve "$host:443:127.0.0.1"
 python3 -c 'import json,sys;d=json.load(open(sys.argv[1]));assert any(x["layer"]=="hardware" and x["navigationOnly"] for x in d["mechanicalLinks"])' "$stage/$host-tag.json"
 echo "$host · etiquetas hardware OK"
done
fetch 'https://fox.ask-jeeves.pro/rag-export.html?collection=catedra-v2&theme=hw-memoria-volatil' "$stage/public-rag.json" --resolve 'fox.ask-jeeves.pro:443:127.0.0.1'
python3 -c 'import json,sys;d=json.load(open(sys.argv[1]));r=d["entries"][0];assert d["curriculum"]["candidateTagsActive"] and "vram" in r["tags"] and r["curriculum"]["atlasBindings"]==[]' "$stage/public-rag.json"
if ((models_active));then systemctl start "$models";fetch http://127.0.0.1:8793/consultar-rag.html "$stage/models.html";grep -q 'value="catedra-v2"' "$stage/models.html";fi
for t in "${paused[@]}";do systemctl start "$t";done
paused=()
echo "FOX 0.2.29 ACTIVA · 180 etiquetas · reindexación histórica local progresiva · copia $backup"
