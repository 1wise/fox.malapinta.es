#!/usr/bin/env bash
set -euo pipefail
[[ $(id -u) == 0 ]]
src=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
base=/opt/fox-ask-jeeves/0.2.0
state=/var/lib/fox-ask-jeeves
api=fox-ask-jeeves-api.service
models=fox-noc-models.service
unit=fox-bugzilla-cache.service
mountpoint -q /srv
mountpoint -q "$state"
(cd "$src" && sha256sum -c MANIFEST.sha256)
v=$(curl -fsS --max-time 10 http://127.0.0.1:8790/health | python3 -c 'import json,sys;print(json.load(sys.stdin)["version"])')
if [[ "$v" == 0.2.26 ]];then echo 'FOX 0.2.26 ya instalada';exit 0;fi
[[ "$v" == 0.2.25 ]]
(cd "$base" && sha256sum -c "$src/base.sha256")
files=(fox_crawler/api.py fox_crawler/reference_graph.py fox_crawler/rag.py fox_crawler/formative_dossiers.py fox_crawler/bugzilla_cache.py fox_crawler/worker.py fox_crawler/observatory.py)
new=(fox_crawler/tracker_ids.py fox_crawler/debian_bts.py fox_crawler/alpine_issues.py tests/test_debian_bts.py tests/test_alpine_issues.py tests/test_trackers.py)
for f in "${new[@]}";do [[ ! -e "$base/$f" ]];done
[[ -e /etc/systemd/system/$unit ]]
install -d -m700 /srv/fox-recovery/patches
stage=$(mktemp -d /srv/fox-recovery/patches/.trackers-stage-XXXXXX)
backup='';changed=0;models_active=0
timers=(fox-ask-jeeves-tick.timer fox-bugzilla-cache.timer)
paused=()
systemctl is-active --quiet "$models" && models_active=1 || true
rollback(){
  rc=$?;trap - EXIT
  if ((rc && changed));then
    echo 'Revirtiendo código y unidad; conservando todas las bases y colas.' >&2
    for f in "${files[@]}";do cp -a "$backup/$f" "$base/$f";done
    for f in "${new[@]}";do rm -f "$base/$f";done
    cp -a "$backup/$unit" "/etc/systemd/system/$unit"
    restorecon -RF "$base/fox_crawler" "$base/tests" "/etc/systemd/system/$unit" || true
    systemctl daemon-reload || true
    systemctl restart "$api" || true
    ((models_active==0)) || systemctl restart "$models" || true
  fi
  for t in "${paused[@]}";do systemctl start "$t" || true;done
  rm -rf -- "$stage";exit "$rc"
}
trap rollback EXIT
cp -a "$base"/{fox_crawler,fox_archive,data,dist,tests,simulate.py,cobertura.py,library_import.py,fox_rag.py,model_web.py,bin} "$stage/"
for f in "${files[@]}" "${new[@]}";do install -m644 "$src/$f" "$stage/$f";done
(cd "$stage" && PYTHONDONTWRITEBYTECODE=1 "$base/.venv/bin/python" -m unittest discover -s tests -q)
for t in "${timers[@]}";do
  if systemctl is-active --quiet "$t";then paused+=("$t");systemctl stop "$t";fi
done
for svc in fox-ask-jeeves-tick.service "$unit";do
  for i in {1..60};do
    [[ $(systemctl show -p ActiveState --value "$svc") =~ ^(inactive|failed)$ ]] && break
    sleep 1
  done
  [[ $(systemctl show -p ActiveState --value "$svc") =~ ^(inactive|failed)$ ]]
done
backup=$(mktemp -d /srv/fox-recovery/patches/trackers-XXXXXX);chmod 700 "$backup"
for f in "${files[@]}";do mkdir -p "$backup/$(dirname "$f")";cp -a "$base/$f" "$backup/$f";done
cp -a "/etc/systemd/system/$unit" "$backup/$unit"
(cd "$base" && sha256sum -c "$src/base.sha256")
changed=1
for f in "${files[@]}" "${new[@]}";do
  install -m644 "$stage/$f" "$base/$f.fox26-new"
  mv -f "$base/$f.fox26-new" "$base/$f"
done
install -m644 "$src/deploy/$unit" "/etc/systemd/system/$unit"
restorecon -RF "$base/fox_crawler" "$base/tests" "/etc/systemd/system/$unit"
systemctl daemon-reload
systemctl restart "$api"
for i in {1..30};do
  if curl -fsS --max-time 3 http://127.0.0.1:8790/health >"$stage/health.json" 2>/dev/null;then break;fi
  sleep 1
done
python3 -c 'import json,sys;assert json.load(open(sys.argv[1]))["version"]=="0.2.26"' "$stage/health.json"
if ((models_active));then
  systemctl restart "$models"
  ok=0
  for i in {1..20};do
    if curl -fsS --max-time 3 http://127.0.0.1:8793/consultar-rag.html >"$stage/models.html" 2>/dev/null && grep -q 'value="bugzilla"' "$stage/models.html";then ok=1;break;fi
    sleep 1
  done
  [[ "$ok" == 1 ]]
fi
for domain in fox.ask-jeeves.pro fox.malapinta.es;do
  for path in 'noc-referencia.json' 'noc-referencia.json?ref=DEBIAN-BUG-123' 'noc-referencia.json?ref=ALPINE-APORTS-17571';do
    curl --noproxy '*' -4fsS --max-time 30 --resolve "$domain:443:127.0.0.1" "https://$domain/$path" >"$stage/test.json"
    python3 - "$stage/test.json" "$path" <<'PY'
import json,sys
d=json.load(open(sys.argv[1]))
if '?' in sys.argv[2]:
    assert d['reference']==sys.argv[2].split('=')[1] and 'bugzilla' in d
else:
    assert 'topDebianBTS' in d['observatory'] and 'topAlpineAports' in d['observatory']
PY
    echo "$domain/$path HTTP 200"
  done
done
# Public GET only; no ticket automatically requested during deployment.
echo "FOX 0.2.26 ACTIVA · Fedora / Debian BTS / Alpine Aports; copia $backup"
