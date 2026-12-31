#!/usr/bin/env bash
# One entry point: reconstruct public source and the newest published data in a new directory.
set -euo pipefail
[[ $# == 1 ]]
src=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
repo=$(git -C "$src" rev-parse --show-toplevel)
dst=$1
[[ ! -e "$dst" ]]
(cd "$src" && sha256sum -c fox-noc-0.2.29-full.sha256)
mkdir -p "$dst"/{guild,noc,datos}
# Do not copy working-tree modifications; recover from the exact checked-out commit.
git -C "$repo" archive HEAD | tar --no-same-owner -xf - -C "$dst/guild"
tar --no-same-owner -xzf "$src/fox-noc-0.2.29-full.tar.gz" -C "$dst/noc"
(cd "$dst/noc" && sha256sum -c SOURCE.sha256 >/dev/null)
tmp=$(mktemp -d "$dst/.fetch-XXXXXX")
trap 'rm -rf "$tmp"' EXIT
git -C "$tmp" init -q
git -C "$tmp" remote add origin https://github.com/1wise/fox.malapinta.es.git
git -C "$tmp" fetch --depth=1 origin refs/heads/datos/fox-observatorio
datarev=$(git -C "$tmp" rev-parse FETCH_HEAD)
git -C "$tmp" archive FETCH_HEAD feeds | tar --no-same-owner -xf - -C "$dst/datos"
python3 - "$dst/datos/feeds" <<'PY'
import hashlib,json,re,sys
from pathlib import Path
p=Path(sys.argv[1]);found=0
for name in ('fox-observatorio','fox-archivo','fox-cc'):
    directory=p/name/'current'
    if not directory.is_dir():
        if name=='fox-observatorio':raise SystemExit('Falta corte del observatorio')
        print(name,': aún no existe corte Git');continue
    expected={}
    for line in (directory/'MANIFEST.sha256').read_text().splitlines():
        m=re.fullmatch(r'([a-f0-9]{64})  ([a-zA-Z0-9_.-]+(?:/[a-zA-Z0-9_.-]+)*)',line)
        if not m or any(x in ('.','..') for x in m[2].split('/')) or m[2] in expected:raise ValueError('Ruta de manifiesto inválida')
        expected[m[2]]=m[1]
    paths=list(directory.rglob('*'))
    if any(x.is_symlink() for x in paths):raise ValueError('Enlace inesperado')
    actual={x.relative_to(directory).as_posix() for x in paths if x.is_file() and x.name!='MANIFEST.sha256'}
    if actual!=set(expected):raise ValueError('Conjunto de ficheros no coincide')
    for f,want in expected.items():
        with (directory/f).open('rb') as source:
            if hashlib.file_digest(source,'sha256').hexdigest()!=want:raise ValueError('Huella '+f)
    d=json.loads((directory/'manifest.json').read_text())
    print(name,'· corte',d.get('generatedAt',d.get('upstream')),'· referencias',d.get('recordCount',d.get('recordsCount')),'· integridad OK')
    found+=1
assert found
PY
printf 'Código: %s\nDatos: %s\n' "$(git -C "$repo" rev-parse HEAD)" "$datarev" > "$dst/REVISIONES.txt"
echo "RECUPERACIÓN PÚBLICA VERIFICADA: $dst"
echo "Faltan únicamente estado y credenciales privadas del operador; no se instala ni cambia producción."
