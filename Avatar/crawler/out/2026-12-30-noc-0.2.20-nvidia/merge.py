#!/usr/bin/env python3
"""Add documented NVIDIA and KrCERT/CC sources without enabling collection."""
import argparse
import json
import os
from pathlib import Path
import stat
import tempfile

HERE = Path(__file__).resolve().parent
SPEC = (
    ("data/international.json", "editors", "id"),
    ("data/permisos-canales.json", "channels", "sourceId"),
    ("dist/biblioteca.json", "publishers", "id"),
)

def merge(old, field, key, rows):
    if not isinstance(old.get(field), list):
        raise ValueError(f"Catálogo incompatible: {field}")
    index = {r[key]:r for r in old[field]}
    if len(index) != len(old[field]):
        raise ValueError(f"Identificadores duplicados: {field}")
    result = dict(old)
    result[field] = list(old[field])
    for row in rows:
        if row[key] in index:
            if index[row[key]] != row:
                raise ValueError(f"Conflicto; conservar revisión local: {row[key]}")
            continue
        result[field].append(row)
    return result

def atomic_write(path, raw, metadata):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
        try:
            f.write(raw)
            f.flush()
            os.fsync(f.fileno())
            if os.geteuid() == 0:
                os.fchown(f.fileno(), metadata.st_uid, metadata.st_gid)
            os.fchmod(f.fileno(), stat.S_IMODE(metadata.st_mode))
            os.replace(tmp, path)
        finally:
            tmp.unlink(missing_ok=True)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root", type=Path)
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    additions = json.loads((HERE/"additions.json").read_text())
    if additions.get("productionEnabled") is not False:
        raise ValueError("La ampliación debe ser documental")
    if any(r.get("sources") for field in ("editors","publishers") for r in additions[field]):
        raise ValueError("No se permite habilitar fuentes")
    changes = []
    for rel, field, key in SPEC:
        path = args.root / rel
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"Archivo regular requerido: {rel}")
        raw = path.read_bytes()
        old = json.loads(raw)
        if field == "publishers" and (old.get("schemaVersion") != 1 or old.get("collectionMode") != "referencias-editoriales"):
            raise ValueError("Biblioteca incompatible")
        new = merge(old, field, key, additions[field])
        print(f"{rel}: {len(old[field])} -> {len(new[field])}")
        if new != old:
            changes.append((path,raw,path.stat(),(json.dumps(new,ensure_ascii=False,indent=2)+"\n").encode()))
    if not args.apply or not changes:
        print("Sin cambios" if not changes else "Previsualización; no se han escrito archivos.")
        return
    backup = Path(tempfile.mkdtemp(prefix="edge-catalog-backup-",dir=args.root))
    backup.chmod(0o700)
    for path,raw,metadata,_ in changes:
        target = backup / path.relative_to(args.root)
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(raw)
        target.chmod(0o600)
    written=[]
    try:
        for path,raw,metadata,next_raw in changes:
            if path.read_bytes() != raw:
                raise RuntimeError(f"Modificación concurrente: {path.name}")
            atomic_write(path,next_raw,metadata)
            written.append((path,raw,metadata))
    except Exception:
        for path,raw,metadata in reversed(written):
            atomic_write(path,raw,metadata)
        raise
    print(f"Directorio actualizado, sin activar crawler. Copia: {backup}")

if __name__ == "__main__":
    main()

