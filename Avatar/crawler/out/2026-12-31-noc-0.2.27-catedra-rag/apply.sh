#!/usr/bin/env bash
set -euo pipefail
[[ $(id -u) == 0 ]]
src=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
base=/opt/fox-ask-jeeves/0.2.0
api=fox-ask-jeeves-api.service
models=fox-noc-models.service
mountpoint -q /srv
(cd "$src" && sha256sum -c MANIFEST.sha256)
v=$(curl -fsS --max-time 10 http://127.0.0.1:8790/health | python3 -c 'import sys,json;print(json.load(sys.stdin)["version"])')
[[ "$v" == 0.2.26 ]] || { echo "Se requiere FOX 0.2.26; detectada $v" >&2; exit 1; }
(cd "$base" && sha256sum -c "$src/base.sha256")
old=(fox_crawler/api.py fox_crawler/rag.py)
new=(fox_crawler/catedra_rag.py data/fox-catedra-map-v1.json tests/test_catedra_rag.py)
for f in "${new[@]}";do [[ ! -e "$base/$f" ]];done
install -d -m700 /srv/fox-recovery/patches
stage=$(mktemp -d /srv/fox-recovery/patches/.catedra-stage-XXXXXX)
backup='';changed=0;models_active=0
systemctl is-active --quiet "$models" && models_active=1 || true
rollback(){
  rc=$?;trap - EXIT
  if ((rc && changed));then
    echo 'Revirtiendo código FOX; estado, VM y colas intactos.' >&2
    for f in "${old[@]}";do cp -a "$backup/$f" "$base/$f";done
    for f in "${new[@]}";do rm -f "$base/$f";done
    restorecon -RF "$base/fox_crawler" "$base/data" "$base/tests" || true
    systemctl restart "$api" || true
    ((models_active==0)) || systemctl restart "$models" || true
  fi
  rm -rf -- "$stage";exit "$rc"
}
trap rollback EXIT
cp -a "$base"/{fox_crawler,fox_archive,data,dist,tests,simulate.py,cobertura.py,library_import.py,fox_rag.py,model_web.py,bin} "$stage/"
for f in "${old[@]}" "${new[@]}";do install -m644 "$src/$f" "$stage/$f";done
(cd "$stage" && PYTHONDONTWRITEBYTECODE=1 "$base/.venv/bin/python" -m unittest discover -s tests -q)
backup=$(mktemp -d /srv/fox-recovery/patches/catedra-XXXXXX);chmod 700 "$backup"
for f in "${old[@]}";do mkdir -p "$backup/$(dirname "$f")";cp -a "$base/$f" "$backup/$f";done
(cd "$base" && sha256sum -c "$src/base.sha256")
changed=1
# Install dependencies and data before consumers.
for f in "${new[@]}" "${old[@]}";do
  install -m644 "$stage/$f" "$base/$f.fox27-new"
  mv -f "$base/$f.fox27-new" "$base/$f"
done
restorecon -RF "$base/fox_crawler" "$base/data" "$base/tests"
systemctl restart "$api"
check(){
  local url=$1
  local f=$2
  shift 2
  for i in {1..30};do
    if curl --noproxy '*' -4fsS --max-time 8 "$@" "$url" >"$f" 2>/dev/null;then return 0;fi
    sleep 1
  done
  return 1
}
check http://127.0.0.1:8790/health "$stage/health.json"
python3 -c 'import json,sys;assert json.load(open(sys.argv[1]))["version"]=="0.2.27"' "$stage/health.json"
check 'http://127.0.0.1:8790/rag-export.html?collection=catedra&theme=integridad-copia' "$stage/catedra.json"
verify(){
  python3 - "$1" <<'PY'
import json,sys
d=json.load(open(sys.argv[1]))
assert d['collection']=='catedra' and d['theme']=='integridad-copia' and len(d['entries'])==1
e=d['entries'][0]
assert e['id']=='integridad-copia' and e['status']=='educational_curriculum_non_diagnostic'
assert len(e['curriculum']['steps'])==6 and d['curriculum']['mapSha256']=='dd839ad7e2f0437908ad900d4ae04efa213cc9af542e0318394f0e1a8948bcb2'
print('CÁTEDRA: 1 rama, 6 pasos, 12 referencias Atlas; contexto JSON',len(json.dumps(d,ensure_ascii=False,separators=(',',':')).encode()),'bytes')
PY
}
verify "$stage/catedra.json"
if ((models_active));then
  systemctl restart "$models"
  check http://127.0.0.1:8793/consultar-rag.html "$stage/models.html"
  grep -q 'value="catedra"' "$stage/models.html"
fi
check 'https://fox.ask-jeeves.pro/rag-export.html?collection=catedra&theme=integridad-copia' "$stage/public.json" --resolve 'fox.ask-jeeves.pro:443:127.0.0.1'
verify "$stage/public.json"
check https://fox.ask-jeeves.pro/taller-rag.html "$stage/taller.html" --resolve 'fox.ask-jeeves.pro:443:127.0.0.1'
grep -q 'value="catedra"' "$stage/taller.html"
echo "FOX 0.2.27 ACTIVA · Cátedra RAG opt-in; copia $backup"
