"""NVIDIA PSIRT annual structured indexes; factual projection only."""
from __future__ import annotations
import csv, io, re, math
YEARS=tuple(range(2022,2027))
SOURCE_IDS=tuple(f'nvidia-psirt-{y}' for y in YEARS)
BASE='https://github.com/NVIDIA/product-security/blob/main/'
RAW='https://raw.githubusercontent.com/NVIDIA/product-security/main/'
ACCESS='https://www.nvidia.com/en-us/security/'
RIGHTS='https://github.com/NVIDIA/product-security'
NOTICE='Datos factuales NVIDIA PSIRT; derechos del texto original no concedidos'
HEADER=['CVE','CVSS','Severity','Vector','CWE','Bulletin','Affected Product','Affected Version','Fixed In']
CVE=re.compile(r'CVE-[0-9]{4}-[0-9]{4,10}\Z')
BULLETIN=re.compile(r'[0-9]{4,8}\Z')
CWE=re.compile(r'CWE-[0-9]{1,6}\Z')
RECORD=re.compile(r'(202[2-6])/([0-9]{4,8})/(CVE-[0-9]{4}-[0-9]{4,10})\.json\Z')
def csv_url(year):return f'{RAW}{year}/CVE_index.csv'
def record_path(url):
    if not isinstance(url,str) or not url.startswith(BASE):return None
    return RECORD.fullmatch(url[len(BASE):])
def cell(s):
    if not isinstance(s,str) or len(s)>2048 or any(ord(c)<32 and c not in '\t\r\n' for c in s) or re.search(r'<\s*/?\s*[a-zA-Z][^>]*>',s):
        raise ValueError('Campo factual CSV inválido')
    return ' '.join(s.split())
def parse(raw,year):
    if year not in YEARS:raise ValueError('Año NVIDIA no documentado')
    stream=io.StringIO(raw.decode('utf-8-sig'),newline='')
    reader=csv.reader(stream,delimiter=';',strict=True)
    if next(reader,None)!=HEADER:raise ValueError('Cabecera CSV NVIDIA inválida')
    result={}
    try:
        for r in reader:
            if len(r)!=len(HEADER):raise ValueError('Fila incompleta NVIDIA')
            cve,score,severity,_,cwe,bulletin,product,affected,fixed=r
            if not CVE.fullmatch(cve) or not BULLETIN.fullmatch(bulletin):raise ValueError('Identificador NVIDIA inválido')
            score=float(score)
            if not math.isfinite(score) or not 0<=score<=10 or severity not in ('LOW','MEDIUM','HIGH','CRITICAL','NONE'):raise ValueError('Métrica NVIDIA inválida')
            if cwe and not CWE.fullmatch(cwe):raise ValueError('CWE inválido')
            key=(bulletin,cve)
            e=result.setdefault(key,{'cve':cve,'bulletin':bulletin,'year':year,'sourceIndex':csv_url(year),'csafUrl':f'{BASE}{year}/{bulletin}/{bulletin}.json','cveUrl':f'{BASE}{year}/{bulletin}/{cve}.json','products':[]})
            p={'product':cell(product),'affectedVersion':cell(affected),'fixedIn':cell(fixed),'baseScore':score,'severity':severity,'cwe':cwe or None}
            if not p['product']:raise ValueError('Producto no identificado')
            if p not in e['products']:e['products'].append(p)
    except csv.Error as exc:raise ValueError('CSV NVIDIA inválido') from exc
    if not result:raise ValueError('Índice NVIDIA vacío')
    for e in result.values():
        e['products'].sort(key=lambda x:(x['product'],x['affectedVersion'],x['fixedIn'],x['baseScore'],x['severity'],x['cwe'] or ''))
    return [result[k] for k in sorted(result)]
