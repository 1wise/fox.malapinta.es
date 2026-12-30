#!/usr/bin/env bash
# Publisher is run by the repository operator, never by the crawler.
set -euo pipefail
[[ $# == 1 || $# == 2 ]]
checkout=$(realpath "$1")
action=${2:---prepare}
[[ "$action" == --prepare || "$action" == --publish ]]
[[ $(git -C "$checkout" branch --show-current) == datos/fox-observatorio ]]
origin=$(git -C "$checkout" remote get-url origin)
case "$origin" in git@github.com:1wise/fox.malapinta.es.git|git@github.com:1wise/fox.malapinta.es|https://github.com/1wise/fox.malapinta.es.git|https://github.com/1wise/fox.malapinta.es) ;; *) echo 'Origen no autorizado' >&2;exit 1;; esac
[[ -z $(git -C "$checkout" status --porcelain) ]] || { echo 'El checkout de datos contiene cambios sin confirmar' >&2;exit 1; }
root=/var/lib/fox-ask-jeeves/git-feed
snapshot=$(realpath "$root/current")
[[ "$snapshot" == "$root"/snapshot-* && -d "$snapshot" ]]
base=/opt/fox-ask-jeeves/0.2.0
verify(){ (cd "$base" && "$base/.venv/bin/python" -m fox_crawler.git_feed --verify "$1"); }
verify "$snapshot"
# Verify optional archive before touching the clean checkout. A failed historical
# export must not prevent publication of a valid live snapshot.
archroot=/var/lib/fox-ask-jeeves/archive/git
archived=''
archive_verify(){ (cd "$base" && "$base/.venv/bin/python" -m fox_archive.archive verify "$1" >/dev/null); }
if [[ -L "$archroot/current" ]]; then
 candidate=$(realpath "$archroot/current")
 if [[ "$candidate" == "$archroot"/snapshot-* && -d "$candidate" ]] && archive_verify "$candidate";then archived=$candidate
 else echo 'Archivo histórico no verificable; conserva última edición Git' >&2;fi
fi
# A scheduled publish always fetches first; never force pushes or merges.
git -C "$checkout" fetch origin datos/fox-observatorio
git -C "$checkout" merge --ff-only FETCH_HEAD
# Never include unrelated local commits in an automated push.
if git -C "$checkout" log --format= --name-only FETCH_HEAD..HEAD | grep -vE '^(feeds/fox-observatorio/current/.*|feeds/fox-archivo/current/.*|)$'; then
 echo 'Hay commits locales ajenos a la alimentación FOX' >&2;exit 1
fi
for p in "$checkout/feeds" "$checkout/feeds/fox-observatorio" "$checkout/feeds/fox-observatorio/current"; do
 [[ ! -L "$p" ]] || { echo 'Ruta de datos con enlace simbólico' >&2;exit 1; }
done
dest="$checkout/feeds/fox-observatorio/current"
mkdir -p "$dest"
# Only this generated subdirectory is synchronized; never touch code or editorial branch.
rsync -a --delete "$snapshot/" "$dest/"
verify "$dest"
git -C "$checkout" add -- feeds/fox-observatorio/current
# Optional immutable, public-safe historical shard snapshot, separate from live feed.
if [[ -n "$archived" ]]; then
 for p in "$checkout/feeds/fox-archivo" "$checkout/feeds/fox-archivo/current"; do
   [[ ! -L "$p" ]] || { echo 'Ruta de archivo con enlace simbólico' >&2;exit 1; }
 done
 adest="$checkout/feeds/fox-archivo/current"
 mkdir -p "$adest"
 rsync -a --delete "$archived/" "$adest/"
 archive_verify "$adest"
 git -C "$checkout" add -- feeds/fox-archivo/current
fi

if ! git -C "$checkout" diff --cached --quiet; then
 gen=$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["generatedAt"])' "$dest/manifest.json")
 git -C "$checkout" commit -m "FOX observatorio: instantánea $gen"
fi
if [[ "$action" == --publish ]]; then
 git -C "$checkout" push origin HEAD:refs/heads/datos/fox-observatorio
else
 echo 'Commit local preparado. Para publicar, ejecutar con --publish.'
fi
