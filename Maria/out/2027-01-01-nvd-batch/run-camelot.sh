#!/usr/bin/env bash
# Maria / T42: run only verified NVD snapshot, isolated under /srv; no service calls or Git branch changes.
set -euo pipefail
[[ $# -ge 2 ]] || { echo "Uso: bash run-camelot.sh REPO /srv/DIRECTORIO [YYYY/NNNNNN ...]" >&2; exit 2; }
repo=$(realpath "$1"); work=$(realpath -m "$2"); shift 2
case "$work" in /srv/*) ;; *) echo "El área de trabajo debe estar bajo /srv" >&2; exit 2;; esac
[[ $(id -u) != 0 ]] || { echo "Ejecutar con enki, no root" >&2; exit 2; }
git -C "$repo" rev-parse --git-dir >/dev/null
here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
mkdir -p "$work"
exec 9>"$work/.lock"; flock -n 9 || { echo "Otra ejecución usa esta área" >&2; exit 3; }
cut=4faa9fe030c6d92729d692ab149356c6245863a9
contract=d82aa695783cdb81fcb157e82bd316b5d5de483f
engine=f1a8688c2a824b463b7da5f24e929b14678aa0cd
arch=feeds/fox-archivo/current
cprefix=Avatar/crawler/out/2026-12-31-noc-0.2.29-hardware
eprefix=Ei/out/2027-01-01-auditoria-nvd
stage="$work/repro/Ei/out/2027-01-01-auditoria-nvd"
for c in "$cut" "$contract" "$engine"; do
 if ! git -C "$repo" cat-file -e "$c^{commit}" 2>/dev/null; then
   git -C "$repo" fetch --no-tags origin "$c"
   git -C "$repo" cat-file -e "$c^{commit}"
 fi
done
get() {
 local rev=$1 path=$2 dest=$3 expected=$4 tmp
 mkdir -p "$(dirname "$dest")"
 if [[ -e "$dest" ]]; then printf '%s  %s\n' "$expected" "$dest" | sha256sum -c --status; return; fi
 tmp=$(mktemp "${dest}.partial.XXXXXX")
 if ! git -C "$repo" show "$rev:$path" >"$tmp" || ! printf '%s  %s\n' "$expected" "$tmp" | sha256sum -c --status; then
   rm -f "$tmp"; echo "SHA o Git incorrecto: $path" >&2; return 1
 fi
 mv -- "$tmp" "$dest"
}
get "$cut" "$arch/manifest.json" "$work/work/$arch/manifest.json" 8ed4f119055e9a24575d407a88b812c2b6034da46265407ed9d14f09b6bafc9e
get "$contract" "$cprefix/mechanical/derivation.json" "$work/work/contract/mechanical/derivation.json" 42f3389f1c6b93fddc2969b09368ecb045374107faa97d508cc4811af6f499aa
python3 - "$work/work/contract/mechanical/derivation.json" >"$work/contract-list.tsv" <<'PY'
import json,sys
d=json.load(open(sys.argv[1]))
for f,h in d['fileSha256'].items(): print(f,h,sep='\t')
PY
while IFS=$'\t' read -r file hash; do
 get "$contract" "$cprefix/$file" "$work/work/contract/$file" "$hash"
done <"$work/contract-list.tsv"
get "$engine" "$eprefix/engine/nvd_mechanical_engine.ts" "$stage/engine/nvd_mechanical_engine.ts" 6c51baac5e1174a2af616a28ce700971ab231333cce2cbb9d26d25b7f96c3a75
install -m644 "$here/run_nvd_batch.ts" "$stage/run_nvd_batch.ts"
python3 - "$work/work/$arch/manifest.json" "$@" >"$work/shards.tsv" <<'PY'
import json,re,sys
m=json.load(open(sys.argv[1])); ids=set(sys.argv[2:])
entries=[e for e in m['shards'] if re.fullmatch(r'records/nvd/\d{4}/\d{6}\.jsonl',e['file'])]
assert len(entries)==57 and sum(e['count'] for e in entries)==456182
known={e['file'][12:-6] for e in entries}
assert ids<=known, f'shard desconocido: {ids-known}'
for e in entries:
    sid=e['file'][12:-6]
    if (ids and sid in ids) or (not ids and sid!='2002/000001'):
        print(e['file'],e['sha256'],sep='\t')
PY
while IFS=$'\t' read -r file hash; do
 get "$cut" "$arch/$file" "$work/work/$arch/$file" "$hash"
done <"$work/shards.tsv"
node "$stage/run_nvd_batch.ts" "$work/work" "$work/results" "$@"
