#!/usr/bin/env bash
set -euo pipefail
[[ $(id -u) == 0 ]]
src=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
base=/opt/fox-ask-jeeves/0.2.0
timer=fox-ask-jeeves-tick.timer
tick=fox-ask-jeeves-tick.service
(cd "$src" && sha256sum -c MANIFEST.sha256)
if (cd "$base" && sha256sum -c "$src/candidate.sha256" >/dev/null 2>&1); then echo 'Corrección Bodhi ya instalada'; exit 0; fi
(cd "$base" && sha256sum -c "$src/base.sha256")
stage=$(mktemp -d)
active=0; changed=0; backup=''
finish(){
  rc=$?; trap - EXIT
  if ((rc && changed)); then cp -a "$backup/worker.py" "$base/fox_crawler/worker.py"; restorecon "$base/fox_crawler/worker.py" || true; fi
  if ((active)); then systemctl start "$timer" || true; fi
  rm -rf "$stage"
  exit "$rc"
}
trap finish EXIT
cp -a "$base"/{fox_crawler,data,dist,tests,simulate.py,cobertura.py,library_import.py,fox_rag.py,model_web.py} "$stage/"
# Exact preimage, no dependency on the patch package.
python3 - "$stage/fox_crawler/worker.py" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1]); s=p.read_text()
old="bodhi_more=sid=='fedora-security' and bodhi and bodhi['next_page']<=bodhi['pages'] and row['status']=='ok'"
new="""# Upgrade from the legacy first-page sampler: initialize the cursor
        # when its last_head is missing, without waiting an additional day.
        # For transient errors back off before retrying the same page; provider
        # pauses (403/429) and the shared provider interval remain authoritative.
        bodhi_pending=sid=='fedora-security' and bodhi and (bodhi['last_head'] is None or bodhi['next_page']<=bodhi['pages'])
        bodhi_more=bodhi_pending and row['status']=='ok'
        bodhi_retry=bodhi_pending and (row['status'] in ('error','reserved') or (row['status']=='http-error' and str(row['detail']) in ('408','500','502','503','504'))) and row['last_attempt'] is not None and now-row['last_attempt']>=1800"""
assert s.count(old)==1
s=s.replace(old,new).replace("not bodhi_more and not transient_nvd","not bodhi_more and not bodhi_retry and not transient_nvd")
p.write_text(s)
PY
(cd "$stage" && sha256sum -c "$src/candidate.sha256")
cp "$src/test_bodhi_resume.py" "$stage/tests/"
(cd "$stage" && PYTHONDONTWRITEBYTECODE=1 "$base/.venv/bin/python" -m unittest discover -s tests -q)
if systemctl is-active --quiet "$timer"; then active=1; systemctl stop "$timer"; fi
for i in {1..310}; do
  if [[ $(systemctl show -p ActiveState --value "$tick") =~ ^(inactive|failed)$ ]]; then break; fi
  sleep 1
done
[[ $(systemctl show -p ActiveState --value "$tick") =~ ^(inactive|failed)$ ]]
(cd "$base" && sha256sum -c "$src/base.sha256")
backup=$(mktemp -d /var/backups/fox-noc/bodhi-history-XXXXXX)
chmod 700 "$backup"; cp -a "$base/fox_crawler/worker.py" "$backup/"
changed=1
install -m644 "$stage/fox_crawler/worker.py" "$base/fox_crawler/worker.py"
restorecon "$base/fox_crawler/worker.py"
(cd "$base" && sha256sum -c "$src/candidate.sha256")
echo "BODHI HISTÓRICO REANUDABLE · copia: $backup"
