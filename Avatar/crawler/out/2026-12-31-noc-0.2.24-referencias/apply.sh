#!/usr/bin/env bash
set -euo pipefail
[[ $(id -u) == 0 ]]
src=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
base=/opt/fox-ask-jeeves/0.2.0
api=fox-ask-jeeves-api.service
state=/var/lib/fox-ask-jeeves
ask=/etc/nginx/conf.d/fox.ask-jeeves.pro.conf
mapfile -t gconfs < <(grep -lF 'root /srv/www/fox.malapinta.es/guild-native-current;' /etc/nginx/conf.d/*.conf || true)
[[ ${#gconfs[@]} == 1 ]];guild=${gconfs[0]}
[[ "$ask" != "$guild" && -n "${SUDO_USER:-}" && "$SUDO_USER" != root ]]
operator=$SUDO_USER;uid=$(id -u "$operator")
userctl(){ runuser -u "$operator" -- env XDG_RUNTIME_DIR="/run/user/$uid" DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/$uid/bus" systemctl --user "$@"; }
mountpoint -q /srv
mountpoint -q "$state"
(cd "$src" && sha256sum -c MANIFEST.sha256)
v=$(curl -fsS --max-time 10 http://127.0.0.1:8790/health | python3 -c 'import sys,json;print(json.load(sys.stdin)["version"])')
if [[ "$v" == 0.2.24 ]];then echo 'FOX 0.2.24 ya instalada';exit 0;fi
[[ "$v" == 0.2.23 ]]
(cd "$base" && sha256sum -c "$src/base.sha256")
files=(fox_crawler/api.py fox_crawler/observatory.py fox_crawler/tag_cloud.py fox_crawler/git_feed.py fox_archive/archive.py tests/test_observatory.py)
new=(fox_crawler/reference_graph.py fox_crawler/reference_cache.py tests/test_reference_graph.py)
units=(fox-reference-index.service fox-reference-index.timer fox-reference-cache.service fox-reference-cache.timer)
for f in "${new[@]}";do [[ ! -e "$base/$f" ]];done
for u in "${units[@]}";do [[ ! -e "/etc/systemd/system/$u" ]];done
install -d -m700 /srv/fox-recovery/patches
stage=$(mktemp -d /srv/fox-recovery/patches/.refs-stage-XXXXXX)
backup='';changed=0;active=();publisher_active=0
rollback(){
 rc=$?;trap - EXIT
 if ((rc && changed));then
   echo 'Revierte código y Nginx; conserva los datos e índices derivados.' >&2
   systemctl disable --now fox-reference-index.timer fox-reference-cache.timer || true
   for u in "${units[@]}";do rm -f "/etc/systemd/system/$u";done
   for f in "${files[@]}";do cp -a "$backup/$f" "$base/$f";done
   for f in "${new[@]}";do rm -f "$base/$f";done
   cp -a "$backup/ask.conf" "$ask";cp -a "$backup/guild.conf" "$guild"
   restorecon -RF "$base/fox_crawler" "$base/fox_archive" "$base/tests" "$ask" "$guild" || true
   systemctl daemon-reload || true
   systemctl restart "$api" || true
   nginx -t && systemctl reload nginx || true
 fi
 for t in "${active[@]}";do systemctl start "$t" || true;done
 ((publisher_active==0)) || userctl start fox-git-publish.timer || true
 rm -rf -- "$stage";exit "$rc"
}
trap rollback EXIT
cp -a "$base"/{fox_crawler,fox_archive,data,dist,tests,simulate.py,cobertura.py,library_import.py,fox_rag.py,model_web.py,bin} "$stage/"
for f in "${files[@]}" "${new[@]}";do install -m644 "$src/$f" "$stage/$f";done
(cd "$stage" && PYTHONDONTWRITEBYTECODE=1 "$base/.venv/bin/python" -m unittest discover -s tests -q)
cp "$ask" "$stage/ask.original";cp "$guild" "$stage/guild.original"
cp "$stage/ask.original" "$stage/ask.conf";cp "$stage/guild.original" "$stage/guild.conf"
python3 "$src/nginx_patch.py" "$stage/ask.conf" "$stage/guild.conf"
# Avoid changing the factual exporter while its publication is running.
for t in fox-git-export.timer;do
 if systemctl is-active --quiet "$t";then active+=("$t");systemctl stop "$t";fi
done
if userctl is-active --quiet fox-git-publish.timer;then publisher_active=1;userctl stop fox-git-publish.timer;fi
[[ $(systemctl show -p ActiveState --value fox-git-export.service) =~ ^(inactive|failed)$ ]]
[[ $(userctl show -p ActiveState --value fox-git-publish.service) =~ ^(inactive|failed)$ ]] || { echo 'Publicación Git en curso; repetir después.' >&2;exit 1; }
backup=$(mktemp -d /srv/fox-recovery/patches/refs-XXXXXX);chmod 700 "$backup"
for f in "${files[@]}";do mkdir -p "$backup/$(dirname "$f")";cp -a "$base/$f" "$backup/$f";done
cp -a "$ask" "$backup/ask.conf";cp -a "$guild" "$backup/guild.conf"
cmp "$ask" "$stage/ask.original";cmp "$guild" "$stage/guild.original"
(cd "$base" && sha256sum -c "$src/base.sha256")
changed=1
for f in "${files[@]}" "${new[@]}";do install -m644 "$stage/$f" "$base/$f";done
install -m644 "$stage/ask.conf" "$ask";install -m644 "$stage/guild.conf" "$guild"
for u in "${units[@]}";do install -m644 "$src/deploy/$u" "/etc/systemd/system/$u";done
systemctl daemon-reload
restorecon -RF "$base/fox_crawler" "$base/fox_archive" "$base/tests" "$ask" "$guild"
nginx -t
systemctl restart "$api"
for i in {1..30};do
 if curl -fsS --max-time 3 http://127.0.0.1:8790/health >"$stage/health.json" 2>/dev/null;then break;fi
 sleep 1
done
python3 -c 'import json,sys;assert json.load(open(sys.argv[1]))["version"]=="0.2.24"' "$stage/health.json"
# Bounded first LOCAL batch; no remote source requests until an explicit queued CWE.
systemctl start fox-reference-index.service
curl -fsS --max-time 20 'http://127.0.0.1:8790/noc-referencia.json?ref=CWE-252' >"$stage/reference.json"
python3 - "$stage/reference.json" <<'PY'
import json,sys
d=json.load(open(sys.argv[1]));assert d['schema']=='fox.reference-graph.v1' and d['reference']=='CWE-252'
assert d['historical']['available'];print('Índice referencias inicial:',d['historical']['indexed'],'/',d['historical']['public'])
PY
systemctl reload nginx
for domain in fox.ask-jeeves.pro fox.malapinta.es;do
 for path in 'noc-referencia.html' 'noc-referencia.json?ref=CWE-252' 'noc-referencia.json?ref=CVSS-4.0:9.2';do
  ok=0
  for i in {1..15};do
   if curl --noproxy '*' -4fsS --max-time 25 --resolve "$domain:443:127.0.0.1" "https://$domain/$path" -o /dev/null;then ok=1;break;fi
   sleep 2
  done
  [[ "$ok" == 1 ]];echo "$domain/$path HTTP 200"
 done
done
systemctl enable --now fox-reference-index.timer fox-reference-cache.timer
echo "FOX 0.2.24 ACTIVA · referencias cruzadas, tendencias e índice progresivo; copia $backup"
