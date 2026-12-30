#!/usr/bin/env bash
set -euo pipefail
test "$(id -u)" = 0
src=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
base=/opt/fox-ask-jeeves/0.2.0
api=fox-ask-jeeves-api.service
conf=/etc/nginx/conf.d/fox.ask-jeeves.pro.conf
files=(api.py rag.py guild_bridge.py observatory.py library.py live_views.py)
(cd "$src" && sha256sum -c MANIFEST.sha256)
(cd "$base" && sha256sum -c "$src/base.sha256")
test ! -e "$base/fox_crawler/tag_engine.py"
test ! -e "$base/data/tag-rules.json"
test ! -e "$base/tag_preview.py"
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
cp -a "$base"/{fox_crawler,data,dist,tests,simulate.py,cobertura.py,library_import.py,fox_rag.py,model_web.py} "$stage/"
for f in "${files[@]}" tag_engine.py; do install -m644 "$src/$f" "$stage/fox_crawler/$f"; done
install -m644 "$src/"{rag-tags-v1.3.json,tag-rules.json} "$stage/data/"
install -m644 "$src/test_tags.py" "$stage/tests/"
(cd "$stage" && PYTHONDONTWRITEBYTECODE=1 "$base/.venv/bin/python" -m unittest discover -s tests -q)
backup=/var/backups/fox-noc/tags-$(date +%Y%m%d-%H%M%S)
install -d -m700 "$backup"
for f in "${files[@]}"; do cp -a "$base/fox_crawler/$f" "$backup/"; done
cp -a "$base/data/rag-tags-v1.3.json" "$backup/"
cp -a "$conf" "$backup/nginx.conf"
rollback(){
 rc=$?
 trap - EXIT
 if ((rc)); then
    for f in "${files[@]}"; do cp -a "$backup/$f" "$base/fox_crawler/"; done
    cp -a "$backup/rag-tags-v1.3.json" "$base/data/"
    cp -a "$backup/nginx.conf" "$conf"
    rm -f "$base/fox_crawler/tag_engine.py" "$base/data/tag-rules.json" "$base/tag_preview.py" "$base/tests/test_tags.py"
    restorecon "$conf" "$base/fox_crawler/"*.py "$base/data/rag-tags-v1.3.json" || true
    systemctl restart "$api" fox-noc-models.service || true
    nginx -t && systemctl reload nginx || true
 fi
 rm -rf "$stage"
 exit "$rc"
}
trap rollback EXIT
for f in "${files[@]}" tag_engine.py; do install -m644 "$src/$f" "$base/fox_crawler/$f"; done
install -m644 "$src/"{rag-tags-v1.3.json,tag-rules.json} "$base/data/"
install -m644 "$src/test_tags.py" "$base/tests/"
install -m755 "$src/tag_preview.py" "$base/"
python3 - "$conf" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text()
mark='  location = /observatorio.json {'
assert s.count(mark)==1 and 'location = /biblioteca.json' not in s
block='''  location = /biblioteca.json {
      limit_except GET { deny all; }
      proxy_pass_request_headers off;
      proxy_pass_request_body off;
      proxy_set_header Content-Length "";
      proxy_set_header Host $host;
      proxy_pass http://127.0.0.1:8790;
      proxy_connect_timeout 3s;
      proxy_read_timeout 15s;
  }
'''
p.write_text(s.replace(mark,block+mark,1))
PY
restorecon "$base/fox_crawler/"*.py "$base/data/"{rag-tags-v1.3.json,tag-rules.json} "$base/tag_preview.py" "$base/tests/test_tags.py" "$conf"
nginx -t
systemctl restart "$api" fox-noc-models.service
systemctl reload nginx
for i in {1..15}; do
    if curl -fsS --max-time 3 http://127.0.0.1:8790/health >"$stage/health.json" 2>/dev/null; then break; fi
    sleep 1
done
python3 -c 'import json,sys;assert json.load(open(sys.argv[1]))["version"]=="0.2.7"' "$stage/health.json"
for host in fox.ask-jeeves.pro fox.malapinta.es; do
    prefix=""; [[ $host == fox.malapinta.es ]] && prefix=noc-
    for page in observatorio.json biblioteca.json biblioteca-tag-hndl.html; do
        curl -4fsS --max-time 25 --resolve "$host:443:127.0.0.1" "https://$host/$prefix$page" -o "$stage/$host-$page"
    done
done
python3 - "$stage" <<'PY'
import json,sys
from pathlib import Path
p=Path(sys.argv[1]);a=json.loads((p/'fox.ask-jeeves.pro-biblioteca.json').read_text());b=json.loads((p/'fox.malapinta.es-biblioteca.json').read_text())
assert a==b
items=[d for x in a['publishers'] for d in x['documents']]
assert items and all('tagEvidence' in x for x in items)
d=json.loads((p/'fox.ask-jeeves.pro-observatorio.json').read_text())
assert all('tagEvidence' in x for x in d['entries'])
print('Biblioteca compartida:',len(items),'referencias · Observatorio:',d['totalDistinct'],'· etiquetas:',len(d['tagCounts']))
PY
echo "MOTOR FOX DE ETIQUETADO ACTIVO · copia $backup"
