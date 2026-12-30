#!/usr/bin/env bash
set -euo pipefail
test "$(id -u)" = 0
src=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
base=/opt/fox-ask-jeeves/0.2.0
api=fox-ask-jeeves-api.service
(cd "$src" && sha256sum -c MANIFEST.sha256)
contact=0
if (cd "$base" && sha256sum --status -c "$src/base-contacto.sha256"); then
  contact=1
elif (cd "$base" && sha256sum --status -c "$src/base-0.2.2.sha256") && [[ ! -e "$base/dist/contacto.html" ]]; then
  contact=0
else
  echo 'No coincide con 0.2.2 ni con el parche oficial de contacto. Detenido.' >&2; exit 1
fi
test ! -e "$base/fox_crawler/library.py"
test ! -e "$base/dist/biblioteca.json"
test ! -e "$base/library_import.py"
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
cp -a "$base"/{fox_crawler,data,dist,tests,simulate.py,cobertura.py} "$stage/"
for f in api.py live_views.py observatory.py library.py; do install -m644 "$src/$f" "$stage/fox_crawler/$f"; done
for f in contacto.html biblioteca.json; do install -m644 "$src/$f" "$stage/dist/$f"; done
install -m644 "$src/library_import.py" "$stage/"
install -m644 "$src/"{test_library.py,test_fox_contact.py} "$stage/tests/"
(cd "$stage" && PYTHONDONTWRITEBYTECODE=1 "$base/.venv/bin/python" -m unittest discover -s tests -q)
backup=/var/backups/fox-noc/biblioteca-$(date +%Y%m%d-%H%M%S)
install -d -m700 "$backup"
cp -a "$base/fox_crawler/"{api.py,live_views.py,observatory.py} "$backup/"
if ((contact)); then cp -a "$base/dist/contacto.html" "$backup/"; fi
rollback(){
  rc=$?
  trap - EXIT
  if ((rc)); then
    cp -a "$backup/"{api.py,live_views.py,observatory.py} "$base/fox_crawler/"
    if ((contact)); then cp -a "$backup/contacto.html" "$base/dist/contacto.html"; else rm -f "$base/dist/contacto.html"; fi
    rm -f "$base/fox_crawler/library.py" "$base/dist/biblioteca.json" "$base/library_import.py"
    systemctl restart "$api" || true
  fi
  rm -rf "$stage"
  exit "$rc"
}
trap rollback EXIT
for f in library.py observatory.py live_views.py api.py; do install -m644 "$src/$f" "$base/fox_crawler/$f"; done
for f in biblioteca.json contacto.html; do install -m644 "$src/$f" "$base/dist/$f"; done
install -m755 "$src/library_import.py" "$base/library_import.py"
restorecon "$base/fox_crawler/"{library.py,api.py,live_views.py,observatory.py} "$base/dist/"{biblioteca.json,contacto.html} "$base/library_import.py"
systemctl restart "$api"
for i in {1..10}; do
  if curl -fsS --max-time 2 http://127.0.0.1:8790/health >"$stage/health.json" 2>/dev/null; then break; fi
  sleep 1
done
python3 -c 'import json,sys;d=json.load(open(sys.argv[1]));assert d["version"]=="0.2.3";print("API 0.2.3 OK")' "$stage/health.json"
for page in biblioteca.html biblioteca-postquantum.html biblioteca-editor-ccn-cert.html biblioteca-editor-un-pact.html suscripciones.html contacto.html biblioteca.json observatorio.json; do
  curl -4fsS --resolve fox.ask-jeeves.pro:443:127.0.0.1 "https://fox.ask-jeeves.pro/$page" -o "$stage/check-$page"
  echo "$page OK"
done
grep -q 'PostQuantum' "$stage/check-biblioteca-postquantum.html"
grep -q 'Capítulo IV' "$stage/check-suscripciones.html"
grep -q 'Formulario institucional T42' "$stage/check-contacto.html"
python3 -c 'import json,sys;d=json.load(open(sys.argv[1])); print("Editores",len(d["publishers"]),"Canales",sum(len(p["channels"]) for p in d["publishers"]),"Referencias",sum(len(p["documents"]) for p in d["publishers"]))' "$stage/check-biblioteca.json"
python3 -c 'import json,sys;d=json.load(open(sys.argv[1]));print("Observatorio intacto: ",d["totalDistinct"],"referencias,",d.get("enrichedCount",0),"enriquecidas")' "$stage/check-observatorio.json"
echo "BIBLIOTECA, CAPÍTULO IV, POSTQUANTUM Y CONTACTO ACTIVOS · copia $backup"
