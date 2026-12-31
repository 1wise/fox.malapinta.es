#!/usr/bin/env bash
set -euo pipefail
[[ $(id -u) == 0 ]]
src=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
base=/opt/fox-ask-jeeves/0.2.0
state=/var/lib/fox-ask-jeeves
api=fox-ask-jeeves-api.service
models=fox-noc-models.service
mountpoint -q /srv
mountpoint -q "$state"
(cd "$src" && sha256sum -c MANIFEST.sha256)
v=$(curl -fsS --max-time 10 http://127.0.0.1:8790/health | python3 -c 'import sys,json;print(json.load(sys.stdin)["version"])')
if [[ "$v" == 0.2.25 ]];then echo 'FOX 0.2.25 ya instalada';exit 0;fi
[[ "$v" == 0.2.24 ]]
(cd "$base" && sha256sum -c "$src/base.sha256")
files=(fox_crawler/api.py fox_crawler/reference_graph.py fox_crawler/rag.py fox_crawler/formative_dossiers.py)
new=(fox_crawler/bugzilla_cache.py tests/test_bugzilla_cache.py)
units=(fox-bugzilla-cache.service fox-bugzilla-cache.timer)
for f in "${new[@]}";do [[ ! -e "$base/$f" ]];done
for u in "${units[@]}";do [[ ! -e "/etc/systemd/system/$u" ]];done
install -d -m700 /srv/fox-recovery/patches
stage=$(mktemp -d /srv/fox-recovery/patches/.bugs-stage-XXXXXX)
backup='';changed=0;index_active=0;models_active=0
systemctl is-active --quiet "$models" && models_active=1 || true
rollback(){
  rc=$?;trap - EXIT
  if ((rc && changed));then
    echo 'Revirtiendo código; se conservan todos los datos, estados y versiones de la caché.' >&2
    systemctl disable --now fox-bugzilla-cache.timer || true
    for u in "${units[@]}";do rm -f "/etc/systemd/system/$u";done
    for f in "${files[@]}";do cp -a "$backup/$f" "$base/$f";done
    for f in "${new[@]}";do rm -f "$base/$f";done
    restorecon -RF "$base/fox_crawler" "$base/tests" || true
    systemctl daemon-reload || true
    systemctl restart "$api" || true
    ((models_active==0)) || systemctl restart "$models" || true
  fi
  ((index_active==0)) || systemctl start fox-reference-index.timer || true
  rm -rf -- "$stage";exit "$rc"
}
trap rollback EXIT
cp -a "$base"/{fox_crawler,fox_archive,data,dist,tests,simulate.py,cobertura.py,library_import.py,fox_rag.py,model_web.py,bin} "$stage/"
for f in "${files[@]}" "${new[@]}";do install -m644 "$src/$f" "$stage/$f";done
(cd "$stage" && PYTHONDONTWRITEBYTECODE=1 "$base/.venv/bin/python" -m unittest discover -s tests -q)
if systemctl is-active --quiet fox-reference-index.timer;then index_active=1;systemctl stop fox-reference-index.timer;fi
for i in {1..20};do
  [[ $(systemctl show -p ActiveState --value fox-reference-index.service) =~ ^(inactive|failed)$ ]] && break
  sleep 1
done
[[ $(systemctl show -p ActiveState --value fox-reference-index.service) =~ ^(inactive|failed)$ ]]
backup=$(mktemp -d /srv/fox-recovery/patches/bugs-XXXXXX);chmod 700 "$backup"
for f in "${files[@]}";do mkdir -p "$backup/$(dirname "$f")";cp -a "$base/$f" "$backup/$f";done
(cd "$base" && sha256sum -c "$src/base.sha256")
changed=1
for f in "${files[@]}" "${new[@]}";do install -m644 "$stage/$f" "$base/$f";done
for u in "${units[@]}";do install -m644 "$src/deploy/$u" "/etc/systemd/system/$u";done
systemctl daemon-reload
restorecon -RF "$base/fox_crawler" "$base/tests" "/etc/systemd/system/${units[0]}" "/etc/systemd/system/${units[1]}"
systemctl restart "$api"
for i in {1..30};do
  if curl -fsS --max-time 3 http://127.0.0.1:8790/health >"$stage/health.json" 2>/dev/null;then break;fi
  sleep 1
done
python3 -c 'import json,sys;assert json.load(open(sys.argv[1]))["version"]=="0.2.25"' "$stage/health.json"
if ((models_active));then
  systemctl restart "$models"
  ok=0
  for i in {1..20};do
    if curl -fsS --max-time 3 http://127.0.0.1:8793/consultar-rag.html >"$stage/models.html" 2>/dev/null && grep -q 'value="bugzilla"' "$stage/models.html";then ok=1;break;fi
    sleep 1
  done
  [[ "$ok" == 1 ]];echo 'Consulta monomodel: colección Bugzilla disponible'
fi
# Exact read-only known reference if the current snapshot contains one. Never enqueue automatically.
curl -fsS --max-time 25 http://127.0.0.1:8790/noc-referencia.json >"$stage/refs.json"
ref=$(python3 -c 'import json,sys;d=json.load(open(sys.argv[1]));xs=d["observatory"]["topBugzilla"];print(xs[0]["reference"] if xs else "")' "$stage/refs.json")
if [[ -n "$ref" ]];then
  [[ $ref =~ ^BUGZILLA-REDHAT-[1-9][0-9]{0,11}$ ]]
  curl -fsS --max-time 20 "http://127.0.0.1:8790/noc-referencia.json?ref=$ref" >"$stage/bug.json"
  python3 - "$stage/bug.json" <<'PY'
import json,sys
d=json.load(open(sys.argv[1]));assert 'bugzilla' in d and d['canRequest'];print('Referencia Bugzilla pública disponible:',d['reference'])
PY
else echo 'Sin referencias Bugzilla en el corte actual; ninguna consulta solicitada';fi
curl -fsS --max-time 30 'http://127.0.0.1:8790/rag-export.html?collection=bugzilla&profile=all&model=gemma' >"$stage/bug-rag.json"
python3 -c 'import json,sys;d=json.load(open(sys.argv[1]));assert d["collection"]=="bugzilla" and all(x["collection"]=="bugzilla" for x in d["entries"]);print("Corpus Bugzilla:",d["matches"],"fichas vigentes")' "$stage/bug-rag.json"
for domain in fox.ask-jeeves.pro fox.malapinta.es;do
  for path in 'noc-referencia.html' 'noc-formacion.json?discipline=sistemas&theme=actualizacion-sistema' 'noc-formacion.html?discipline=datos&theme=respaldo-datos';do
    ok=0
    for i in {1..6};do
       if curl --noproxy '*' -4fsS --max-time 30 --resolve "$domain:443:127.0.0.1" "https://$domain/$path" -o /dev/null;then ok=1;break;fi
       sleep 2
    done
    [[ "$ok" == 1 ]];echo "$domain/$path HTTP 200"
  done
done
systemctl enable --now fox-bugzilla-cache.timer
echo "FOX 0.2.25 ACTIVA · Bugzilla bajo demanda / RAG / lecturas transversales; copia $backup"
