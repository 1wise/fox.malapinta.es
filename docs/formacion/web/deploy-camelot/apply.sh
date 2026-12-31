#!/usr/bin/env bash
# Install the same static edition under FOX and Guild; add links only.
set -Eeuo pipefail
[[ $(id -u) == 0 ]]
src=$(cd "$(dirname "$0")" && pwd)
pub=$(cd "$src/../public" && pwd)
base=/opt/fox-ask-jeeves/0.2.0
service=fox-ask-jeeves-api.service
mountpoint -q /srv
(cd "$src" && sha256sum -c MANIFEST.sha256)
(cd "$pub" && sha256sum -c SHA256SUMS)
(cd "$base" && sha256sum -c "$src/base.sha256")
ver=$(curl -fsS --max-time 10 http://127.0.0.1:8790/health | python3 -c 'import json,sys;print(json.load(sys.stdin)["version"])')
[[ "$ver" =~ ^0\.2\.(26|27)$ ]]
guild=$(realpath -e /srv/www/fox.malapinta.es/guild-native-current)
[[ "$guild" == /srv/www/fox.malapinta.es/* && -f "$guild/index.html" ]]
roots=("$base/dist" "$guild")
for root in "${roots[@]}";do [[ -d "$root" && ! -e "$root/catedra" && ! -L "$root/catedra" ]];done
install -d -m700 /srv/fox-recovery/patches
stage=$(mktemp -d /srv/fox-recovery/patches/.catedra-web-XXXXXX)
backup='';changed=0;created=()
files=(fox_crawler/formative_trees.py fox_crawler/live_views.py fox_crawler/observatory.py)
rollback(){
 rc=$?;trap - EXIT
 if ((rc && changed));then
  echo 'Revirtiendo los enlaces y el mapa nuevo; estado y partidas intactos.' >&2
  for f in "${files[@]}";do cp -a "$backup/$f" "$base/$f";done
  restorecon -RF "$base/fox_crawler" || true
  systemctl restart "$service" || true
 fi
 if ((rc));then for p in "${created[@]}";do rm -rf -- "$p";done;fi
 rm -rf -- "$stage";exit "$rc"
}
trap rollback EXIT
cp -a "$base"/{fox_crawler,fox_archive,data,dist,tests,simulate.py,cobertura.py,library_import.py,fox_rag.py,model_web.py,bin} "$stage/"
for f in "${files[@]}";do install -m644 "$src/$f" "$stage/$f";done
(cd "$stage" && PYTHONDONTWRITEBYTECODE=1 "$base/.venv/bin/python" -m unittest discover -s tests -q)
backup=$(mktemp -d /srv/fox-recovery/patches/catedra-web-XXXXXX);chmod 700 "$backup"
for f in "${files[@]}";do mkdir -p "$backup/$(dirname "$f")";cp -a "$base/$f" "$backup/$f";done
for root in "${roots[@]}";do
 install -d -m755 "$root/catedra";created+=("$root/catedra")
 for f in index.html guia.html mapa.json edicion.json SHA256SUMS;do install -m644 "$pub/$f" "$root/catedra/$f";done
 restorecon -RF "$root/catedra"
 (cd "$root/catedra" && sha256sum -c SHA256SUMS)
done
# Repeat base preflight immediately before committing code.
(cd "$base" && sha256sum -c "$src/base.sha256")
changed=1
for f in "${files[@]}";do install -m644 "$src/$f" "$base/$f.catedra-web-new";mv "$base/$f.catedra-web-new" "$base/$f";done
restorecon -RF "$base/fox_crawler"
systemctl restart "$service"
check(){
 local url=$1 dest=$2;shift 2
 for i in {1..15};do
  if curl --noproxy '*' -4fsS --max-time 15 "$@" "$url" >"$dest" 2>/dev/null;then return 0;fi
  sleep 1
 done
 return 1
}
check http://127.0.0.1:8790/health "$stage/health"
python3 - "$stage/health" "$ver" <<'PY'
import json,sys
assert json.load(open(sys.argv[1]))['version']==sys.argv[2]
PY
for domain in fox.ask-jeeves.pro fox.malapinta.es;do
 for f in index.html guia.html mapa.json edicion.json;do
  check "https://$domain/catedra/$f" "$stage/check" --resolve "$domain:443:127.0.0.1"
  cmp "$stage/check" "$pub/$f"
 done
 # Directory index must agree, not just explicit index.html.
 check "https://$domain/catedra/" "$stage/check" --resolve "$domain:443:127.0.0.1"
 cmp "$stage/check" "$pub/index.html"
 check "https://$domain/noc-formacion.html" "$stage/check" --resolve "$domain:443:127.0.0.1"
 grep -Fq 'href="/catedra/"' "$stage/check"
 echo "$domain/catedra/ · mapa, guía, JSON e índice comprobados"
done
echo "CÁTEDRA WEB V2 ACTIVA · FOX $ver intacta · copia $backup"
