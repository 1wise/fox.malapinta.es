#!/usr/bin/env bash
set -euo pipefail
test "$(id -u)" = 0
src=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
base=/opt/fox-ask-jeeves/0.2.0
api=fox-ask-jeeves-api.service
root=/srv/www/fox.malapinta.es/guild-native-current
test -L "$root"
old=$(readlink -f "$root")
[[ "$old" = /srv/www/fox.malapinta.es/* && -d "$old" ]]
mapfile -t confs < <(grep -lF 'root /srv/www/fox.malapinta.es/guild-native-current;' /etc/nginx/conf.d/*.conf || true)
[[ ${#confs[@]} = 1 ]] || { echo 'No se reconoce el vhost Guild'; exit 1; }
conf=${confs[0]}
(cd "$src" && sha256sum -c MANIFEST.sha256)
(cd "$base" && sha256sum -c "$src/base.sha256")
test ! -e "$base/fox_crawler/guild_bridge.py"
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
cp -a "$base"/{fox_crawler,data,dist,tests,simulate.py,cobertura.py,library_import.py,fox_rag.py} "$stage/"
for f in api.py live_views.py observatory.py library.py guild_bridge.py; do install -m644 "$src/$f" "$stage/fox_crawler/$f"; done
install -m644 "$src/test_bridge.py" "$stage/tests/"
(cd "$stage" && PYTHONDONTWRITEBYTECODE=1 "$base/.venv/bin/python" -m unittest discover -s tests -q)
stamp=$(date +%Y%m%d-%H%M%S)
backup=/var/backups/fox-noc/guild-noc-$stamp
dst=/srv/www/fox.malapinta.es/guild-native-noc1-$stamp
test ! -e "$dst"
install -d -m700 "$backup"
cp -a "$base/fox_crawler/"{api.py,live_views.py,observatory.py,library.py} "$backup/"
cp -a "$conf" "$backup/nginx.conf"
printf '%s\n' "$old" > "$backup/guild-root.txt"
swapped=0
swap(){ ln -s "$1" "$root.noc-tmp-$stamp"; mv -Tf "$root.noc-tmp-$stamp" "$root"; }
rollback(){
  rc=$?
  trap - EXIT
  if ((rc)); then
    if ((swapped)); then swap "$old"; fi
    cp -a "$backup/"{api.py,live_views.py,observatory.py,library.py} "$base/fox_crawler/"
    rm -f "$base/fox_crawler/guild_bridge.py"
    cp -a "$backup/nginx.conf" "$conf"
    systemctl restart "$api" || true
    nginx -t && systemctl reload nginx || true
    rm -rf "$dst"
  fi
  rm -rf "$stage"
  exit "$rc"
}
trap rollback EXIT
cp -a --reflink=auto "$old" "$dst"
python3 "$src/patch_guild.py" "$dst"
if command -v node >/dev/null; then node --check "$dst/app.js"; fi
restorecon -RF "$dst"
python3 - "$conf" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text()
marker='    root /srv/www/fox.malapinta.es/guild-native-current;'
assert s.count(marker)==1 and '/noc-observatorio.html' not in s
locations=''
for public,internal in [('noc-observatorio.html','guild-observatorio.html'),('noc-observatorio.json','observatorio.json'),('noc-biblioteca.json','guild-biblioteca.json')]:
    locations+='\n    location = /'+public+''' {
        limit_req zone=fox_requests burst=10 nodelay;
        limit_except GET { deny all; }
        proxy_pass_request_headers off;
        proxy_pass_request_body off;
        proxy_set_header Content-Length "";
        proxy_set_header Host $host;
        proxy_pass http://127.0.0.1:8790/'''+internal+''';
        proxy_connect_timeout 3s;
        proxy_read_timeout 10s;
    }
'''
p.write_text(s.replace(marker,marker+'\n'+locations,1))
PY
nginx -t
for f in guild_bridge.py library.py observatory.py live_views.py api.py; do install -m644 "$src/$f" "$base/fox_crawler/$f"; done
restorecon "$base/fox_crawler/"{guild_bridge.py,api.py,live_views.py,library.py,observatory.py}
systemctl restart "$api"
for i in {1..10}; do
  if curl -fsS --max-time 2 http://127.0.0.1:8790/health >"$stage/health.json" 2>/dev/null; then break; fi
  sleep 1
done
python3 -c 'import json,sys;assert json.load(open(sys.argv[1]))["version"]=="0.2.5"' "$stage/health.json"
swap "$dst";swapped=1
systemctl reload nginx
sleep 2
for page in index.html app.js noc-observatorio.html noc-observatorio.json noc-biblioteca.json manifiesto.json; do
  curl -4fsS --resolve fox.malapinta.es:443:127.0.0.1 "https://fox.malapinta.es/$page" -o "$stage/guild-$page"
  echo "$page OK"
done
grep -q 'g114-noc1' "$stage/guild-index.html"
grep -q 'function nocSummary' "$stage/guild-app.js"
grep -q 'Observatorio documental en vivo' "$stage/guild-noc-observatorio.html"
python3 - "$stage/guild-noc-observatorio.json" "$stage/guild-noc-biblioteca.json" <<'PY'
import sys,json
a=json.load(open(sys.argv[1]));b=json.load(open(sys.argv[2]))
print('Observatorio conectado:',a['totalDistinct'],'referencias,',a['enrichedCount'],'enriquecidas')
print('Biblioteca conectada:',len(b['publishers']),'editores')
PY
echo "GUILD G1.14 NOC1 VINCULADO · nuevo root $dst · respaldo $backup"
