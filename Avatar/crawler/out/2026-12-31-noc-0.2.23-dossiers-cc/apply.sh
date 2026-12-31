#!/usr/bin/env bash
set -euo pipefail
[[ $(id -u) == 0 ]]
src=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
base=/opt/fox-ask-jeeves/0.2.0
api=fox-ask-jeeves-api.service
[[ -n "${SUDO_USER:-}" && "$SUDO_USER" != root ]]
operator=$SUDO_USER; uid=$(id -u "$operator")
userctl(){ runuser -u "$operator" -- env XDG_RUNTIME_DIR="/run/user/$uid" DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/$uid/bus" systemctl --user "$@"; }
mountpoint -q /srv
mountpoint -q /var/lib/fox-ask-jeeves
(cd "$src" && sha256sum -c MANIFEST.sha256)
v=$(curl -fsS --max-time 10 http://127.0.0.1:8790/health | python3 -c 'import sys,json;print(json.load(sys.stdin)["version"])')
if [[ "$v" == 0.2.23 ]];then echo 'FOX 0.2.23 ya instalada';exit 0;fi
[[ "$v" == 0.2.22 ]]
(cd "$base" && sha256sum -c "$src/base.sha256")
files=(fox_crawler/api.py fox_crawler/formative_trees.py fox_crawler/tag_cloud.py fox_crawler/git_feed.py bin/fox-publish-feed)
new=(fox_crawler/formative_dossiers.py fox_crawler/cc_edition.py tests/test_formative_dossiers.py tests/test_cc_edition.py)
for f in "${new[@]}";do [[ ! -e "$base/$f" ]];done
install -d -m700 /srv/fox-recovery/patches
stage=$(mktemp -d /srv/fox-recovery/patches/.dossier-stage-XXXXXX)
backup='';changed=0;active=();publisher_active=0
rollback(){
 rc=$?;trap - EXIT
 if ((rc && changed));then
   echo 'Revierte exclusivamente el código; los datos y Git no se alteran.' >&2
   for f in "${files[@]}";do cp -a "$backup/$f" "$base/$f";done
   for f in "${new[@]}";do rm -f "$base/$f";done
   restorecon -RF "$base/fox_crawler" "$base/bin" "$base/tests" || true
   systemctl restart "$api" || true
 fi
 for t in "${active[@]}";do systemctl start "$t" || true;done
 ((publisher_active==0)) || userctl start fox-git-publish.timer || true
 rm -rf -- "$stage"
 exit "$rc"
}
trap rollback EXIT
cp -a "$base"/{fox_crawler,fox_archive,data,dist,tests,simulate.py,cobertura.py,library_import.py,fox_rag.py,model_web.py,bin} "$stage/"
for f in "${files[@]}" "${new[@]}";do install -m644 "$src/$f" "$stage/$f";done
bash -n "$stage/bin/fox-publish-feed"
(cd "$stage" && PYTHONDONTWRITEBYTECODE=1 "$base/.venv/bin/python" -m unittest discover -s tests -q)
# Only code, no ingestion or schema change. Don't interrupt a publication underway.
for t in fox-git-export.timer fox-history-export.timer;do
 if systemctl is-active --quiet "$t";then active+=("$t");systemctl stop "$t";fi
done
if userctl is-active --quiet fox-git-publish.timer;then publisher_active=1;userctl stop fox-git-publish.timer;fi
for t in fox-git-export.service fox-history-export.service;do
 [[ $(systemctl show -p ActiveState --value "$t") =~ ^(inactive|failed)$ ]] || { echo "Publicación en curso: $t; repetir después." >&2;exit 1; }
done
[[ $(userctl show -p ActiveState --value fox-git-publish.service) =~ ^(inactive|failed)$ ]] || { echo 'Git en curso: repetir después.' >&2;exit 1; }
backup=$(mktemp -d /srv/fox-recovery/patches/dossier-XXXXXX);chmod 700 "$backup"
for f in "${files[@]}";do mkdir -p "$backup/$(dirname "$f")";cp -a "$base/$f" "$backup/$f";done
(cd "$base" && sha256sum -c "$src/base.sha256")
changed=1
for f in "${files[@]}" "${new[@]}";do
 mode=644;[[ "$f" != bin/* ]] || mode=755
 install -m"$mode" "$stage/$f" "$base/$f"
done
restorecon -RF "$base/fox_crawler" "$base/bin" "$base/tests"
systemctl restart "$api"
for i in {1..30};do
 if curl -fsS --max-time 3 http://127.0.0.1:8790/health >"$stage/health.json" 2>/dev/null;then break;fi
 sleep 1
done
python3 -c 'import json,sys;assert json.load(open(sys.argv[1]))["version"]=="0.2.23"' "$stage/health.json"
# Canonical discipline IDs are from the validated tree schema.
query='noc-formacion.json?discipline=analisis_riesgos&theme=remediacion'
curl -fsS --max-time 30 "http://127.0.0.1:8790/$query" >"$stage/dossier.json"
python3 - "$stage/dossier.json" <<'PY'
import json,sys
d=json.load(open(sys.argv[1]))['dossier'];assert d['schema']=='fox.formative-dossier.v1'
assert d['archiveCoverage']['indexed']>0
print('Dossier vivo:',d['theme'],len(d['recent']),len(d['historical']),len(d['bibliography']), 'muestras')
PY
for domain in fox.ask-jeeves.pro fox.malapinta.es;do
 for path in "$query" 'noc-etiquetas.json?tag=PostQuantum' 'noc-formacion.html?discipline=analisis_riesgos&theme=remediacion';do
  curl --noproxy '*' -4fsS --max-time 35 --resolve "$domain:443:127.0.0.1" "https://$domain/$path" -o /dev/null
  echo "$domain/$path HTTP 200"
 done
done
echo "FOX 0.2.23 ACTIVA · dossiers vivos y selector Git de edición; modo actual intacto · $backup"
