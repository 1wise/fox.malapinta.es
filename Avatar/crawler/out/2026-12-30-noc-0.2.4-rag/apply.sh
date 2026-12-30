#!/usr/bin/env bash
set -euo pipefail
test "$(id -u)" = 0
src=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
base=/opt/fox-ask-jeeves/0.2.0
conf=/etc/nginx/conf.d/fox.ask-jeeves.pro.conf
api=fox-ask-jeeves-api.service
(cd "$src" && sha256sum -c MANIFEST.sha256)
(cd "$base" && sha256sum -c "$src/base.sha256")
test ! -e "$base/fox_crawler/rag.py" && test ! -e "$base/fox_rag.py"
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
cp -a "$base"/{fox_crawler,data,dist,tests,simulate.py,cobertura.py,library_import.py} "$stage/"
for f in api.py live_views.py observatory.py library.py rag.py; do install -m644 "$src/$f" "$stage/fox_crawler/$f"; done
install -m644 "$src/contacto.html" "$stage/dist/"
install -m755 "$src/fox_rag.py" "$stage/"
install -m644 "$src/test_rag.py" "$stage/tests/"
(cd "$stage" && PYTHONDONTWRITEBYTECODE=1 "$base/.venv/bin/python" -m unittest discover -s tests -q)
backup=/var/backups/fox-noc/rag-$(date +%Y%m%d-%H%M%S)
install -d -m700 "$backup"
cp -a "$base/fox_crawler/"{api.py,live_views.py,observatory.py,library.py} "$backup/"
cp -a "$base/dist/contacto.html" "$backup/"
cp -a "$conf" "$backup/nginx.conf"
rollback(){
  rc=$?
  trap - EXIT
  if ((rc)); then
    cp -a "$backup/"{api.py,live_views.py,observatory.py,library.py} "$base/fox_crawler/"
    cp -a "$backup/contacto.html" "$base/dist/"
    cp -a "$backup/nginx.conf" "$conf"
    rm -f "$base/fox_crawler/rag.py" "$base/fox_rag.py"
    systemctl restart "$api" || true
    nginx -t && systemctl reload nginx || true
  fi
  rm -rf "$stage"
  exit "$rc"
}
trap rollback EXIT
python3 - "$conf" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text()
marker=r'  location ~ ^/[a-z0-9_-]+\.html$ {'
assert s.count(marker)==1 and 'zone=fox_rag_read:' not in s and 'location = /rag-export.html' not in s
block='''  location = /rag-export.html {
      limit_req zone=fox_rag_read burst=3 nodelay;
      limit_req_status 429;
      limit_conn fox_rag_conn 2;
      limit_conn_status 429;
      limit_except GET { deny all; }
      proxy_pass http://127.0.0.1:8790;
      proxy_set_header Host $host;
      proxy_connect_timeout 3s;
      proxy_read_timeout 10s;
      access_log off;
  }
'''
p.write_text('limit_req_zone $binary_remote_addr zone=fox_rag_read:1m rate=10r/m;\nlimit_conn_zone $binary_remote_addr zone=fox_rag_conn:1m;\n'+s.replace(marker,block+marker,1))
PY
nginx -t
for f in rag.py library.py observatory.py live_views.py api.py; do install -m644 "$src/$f" "$base/fox_crawler/$f"; done
install -m644 "$src/contacto.html" "$base/dist/"
install -m755 "$src/fox_rag.py" "$base/"
restorecon "$base/fox_crawler/"{rag.py,api.py,live_views.py,observatory.py,library.py} "$base/dist/contacto.html" "$base/fox_rag.py"
systemctl restart "$api"
for i in {1..10}; do
  if curl -fsS --max-time 2 http://127.0.0.1:8790/health >"$stage/health.json" 2>/dev/null; then break; fi
  sleep 1
done
python3 -c 'import json,sys;d=json.load(open(sys.argv[1]));assert d["version"]=="0.2.4";print("API 0.2.4 OK")' "$stage/health.json"
systemctl reload nginx
sleep 2
curl -4fsS --resolve fox.ask-jeeves.pro:443:127.0.0.1 https://fox.ask-jeeves.pro/taller-rag.html -o "$stage/taller.html"
grep -q 'https://fox.t42.pro/' "$stage/taller.html"
curl -4fsS --resolve fox.ask-jeeves.pro:443:127.0.0.1 'https://fox.ask-jeeves.pro/rag-export.html?q=HNDL&collection=biblioteca&tag=PostQuantum&model=gemma' -o "$stage/context.json"
python3 -c 'import json,sys;d=json.load(open(sys.argv[1]));assert d["entries"] and d["modelPreset"]=="gemma"; assert all(e["collection"]=="biblioteca" for e in d["entries"]);print("RAG:",len(d["entries"]),"referencias; SHA-256",d["contextSha256"])' "$stage/context.json"
echo "TALLER RAG + MODELOS + FOX T42 ACTIVO · sin llamadas a modelos ni cambio del crawler"
