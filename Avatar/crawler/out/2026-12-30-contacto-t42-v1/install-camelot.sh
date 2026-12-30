#!/usr/bin/env bash
set -euo pipefail
test "$(id -u)" = 0
src=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
base=/opt/fox-ask-jeeves/0.2.0
api=fox-ask-jeeves-api.service
(cd "$src" && sha256sum -c MANIFEST.sha256)
(cd "$base" && sha256sum -c "$src/fox/base.sha256")
test ! -e "$base/dist/contacto.html"
# El crawler y su timer permanecen intactos; sólo se sustituye la presentación.
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
cp -a "$base"/{fox_crawler,data,dist,tests,simulate.py,cobertura.py} "$stage/"
for f in api.py live_views.py observatory.py; do install -m644 "$src/fox/$f" "$stage/fox_crawler/$f"; done
install -m644 "$src/fox/contacto.html" "$stage/dist/contacto.html"
install -m644 "$src/fox/test_fox_contact.py" "$stage/tests/test_fox_contact.py"
(cd "$stage" && PYTHONDONTWRITEBYTECODE=1 "$base/.venv/bin/python" -m unittest discover -s tests -q)
backup=/var/backups/fox-noc/contacto-$(date +%Y%m%d-%H%M%S)
install -d -m700 "$backup"
cp -a "$base/fox_crawler/"{api.py,live_views.py,observatory.py} "$backup/"
rollback(){
  rc=$?
  trap - EXIT
  if ((rc)); then
    cp -a "$backup/"{api.py,live_views.py,observatory.py} "$base/fox_crawler/"
    rm -f "$base/dist/contacto.html"
    systemctl restart "$api" || true
  fi
  rm -rf "$stage"
  exit "$rc"
}
trap rollback EXIT
for f in api.py live_views.py observatory.py; do install -m644 "$src/fox/$f" "$base/fox_crawler/$f"; done
install -m644 "$src/fox/contacto.html" "$base/dist/contacto.html"
restorecon "$base/dist/contacto.html" "$base/fox_crawler/"{api.py,live_views.py,observatory.py}
systemctl restart "$api"
for i in {1..10}; do
  if curl -fsS --max-time 2 http://127.0.0.1:8790/health >/dev/null 2>&1; then break; fi
  sleep 1
done
curl -4fsS --resolve fox.ask-jeeves.pro:443:127.0.0.1 https://fox.ask-jeeves.pro/contacto.html | grep -q 'Formulario institucional T42'
curl -4fsS --resolve fox.ask-jeeves.pro:443:127.0.0.1 https://fox.ask-jeeves.pro/index.html | grep -q '/contacto.html'
echo 'FOX CONTACTO + GIT ACTIVOS · crawler y estado sin cambios'
