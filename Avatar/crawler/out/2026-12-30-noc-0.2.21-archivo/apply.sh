#!/usr/bin/env bash
set -euo pipefail
[[ $(id -u) == 0 ]]
src=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
base=/opt/fox-ask-jeeves/0.2.0
state=/var/lib/fox-ask-jeeves
api=fox-ask-jeeves-api.service
timer=fox-ask-jeeves-tick.timer
tick=fox-ask-jeeves-tick.service
ask=/etc/nginx/conf.d/fox.ask-jeeves.pro.conf
mapfile -t gconfs < <(grep -lF 'root /srv/www/fox.malapinta.es/guild-native-current;' /etc/nginx/conf.d/*.conf || true)
[[ ${#gconfs[@]} == 1 ]]; guild=${gconfs[0]}
[[ "$ask" != "$guild" ]]
(cd "$src" && sha256sum -c MANIFEST.sha256)
v=$(curl -fsS --max-time 10 http://127.0.0.1:8790/health | python3 -c 'import sys,json;print(json.load(sys.stdin)["version"])')
if [[ "$v" == 0.2.21 ]]; then echo "FOX ARCHIVO 0.2.21 ya instalada";exit 0;fi
[[ "$v" == 0.2.20 ]]
(cd "$base" && sha256sum -c "$src/base.sha256" && sha256sum -c "$src/publisher.sha256")
(cd "$base" && (sha256sum -c "$src/worker-original.sha256" >/dev/null 2>&1 || sha256sum -c "$src/worker-bodhi.sha256"))
[[ ! -e "$base/fox_archive" ]]
units=(fox-history-tick.service fox-history-tick.timer fox-history-export.service fox-history-export.timer)
for u in "${units[@]}"; do [[ ! -e "/etc/systemd/system/$u" ]];done
stage=$(mktemp -d);backup='';changed=0;timer_active=0
files=(worker.py api.py observatory.py guild_bridge.py)
tests=(test_bodhi_resume.py test_archive_index.py test_nvd_archive.py test_debian_archive.py test_alpine_archive.py)
rollback(){
 rc=$?;trap - EXIT
 if ((rc && changed)); then
   echo 'Revirtiendo código y Nginx; el estado de archivo se conserva' >&2
   systemctl disable --now fox-history-tick.timer fox-history-export.timer 2>/dev/null || true
   for r in "${files[@]}";do cp -a "$backup/fox_crawler/$r" "$base/fox_crawler/$r";done
   for r in "${tests[@]}";do
     if [[ -f "$backup/tests/$r" ]];then cp -a "$backup/tests/$r" "$base/tests/$r";else rm -f "$base/tests/$r";fi
   done
   cp -a "$backup/publisher" "$base/bin/fox-publish-feed"
   cp -a "$backup/ask.conf" "$ask";cp -a "$backup/guild.conf" "$guild"
   rm -rf "$base/fox_archive"
   for u in "${units[@]}";do rm -f "/etc/systemd/system/$u";done
   restorecon "$ask" "$guild" "$base/fox_crawler/"*.py "$base/bin/fox-publish-feed" || true
   systemctl daemon-reload || true; systemctl restart "$api" || true
   nginx -t && systemctl reload nginx || true
 fi
 if ((timer_active));then systemctl start "$timer" || true;fi
 rm -rf "$stage";exit "$rc"
}
trap rollback EXIT
cp -a "$base"/{fox_crawler,data,dist,tests,simulate.py,cobertura.py,library_import.py,fox_rag.py,model_web.py} "$stage/"
cp -r "$src/fox_archive" "$stage/"
for r in "${files[@]}";do install -m644 "$src/fox_crawler/$r" "$stage/fox_crawler/$r";done
for r in "${tests[@]}";do install -m644 "$src/tests/$r" "$stage/tests/$r";done
(cd "$stage" && PYTHONDONTWRITEBYTECODE=1 "$base/.venv/bin/python" -m unittest discover -s tests -q)
cp "$ask" "$stage/ask.conf";cp "$guild" "$stage/guild.conf"
python3 "$src/nginx_patch.py" "$stage/ask.conf" "$stage/guild.conf"
backup=$(mktemp -d /var/backups/fox-noc/history-XXXXXX);chmod 700 "$backup"
mkdir -p "$backup"/{fox_crawler,tests}
for r in "${files[@]}";do cp -a "$base/fox_crawler/$r" "$backup/fox_crawler/";done
for r in "${tests[@]}";do if [[ -e "$base/tests/$r" ]];then cp -a "$base/tests/$r" "$backup/tests/";fi;done
cp -a "$base/bin/fox-publish-feed" "$backup/publisher"
cp -a "$ask" "$backup/ask.conf";cp -a "$guild" "$backup/guild.conf"
if systemctl is-active --quiet "$timer";then timer_active=1;systemctl stop "$timer";fi
for i in {1..310};do
  if [[ $(systemctl show -p ActiveState --value "$tick") =~ ^(inactive|failed)$ ]];then break;fi
  sleep 1
done
[[ $(systemctl show -p ActiveState --value "$tick") =~ ^(inactive|failed)$ ]]
# Guard against concurrent configuration edits.
cmp "$ask" "$backup/ask.conf";cmp "$guild" "$backup/guild.conf"
(cd "$base" && sha256sum -c "$src/base.sha256" && sha256sum -c "$src/publisher.sha256")
(cd "$base" && (sha256sum -c "$src/worker-original.sha256" >/dev/null 2>&1 || sha256sum -c "$src/worker-bodhi.sha256"))
changed=1
cp -r "$stage/fox_archive" "$base/"
chown -R root:root "$base/fox_archive"
find "$base/fox_archive" -type d -exec chmod 755 {} +
find "$base/fox_archive" -type f -exec chmod 644 {} +
for r in "${files[@]}";do install -m644 "$stage/fox_crawler/$r" "$base/fox_crawler/$r";done
for r in "${tests[@]}";do install -m644 "$stage/tests/$r" "$base/tests/$r";done
install -m755 "$src/publish-feed.sh" "$base/bin/.fox-publish-feed.new"
mv -f "$base/bin/.fox-publish-feed.new" "$base/bin/fox-publish-feed"
install -m644 "$stage/ask.conf" "$ask";install -m644 "$stage/guild.conf" "$guild"
for u in "${units[@]}";do install -m644 "$src/$u" "/etc/systemd/system/$u";done
install -d -m755 -o fox-crawler -g fox-crawler "$state/archive"
restorecon -RF "$base/fox_archive" "$base/fox_crawler/"*.py "$base/tests/"*.py "$base/bin/fox-publish-feed" "$ask" "$guild" "$state/archive"
(cd "$base" && runuser -u fox-crawler -- env PYTHONDONTWRITEBYTECODE=1 FOX_STATE="$state" "$base/.venv/bin/python" -m fox_archive.archive init)
nginx -t
systemctl daemon-reload
systemctl restart "$api"
for i in {1..30};do
  if curl -fsS --max-time 3 http://127.0.0.1:8790/health >"$stage/health.json" 2>/dev/null;then break;fi
  sleep 1
done
python3 -c 'import json,sys;assert json.load(open(sys.argv[1]))["version"]=="0.2.21"' "$stage/health.json"
probe(){
  local url=$1 output=$2 code
  shift 2
  code=$(curl --noproxy '*' -4sS --max-time 20 -o "$output" -w '%{http_code}' "$@" "$url")
  echo "$url → HTTP $code"
  [[ "$code" == 200 ]]
}
# First verify the actual private API route, separately from Nginx.
probe http://127.0.0.1:8790/noc-archivo.json "$stage/backend.json"
probe http://127.0.0.1:8790/noc-archivo.html "$stage/backend.html"
systemctl reload nginx
# systemctl reload can return before Nginx workers adopt the new locations.
# Probe only loopback with the correct SNI, and wait for the route to go live.
probe_vhost(){
 local url=$1 output=$2 domain=$3 code=000
 for i in {1..15};do
   code=$(curl --noproxy '*' -4sS --connect-timeout 2 --max-time 5 -o "$output" -w '%{http_code}' --resolve "$domain:443:127.0.0.1" "$url" 2>/dev/null) || code=000
   if [[ "$code" == 200 ]];then echo "$url → HTTP 200 (intento $i)";return 0;fi
   sleep 2
 done
 echo "$url → HTTP $code después de esperar la recarga" >&2
 # Narrow diagnostics; no full configuration, credentials, or source data.
 nginx -T 2>&1 | grep -E 'configuration file .*fox[.]|server_name .*fox[.]|location = /noc-archivo[.]|proxy_pass http://127[.]0[.]0[.]1:8790/noc-archivo' || true
 systemctl show nginx -p MainPID -p ActiveState -p ExecReload --no-pager || true
 return 1
}
for domain in fox.ask-jeeves.pro fox.malapinta.es;do
 probe_vhost "https://$domain/noc-archivo.json" "$stage/$domain.json" "$domain"
 probe_vhost "https://$domain/noc-archivo.html" "$stage/$domain.html" "$domain"
done
python3 - "$stage" <<'PY'
import json,sys
from pathlib import Path
p=Path(sys.argv[1]);a=json.loads((p/'fox.ask-jeeves.pro.json').read_text());b=json.loads((p/'fox.malapinta.es.json').read_text())
assert a==b and a['schema']=='fox.archive.v1' and not a['sourceRights']['debian']['public']
print("ARCHIVO COMPARTIDO",a['totalDistinct'],'referencias públicas; Debian local')
PY
# Only after all checks; current service remains untouched except timer pause.
systemctl enable --now fox-history-tick.timer fox-history-export.timer
echo "FOX 0.2.21 ACTIVA · histórico progresivo; copia $backup"
