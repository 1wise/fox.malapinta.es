#!/usr/bin/env python3
"""
Informe de cobertura regenerable · Fox Ask-Jeeves
Lee un fuentes.xml y genera un resumen determinista.
Sin red. Sin modificación del registro.
"""

import argparse
import json
import xml.etree.ElementTree as ET
from pathlib import Path
from collections import Counter

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--fuentes", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()

    tree = ET.parse(args.fuentes)
    root = tree.getroot()

    regiones = Counter()
    idiomas = Counter()
    derechos = Counter()
    tipos = Counter()
    con_canal = []
    unverified_con_canal = []

    for src in root.findall("source"):
        regiones[src.get("region") or "unknown"] += 1
        idiomas[src.get("lang") or "und"] += 1
        tipos[src.get("kind") or "unknown"] += 1

        rights = src.find("rights")
        rights_status = rights.get("status") if rights is not None else "absent"
        derechos[rights_status] += 1

        channels = src.findall("channel")
        if channels:
            con_canal.append(src.get("id"))
            if rights_status in ("unverified", "absent", None):
                unverified_con_canal.append(src.get("id"))

    gaps = [g.get("region") for g in root.findall("gap")]

    informe = {
        "formato": "fox-askjeeves.cobertura.v1",
        "fuentes": str(args.fuentes),
        "totalFuentes": len(root.findall("source")),
        "porRegion": dict(regiones),
        "porIdioma": dict(idiomas),
        "porDerechos": dict(derechos),
        "porTipo": dict(tipos),
        "fuentesConCanal": con_canal,
        "canalConDerechosNoVerificados": unverified_con_canal,
        "lagunas": gaps
    }

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(informe, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"OK: {informe['totalFuentes']} fuentes → {args.out}")

if __name__ == "__main__":
    main()
