#!/usr/bin/env python3
"""Informe de cobertura regenerable, adaptado de Avatar (29/12/2026).
No consulta la red ni modifica el registro. Las referencias y el acceso
documentado no son permisos de rastreo ni derechos de reutilización.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET

def calculate(path):
    raw=path.read_bytes()
    if b'<!DOCTYPE' in raw.upper() or b'<!ENTITY' in raw.upper():
        raise ValueError('DTD y entidades no admitidas')
    root=ET.fromstring(raw)
    if root.tag!='sourceRegistry' or root.get('productionEnabled')!='false':
        raise ValueError('Se requiere un registro preoperativo deshabilitado')
    entries=[]
    for src in root.findall('source'):
        a=src.find('access')
        r=src.find('rights')
        entries.append({
            'id':src.get('id'),'region':src.get('region') or 'unknown',
            'lang':src.get('lang') or 'und','kind':src.get('kind') or 'unknown',
            'rights':r.get('status','absent') if r is not None else 'absent',
            'access':a.get('status','absent') if a is not None else 'absent',
            'hasChannel':bool(src.findall('channel'))
        })
    if any(not e['id'] for e in entries) or len({e['id'] for e in entries})!=len(entries):
        raise ValueError('Identificadores ausentes o duplicados')
    entries.sort(key=lambda e:e['id'])
    def counts(key):
        return dict(sorted(Counter(e[key] for e in entries).items()))
    candidates=[e for e in entries if e['hasChannel']]
    documented=[e for e in entries if e['access'].startswith('documented-')]
    unknown=lambda e:e['rights'] in ('unverified','absent')
    return {'formato':'fox-askjeeves.cobertura.v2','fuentes':path.name,
      'registryVersion':root.get('registryVersion'),'sha256':hashlib.sha256(raw).hexdigest(),
      'totalFuentes':len(entries),'porRegion':counts('region'),'porIdioma':counts('lang'),
      'porDerechos':counts('rights'),'porTipo':counts('kind'),'porAcceso':counts('access'),
      'fuentesConElementoCanal':[e['id'] for e in candidates],
      'fuentesConAccesoOFormatoDocumentado':[e['id'] for e in documented],
      'elementoCanalSinAccesoDocumentado':[e['id'] for e in candidates if e not in documented],
      'canalConDerechosNoVerificados':[e['id'] for e in candidates if unknown(e)],
      'accesoDocumentadoConDerechosNoVerificados':[e['id'] for e in documented if unknown(e)],
      'lagunas':[dict(g.attrib) for g in root.findall('gap')],
      'productionEnabled':False,
      'nota':'Un elemento canal puede ser documentación o referencia. Acceso documentado no autoriza rastreo, indexación o difusión. Derechos condicionales y sin derivados tampoco equivalen a permiso de reutilización general.'}

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--fuentes',required=True,type=Path)
    p.add_argument('--out',required=True,type=Path)
    a=p.parse_args()
    if a.out.resolve()==a.fuentes.resolve():raise ValueError('No sobrescribir el registro')
    report=calculate(a.fuentes)
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(json.dumps(report,ensure_ascii=False,indent=2,sort_keys=True)+'\n',encoding='utf-8')
    print(f"OK: {report['totalFuentes']} fuentes; cobertura documental, sin red.")
if __name__=='__main__':main()
