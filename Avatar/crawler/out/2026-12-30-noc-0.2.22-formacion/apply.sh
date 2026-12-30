#!/usr/bin/env bash
set -euo pipefail
[[ $(id -u) == 0 ]]
src=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
base=/opt/fox-ask-jeeves/0.2.0
state=/var/lib/fox-ask-jeeves
api=fox-ask-jeeves-api.service
models=fox-noc-models.service
timers=(fox-ask-jeeves-tick.timer fox-history-tick.timer)
ticks=(fox-ask-jeeves-tick.service fox-history-tick.service)
ask=/etc/nginx/conf.d/fox.ask-jeeves.pro.conf
mapfile -t gconfs < <(grep -lF 'root /srv/www/fox.malapinta.es/guild-native-current;' /etc/nginx/conf.d/*.conf || true)
[[ ${#gconfs[@]} == 1 ]];guild=${gconfs[0]}
[[ "$ask" != "$guild" ]]
(cd "$src" && sha256sum -c MANIFEST.sha256)
v=$(curl -fsS --max-time 10 http://127.0.0.1:8790/health | python3 -c 'import sys,json;print(json.load(sys.stdin)["version"])')
if [[ "$v" == 0.2.22 ]];then echo 'FOX 0.2.22 ya instalada';exit 0;fi
[[ "$v" == 0.2.21 ]]
(cd "$base" && sha256sum -c "$src/base.sha256")
files=(fox_crawler/api.py fox_crawler/observatory.py fox_crawler/guild_bridge.py fox_crawler/tag_engine.py fox_crawler/rag.py fox_crawler/live_views.py fox_archive/archive.py fox_archive/scheduler.py data/rag-tags-v1.3.json data/tag-rules.json)
new=(fox_crawler/formative_trees.py fox_crawler/tag_cloud.py fox_archive/archive_tags.py data/formative-trees-v1.json tests/test_formative_trees.py tests/test_archive_tags.py tests/test_tag_cloud.py)
for f in "${new[@]}";do [[ ! -e "$base/$f" ]];done
for u in fox-history-tags.service fox-history-tags.timer;do [[ ! -e "/etc/systemd/system/$u" ]];done
stage=$(mktemp -d);backup='';changed=0;active=();models_active=0
restore_timers(){ for t in "${active[@]}";do systemctl start "$t" || true;done; }
rollback(){
 rc=$?;trap - EXIT
 if ((rc && changed));then
   echo 'Revirtiendo código y Nginx; se conservan los índices/documentos' >&2
   systemctl disable --now fox-history-tags.timer 2>/dev/null || true
   rm -f /etc/systemd/system/fox-history-tags.service /etc/systemd/system/fox-history-tags.timer
   systemctl daemon-reload || true
   for f in "${files[@]}";do cp -a "$backup/$f" "$base/$f";done
   for f in "${new[@]}";do rm -f "$base/$f";done
   cp -a "$backup/ask.conf" "$ask";cp -a "$backup/guild.conf" "$guild"
   restorecon "$ask" "$guild" "$base/fox_crawler/"*.py "$base/fox_archive/"*.py "$base/data/"*.json || true
   systemctl restart "$api" || true
   if ((models_active));then systemctl restart "$models" || true;fi
   nginx -t && systemctl reload nginx || true
 fi
 restore_timers
 rm -rf "$stage";exit "$rc"
}
trap rollback EXIT
cp -a "$base"/{fox_crawler,fox_archive,data,dist,tests,simulate.py,cobertura.py,library_import.py,fox_rag.py,model_web.py} "$stage/"
for f in "${files[@]}" "${new[@]}";do install -m644 "$src/$f" "$stage/$f";done
(cd "$stage" && PYTHONDONTWRITEBYTECODE=1 "$base/.venv/bin/python" -m unittest discover -s tests -q)
cp "$ask" "$stage/ask.original";cp "$guild" "$stage/guild.original"
cp "$stage/ask.original" "$stage/ask.conf";cp "$stage/guild.original" "$stage/guild.conf"
python3 "$src/nginx_patch.py" "$stage/ask.conf" "$stage/guild.conf"
# Validate existing timers, and let in-flight official source requests complete.
for t in "${timers[@]}";do if systemctl is-active --quiet "$t";then active+=("$t");systemctl stop "$t";fi;done
systemctl is-active --quiet "$models" && models_active=1
for i in {1..310};do
 idle=1;for t in "${ticks[@]}";do if ! [[ $(systemctl show -p ActiveState --value "$t") =~ ^(inactive|failed)$ ]];then idle=0;fi;done
 ((idle)) && break
 sleep 1
done
for t in "${ticks[@]}";do
 [[ $(systemctl show -p ActiveState --value "$t") =~ ^(inactive|failed)$ ]] || { echo "Queda una consulta en curso ($t); no se interrumpe. Repetir después." >&2;exit 1; }
done
backup=$(mktemp -d /var/backups/fox-noc/formation-XXXXXX);chmod 700 "$backup"
for f in "${files[@]}";do mkdir -p "$backup/$(dirname "$f")";cp -a "$base/$f" "$backup/$f";done
cp -a "$ask" "$backup/ask.conf";cp -a "$guild" "$backup/guild.conf"
# Nginx prepared from exact source; reject concurrent edits.
cmp "$ask" "$stage/ask.original";cmp "$guild" "$stage/guild.original"
(cd "$base" && sha256sum -c "$src/base.sha256")
changed=1
for f in "${files[@]}" "${new[@]}";do install -m644 "$stage/$f" "$base/$f";done
install -m644 "$stage/ask.conf" "$ask";install -m644 "$stage/guild.conf" "$guild"
for u in fox-history-tags.service fox-history-tags.timer;do install -m644 "$src/$u" "/etc/systemd/system/$u";done
systemctl daemon-reload
restorecon -RF "$base/fox_crawler" "$base/fox_archive" "$base/data" "$base/tests" "$ask" "$guild"
# Bounded first tag batch; all later batches occur in the existing historical worker.
(cd "$base" && runuser -u fox-crawler -- env PYTHONDONTWRITEBYTECODE=1 FOX_STATE="$state" "$base/.venv/bin/python" -c 'from fox_archive import archive as a; from fox_archive import archive_tags as t; from contextlib import ExitStack; stack=ExitStack(); c=stack.enter_context(a.db()); print("Primer lote de tags:",t.backfill(c)); stack.close()')
nginx -t
systemctl restart "$api"
for i in {1..30};do
 if curl -fsS --max-time 3 http://127.0.0.1:8790/health >"$stage/health.json" 2>/dev/null;then break;fi
 sleep 1
done
python3 -c 'import json,sys;assert json.load(open(sys.argv[1]))["version"]=="0.2.22"' "$stage/health.json"
for p in noc-formacion.html noc-formacion.json noc-etiquetas.html noc-etiquetas.json;do
 curl --noproxy '*' -4fsS --max-time 20 "http://127.0.0.1:8790/$p" >"$stage/backend-$p"
done
systemctl reload nginx
probe(){
 local url=$1 output=$2 domain=$3 code=000
 for i in {1..15};do
  code=$(curl --noproxy '*' -4sS --connect-timeout 2 --max-time 20 -o "$output" -w '%{http_code}' --resolve "$domain:443:127.0.0.1" "$url" 2>/dev/null) || code=000
  if [[ "$code" == 200 ]];then echo "$url → HTTP 200";return 0;fi
  sleep 2
 done
 echo "$url → HTTP $code";return 1
}
for d in fox.ask-jeeves.pro fox.malapinta.es;do
 for p in noc-formacion.html noc-formacion.json noc-etiquetas.html noc-etiquetas.json;do
  probe "https://$d/$p" "$stage/$d-$p" "$d"
  sleep 1
 done
done
python3 - "$stage" <<'PY'
import json,sys
from pathlib import Path
p=Path(sys.argv[1])
for n in ('noc-formacion.json','noc-etiquetas.json'):
 a=json.load(open(p/('fox.ask-jeeves.pro-'+n)));b=json.load(open(p/('fox.malapinta.es-'+n)))
 assert a==b
 if n=='noc-formacion.json':
  leaves=[x for d in a['roots'] for t in d['themes'] for x in t['leaves']]
  assert len(leaves)==144 and len({x[k]['code'] for x in leaves for k in ('alert','maintenance')})==288
  print('ÁRBOLES:',len(a['roots']),'disciplinas;',len(leaves),'itinerarios')
 else:print('NUBE:',len(a['tags']),'etiquetas; histórico indexado:',a['coverage']['archiveIndexed'])
PY
if ((models_active));then systemctl restart "$models";fi
systemctl enable --now fox-history-tags.timer
echo "FOX 0.2.22 ACTIVA · árboles formativos y nube común; copia $backup"
