#!/bin/bash
set -Eeuo pipefail
[[ $(id -u) == 0 && $(hostname -s) == camelot ]] || { echo 'Ejecutar con sudo en Camelot';exit 1; }
mountpoint -q /srv
src=$(cd "$(dirname "$0")" && pwd)
base=/opt/fox-ask-jeeves/0.2.0
api=fox-ask-jeeves-api.service
models=fox-noc-models.service
(cd "$src";sha256sum -c MANIFEST.sha256)
v=$(curl -fsS --max-time 10 http://127.0.0.1:8790/health | python3 -c 'import json,sys;print(json.load(sys.stdin)["version"])')
[[ "$v" = 0.2.27 ]] || { echo "Se requiere FOX 0.2.27; detectada $v";exit 1; }
(cd "$base";sha256sum -c "$src/base.sha256")
old=(fox_crawler/api.py fox_crawler/rag.py fox_crawler/tag_cloud.py)
new=(fox_crawler/mechanical_map.py data/fox-mechanical-map-v1.6.json data/fox-catedra-navigation-v2.json tests/test_mechanical_map.py)
for f in "${new[@]}";do [[ ! -e "$base/$f" && ! -L "$base/$f" ]] || { echo "Ya existe $f";exit 1; };done
install -d -m700 /srv/fox-recovery/patches
stage=$(mktemp -d /srv/fox-recovery/patches/.mechanical-stage-XXXXXX)
changed=0;backup='';models_active=0
systemctl is-active --quiet "$models" && models_active=1 || true
rollback(){
 rc=$?;trap - EXIT
 if ((rc && changed));then
  echo 'Revirtiendo código FOX · índices, fichas, estados, juego y VM sin cambios.'
  for f in "${old[@]}";do cp -a "$backup/$f" "$base/$f";done
  for f in "${new[@]}";do rm -f "$base/$f";done
  restorecon -RF "$base/fox_crawler" "$base/data" "$base/tests" || true
  systemctl restart "$api" || true
  ((models_active==0)) || systemctl restart "$models" || true
 fi
 rm -rf "$stage";exit "$rc"
}
trap rollback EXIT
cp -a "$base"/{fox_crawler,fox_archive,data,dist,tests,simulate.py,cobertura.py,library_import.py,fox_rag.py,model_web.py,bin} "$stage/"
for f in "${old[@]}" "${new[@]}";do install -m644 "$src/$f" "$stage/$f";done
(cd "$stage";PYTHONDONTWRITEBYTECODE=1 "$base/.venv/bin/python" -m unittest discover -s tests -q)
backup=$(mktemp -d /srv/fox-recovery/patches/mechanical-XXXXXX)
chmod 700 "$backup"
for f in "${old[@]}";do mkdir -p "$backup/$(dirname "$f")";cp -a "$base/$f" "$backup/$f";done
(cd "$base";sha256sum -c "$src/base.sha256")
changed=1
for f in "${new[@]}" "${old[@]}";do install -m644 "$stage/$f" "$base/$f.fox28-new";mv -f "$base/$f.fox28-new" "$base/$f";done
restorecon -RF "$base/fox_crawler" "$base/data" "$base/tests"
systemctl restart "$api"
fetch(){
 local url=$1 file=$2;shift 2
 for i in {1..20};do
  if curl --noproxy '*' -4fsS --max-time 12 "$@" "$url" >"$file" 2>/dev/null;then return 0;fi;sleep 1
 done
 echo "No responde $url" >&2;return 1
}
fetch http://127.0.0.1:8790/health "$stage/health.json"
python3 -c 'import json,sys;assert json.load(open(sys.argv[1]))["version"]=="0.2.28"' "$stage/health.json"
verify_cloud(){
 python3 - "$1" <<'PY'
import json,sys
d=json.load(open(sys.argv[1]));n=d['mechanicalNavigation'];m=d['mechanicalMap']
assert len(d['tags'])==140 and len(d['groups'])==12 and sum(map(len,d['groups'].values()))==140
assert n['candidateTagsActive'] is False and len(n['pendingTags'])==40 and n['branches']==48 and n['connections']==67
assert m['status']=='proposal_not_active' and 'nvme' not in d['tags']
print('Nube: 140 activas/12 grupos, 48 ramas/67 conexiones, 40 candidatas; histórico',d['coverage']['archiveIndexed'])
PY
}
verify_v2(){
 python3 - "$1" <<'PY'
import json,sys
d=json.load(open(sys.argv[1]));r=d['entries'][0];assert d['collection']=='catedra-v2' and d['matches']==1 and r['id']=='hw-memoria-volatil'
assert d['curriculum']['branches']==48 and d['curriculum']['candidateTagsActive'] is False and r['curriculum']['atlasBindings']==[] and 'vram' not in r['tags']
assert r['curriculum']['anchor']=='capacidad-datos'
print('RAG hardware: 1 rama, ancla capacidad-datos, sin Atlas hardware ficticio')
PY
}
fetch http://127.0.0.1:8790/noc-etiquetas.json "$stage/local-cloud.json";verify_cloud "$stage/local-cloud.json"
fetch 'http://127.0.0.1:8790/rag-export.html?collection=catedra-v2&theme=hw-memoria-volatil' "$stage/local-rag.json";verify_v2 "$stage/local-rag.json"
for host in fox.ask-jeeves.pro fox.malapinta.es;do
 # Validate exact semantic payload, not merely HTTP 200.
 fetch "https://$host/noc-etiquetas.json" "$stage/$host.json" --resolve "$host:443:127.0.0.1"
 verify_cloud "$stage/$host.json"
 fetch "https://$host/noc-etiquetas.json?tag=firmware" "$stage/$host-tag.json" --resolve "$host:443:127.0.0.1"
 python3 -c 'import json,sys;d=json.load(open(sys.argv[1]));assert any(x["layer"]=="hardware" and x["navigationOnly"] for x in d["mechanicalLinks"])' "$stage/$host-tag.json"
 echo "$host Mechanical Intelligence OK"
done
fetch 'https://fox.ask-jeeves.pro/rag-export.html?collection=catedra-v2&theme=hw-memoria-volatil' "$stage/public-rag.json" --resolve 'fox.ask-jeeves.pro:443:127.0.0.1'
verify_v2 "$stage/public-rag.json"
fetch 'https://fox.ask-jeeves.pro/rag-export.html?collection=catedra&theme=integridad-copia' "$stage/legacy-rag.json" --resolve 'fox.ask-jeeves.pro:443:127.0.0.1'
python3 -c 'import json,sys;d=json.load(open(sys.argv[1]));assert d["collection"]=="catedra" and len(d["entries"][0]["curriculum"]["steps"])==6' "$stage/legacy-rag.json"
if ((models_active));then
 systemctl restart "$models"
 fetch http://127.0.0.1:8793/consultar-rag.html "$stage/models.html"
 grep -q 'value="catedra-v2"' "$stage/models.html"
fi
echo "FOX 0.2.28 ACTIVA · Mechanical Intelligence, nube y RAG v2; índice intacto · copia $backup"
