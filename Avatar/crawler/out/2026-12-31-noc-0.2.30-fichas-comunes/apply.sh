#!/usr/bin/env bash
set -Eeuo pipefail
[[ $(id -u) == 0 && $(hostname -s) == camelot ]] || { echo 'Ejecutar con sudo en Camelot';exit 1; }
mountpoint -q /srv
src=$(cd "$(dirname "$0")" && pwd)
base=/opt/fox-ask-jeeves/0.2.0
api=fox-ask-jeeves-api.service
(cd "$src";sha256sum -c MANIFEST.sha256)
v=$(curl -fsS --max-time 10 http://127.0.0.1:8790/health | python3 -c 'import json,sys;print(json.load(sys.stdin)["version"])')
[[ "$v" = 0.2.29 ]] || { echo "Se requiere FOX 0.2.29; detectada $v";exit 1; }
(cd "$base";sha256sum -c "$src/base.sha256")
old=(fox_crawler/api.py fox_crawler/observatory.py fox_crawler/guild_bridge.py)
new=(fox_crawler/common_catalog.py tests/test_common_catalog.py)
for f in "${new[@]}";do [[ ! -e "$base/$f" && ! -L "$base/$f" ]] || exit 1;done
install -d -m700 /srv/fox-recovery/patches
stage=$(mktemp -d /srv/fox-recovery/patches/.common-stage-XXXXXX)
changed=0;backup=''
rollback(){
 rc=$?;trap - EXIT
 if ((rc && changed));then
  echo 'Revirtiendo código; datos, índices y partidas intactos.'
  systemctl stop "$api" || true
  for f in "${old[@]}";do cp -a "$backup/$f" "$base/$f";done
  for f in "${new[@]}";do rm -f "$base/$f";done
  restorecon -RF "$base/fox_crawler" "$base/tests" || true
  systemctl start "$api" || true
 fi
 rm -rf "$stage";exit "$rc"
}
trap rollback EXIT
cp -a "$base"/{fox_crawler,fox_archive,data,dist,tests,simulate.py,cobertura.py,library_import.py,fox_rag.py,model_web.py,bin} "$stage/"
for f in "${old[@]}" "${new[@]}";do install -m644 "$src/$f" "$stage/$f";done
(cd "$stage";PYTHONDONTWRITEBYTECODE=1 "$base/.venv/bin/python" -m unittest discover -s tests -q)
backup=$(mktemp -d /srv/fox-recovery/patches/common-XXXXXX)
chmod 700 "$backup"
for f in "${old[@]}";do mkdir -p "$backup/$(dirname "$f")";cp -a "$base/$f" "$backup/$f";done
(cd "$base";sha256sum -c "$src/base.sha256")
changed=1
systemctl stop "$api"
for f in "${new[@]}" "${old[@]}";do install -m644 "$stage/$f" "$base/$f.fox30-new";mv -f "$base/$f.fox30-new" "$base/$f";done
restorecon -RF "$base/fox_crawler" "$base/tests"
systemctl start "$api"
fetch(){
 local url=$1 file=$2;shift 2
 for i in {1..15};do
  if curl --noproxy '*' -4fsS --max-time 25 "$@" "$url" >"$file" 2>/dev/null;then return 0;fi;sleep 1
 done
 echo "No responde $url" >&2;return 1
}
fetch http://127.0.0.1:8790/health "$stage/health.json"
python3 -c 'import json,sys;assert json.load(open(sys.argv[1]))["version"]=="0.2.30"' "$stage/health.json"
for host in fox.ask-jeeves.pro fox.malapinta.es;do
 path=observatorio
 [[ "$host" != fox.malapinta.es ]] || path=noc-observatorio
 fetch "https://$host/$path.html?archive_source=nvd&archive_page=8000" "$stage/$host.html" --resolve "$host:443:127.0.0.1"
 grep -Fq 'id="fichas-comunes"' "$stage/$host.html"
 grep -Fq 'id="archivo-integrado"' "$stage/$host.html"
 grep -Fq 'Página histórica 8000/' "$stage/$host.html"
 fetch "https://$host/$path.json?corpus=common&archive_source=nvd&archive_page=8000" "$stage/$host.json" --resolve "$host:443:127.0.0.1"
 python3 - "$stage/$host.json" <<'PY'
import json,sys
d=json.load(open(sys.argv[1]));c=d['commonCatalog'];h=c['archive']
assert c['archiveAvailable'] and set(c['archiveSourceCounts'])<={'nvd','alpine'} and h['page']==8000
assert h['filteredCount']>=400000 and len(h['entries'])==50 and all(x['source']=='nvd' for x in h['entries'])
print('Fichas comunes: NVD',h['filteredCount'],'página',h['page'],'/',h['pages'],'50 fichas, reciente',c['recentCount'])
PY
 echo "$host · catálogo común OK"
done
echo "FOX 0.2.30 ACTIVA · histórico incluido en fichas comunes · copia $backup"
