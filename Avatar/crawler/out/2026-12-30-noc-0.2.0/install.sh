#!/usr/bin/env bash
# First install only. Does not modify Nginx, DNS, certificates, existing services or firewall.
set -euo pipefail
test "$(id -u)" -eq 0 || { echo "Ejecutar con sudo"; exit 1; }
pilot=0
case "${1:-}" in
    "") ;;
    --pilot) pilot=1 ;;
    *) echo "Uso: sudo ./install.sh [--pilot]"; exit 2 ;;
esac
test "$#" -le 1
src=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
dst=/opt/fox-ask-jeeves/0.2.0
units=(fox-ask-jeeves-api.service fox-ask-jeeves-tick.service fox-ask-jeeves-tick.timer)
for x in python3 systemctl ss runuser; do command -v "$x" >/dev/null || { echo "Falta $x"; exit 1; }; done
test ! -e "$dst" || { echo "La release ya existe; no se sobreescribe"; exit 1; }
test ! -e /etc/fox-ask-jeeves/config.json || { echo "Ya existe configuración; no se sobreescribe"; exit 1; }
test ! -e /var/lib/fox-ask-jeeves || { echo "Ya existe estado; no se sobreescribe"; exit 1; }
if getent passwd fox-crawler >/dev/null || getent group fox-crawler >/dev/null; then echo "Cuenta o grupo fox-crawler existente; revisar antes de instalar"; exit 1; fi
test ! -e /usr/local/sbin/fox-noc || { echo "fox-noc ya existe"; exit 1; }
for u in "${units[@]}"; do test ! -e "/etc/systemd/system/$u" || { echo "Unidad existente: $u"; exit 1; }; done
if ss -H -ltn 'sport = :8790' | grep -q .; then echo "Puerto 8790 ocupado"; exit 1; fi
tmp=$(mktemp -d /opt/fox-ask-jeeves-stage.XXXXXX)
trap 'rm -rf "$tmp"' EXIT
cp -a "$src"/fox_crawler "$src"/data "$src"/dist "$src"/requirements.txt "$src"/deploy "$src"/tests "$src"/simulate.py "$src"/cobertura.py "$tmp/"
# Install dependencies before system changes; no Composer plugins/scripts.
python3 -m venv "$tmp/.venv"
"$tmp/.venv/bin/python" -m pip install --disable-pip-version-check -r "$tmp/requirements.txt"
(cd "$tmp" && "$tmp/.venv/bin/python" simulate.py)
(cd "$tmp" && "$tmp/.venv/bin/python" -c 'from fox_crawler.worker import verify_registry; verify_registry()')
# venv shebangs/activation scripts may mention the staging path; all units use its Python directly.
useradd --system --user-group --home-dir /var/lib/fox-ask-jeeves --shell /sbin/nologin fox-crawler
install -d -m 755 /opt/fox-ask-jeeves /etc/fox-ask-jeeves
mv "$tmp" "$dst"
chown -R root:root "$dst"
chmod 755 "$dst"
install -o root -g fox-crawler -m 640 "$dst/data/config.json" /etc/fox-ask-jeeves/config.json
if ((pilot)); then
  python3 - <<'INNERPY'
import json
from pathlib import Path
p=Path('/etc/fox-ask-jeeves/config.json')
d=json.loads(p.read_text());d['enabledSources']=['fr-cert-avis','fr-cert-recommandations'];p.write_text(json.dumps(d,indent=2)+'\n')
INNERPY
fi
install -d -o fox-crawler -g fox-crawler -m 755 /var/lib/fox-ask-jeeves
install -m 755 "$dst/deploy/fox-noc" /usr/local/sbin/fox-noc
umask 077
/usr/local/sbin/fox-noc init >/dev/null
for u in "${units[@]}"; do install -m 644 "$dst/deploy/$u" "/etc/systemd/system/$u"; done
systemctl daemon-reload
systemctl enable --now fox-ask-jeeves-api.service
systemctl enable --now fox-ask-jeeves-tick.timer
if ((pilot)); then systemctl start fox-ask-jeeves-tick.service; echo "FOX CRAWLER INSTALADO (dos RSS públicos CERT-FR habilitados; sólo metadatos)."; else echo "FOX CRAWLER INSTALADO (sin fuentes activadas)."; fi
echo "API: http://127.0.0.1:8790/health; timer: fox-ask-jeeves-tick.timer"
