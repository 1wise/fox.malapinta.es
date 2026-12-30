#!/usr/bin/env python3
"""
Normalización y manifiesto reproducible · Fox Ask-Jeeves crawler v0.1
Sin tráfico de red. Solo metadatos.
"""

import argparse
import json
import hashlib
import xml.etree.ElementTree as ET
from pathlib import Path
from datetime import datetime, timezone

def sha256_text(data: str) -> str:
    return hashlib.sha256(data.encode("utf-8")).hexdigest()

def normalizar_fuente(elem) -> dict:
    return {
        "id": elem.get("id"),
        "region": elem.get("region"),
        "country": elem.get("country"),
        "lang": elem.get("lang"),
        "kind": elem.get("kind"),
        "state": elem.get("state"),
        "publisher": (elem.findtext("publisher") or "").strip() or None,
        "home": (elem.findtext("home") or "").strip() or None,
        "access": elem.find("access").get("status") if elem.find("access") is not None else None,
        "rights": elem.find("rights").get("status") if elem.find("rights") is not None else None,
        "licence": elem.find("rights").get("licence") if elem.find("rights") is not None else None,
    }

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--fuentes", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()

    tree = ET.parse(args.fuentes)
    root = tree.getroot()

    propuestas = []
    for src in root.findall("source"):
        meta = normalizar_fuente(src)
        ficha = {
            "id": f"prop-{meta['id']}",
            "sourceId": meta["id"],
            "urlCanonico": meta["home"],
            "idioma": meta["lang"] or "und",
            "titulo": None,
            "licencia": meta["licence"],
            "estadoDocumental": "discovery",
            "estadoRevision": "pending_review",
            "disciplina": None,
        }
        canonical = json.dumps(ficha, sort_keys=True, ensure_ascii=False)
        ficha["hashFicha"] = sha256_text(canonical)
        propuestas.append(ficha)

    args.out.mkdir(parents=True, exist_ok=True)

    path_jsonl = args.out / "propuestas.jsonl"
    with path_jsonl.open("w", encoding="utf-8") as f:
        for p in propuestas:
            f.write(json.dumps(p, ensure_ascii=False) + "\n")

    contenido_jsonl = path_jsonl.read_text(encoding="utf-8")
    manifest = {
        "formato": "fox-askjeeves.manifest.v1",
        "fecha": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "fuentes": str(args.fuentes),
        "fuentesSha256": sha256_text(args.fuentes.read_text(encoding="utf-8")),
        "totalPropuestas": len(propuestas),
        "archivos": {
            "propuestas.jsonl": {
                "sha256": sha256_text(contenido_jsonl),
                "bytes": len(contenido_jsonl.encode("utf-8"))
            }
        }
    }
    (args.out / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8"
    )

    print(f"OK: {len(propuestas)} propuestas en {args.out}")

if __name__ == "__main__":
    main()
