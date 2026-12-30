#!/usr/bin/env bash
set -euo pipefail
[[ $(id -u) == 0 ]]
src=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
base=/opt/fox-ask-jeeves/0.2.0
(cd "$src" && sha256sum -c MANIFEST.sha256)
v=$(curl -fsS --max-time 10 http://127.0.0.1:8790/health | python3 -c 'import sys,json;print(json.load(sys.stdin)["version"])')
[[ "$v" == 0.2.18 || "$v" == 0.2.19 ]]
# No API restart, no existing crawler timer change. Test from disposable source tree.
stage=$(mktemp -d);trap 'rm -rf "$stage"' EXIT
cp -a "$base"/{fox_crawler,data,dist,tests,simulate.py,cobertura.py,library_import.py,fox_rag.py,model_web.py} "$stage/"
install -m644 "$src/git_feed.py" "$stage/fox_crawler/git_feed.py"
install -m644 "$src/test_git_feed.py" "$stage/tests/test_git_feed.py"
(cd "$stage" && PYTHONDONTWRITEBYTECODE=1 "$base/.venv/bin/python" -m unittest discover -s tests -q)
for f in "$base/fox_crawler/git_feed.py" "$base/bin/fox-publish-feed" "$base/tests/test_git_feed.py" /etc/systemd/system/fox-git-export.service /etc/systemd/system/fox-git-export.timer; do
 [[ ! -e "$f" ]] || { echo "Ya existe $f; no se sobrescribe." >&2;exit 1; }
done
rollback(){
 rc=$?;trap - EXIT
 if ((rc)); then
   systemctl disable --now fox-git-export.timer 2>/dev/null || true
   rm -f "$base/fox_crawler/git_feed.py" "$base/tests/test_git_feed.py" "$base/bin/fox-publish-feed" /etc/systemd/system/fox-git-export.service /etc/systemd/system/fox-git-export.timer
   systemctl daemon-reload || true
 fi
 rm -rf "$stage"
 exit "$rc"
}
trap rollback EXIT
install -d -m755 "$base/bin"
install -d -o fox-crawler -g fox-crawler -m755 /var/lib/fox-ask-jeeves/git-feed
install -m644 "$src/git_feed.py" "$base/fox_crawler/git_feed.py"
install -m644 "$src/test_git_feed.py" "$base/tests/test_git_feed.py"
install -m755 "$src/publish-feed.sh" "$base/bin/fox-publish-feed"
install -m644 "$src/fox-git-export.service" /etc/systemd/system/fox-git-export.service
install -m644 "$src/fox-git-export.timer" /etc/systemd/system/fox-git-export.timer
restorecon -RF "$base/bin" "$base/fox_crawler/git_feed.py" "$base/tests/test_git_feed.py" /var/lib/fox-ask-jeeves/git-feed /etc/systemd/system/fox-git-export.service /etc/systemd/system/fox-git-export.timer
systemctl daemon-reload
systemctl start fox-git-export.service
systemctl enable --now fox-git-export.timer
echo "FOX GIT · EXPORTACIÓN LOCAL ACTIVA; publicación externa sólo al configurar operador Git"
