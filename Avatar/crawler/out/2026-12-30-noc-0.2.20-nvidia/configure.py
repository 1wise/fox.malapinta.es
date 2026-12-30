"""Merge the documentary catalogue and narrowly activate public factual NVIDIA indexes."""
from pathlib import Path
import sys,json
from merge import merge
HERE=Path(__file__).resolve().parent
root=Path(sys.argv[1])
config=Path(sys.argv[2])
additions=json.loads((HERE/'additions.json').read_text())
years=range(2022,2027)
ids=[f'nvidia-psirt-{y}' for y in years]
access='https://www.nvidia.com/en-us/security/'
rights='https://github.com/NVIDIA/product-security'
notice='Datos factuales NVIDIA PSIRT; derechos del texto original no concedidos'
def read(p):return json.loads(p.read_text())
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
# Keep the already installed Edge catalog if present, otherwise add it.
for rel,field,key in [('data/international.json','editors','id'),('data/permisos-canales.json','channels','sourceId'),('dist/biblioteca.json','publishers','id')]:
 p=root/rel;d=read(p);d=merge(d,field,key,additions[field])
 if field=='editors':
  row=next(x for x in d[field] if x['id']=='nvidia-psirt');row['sources']=ids;row['status']='active-factual';row['note']+=' Índices CVE anuales documentados en modo factual; textos protegidos no exportados.'
 if field=='publishers':
  row=next(x for x in d[field] if x['id']=='nvidia-psirt');row['sources']=ids;row['notes'].append('Índices anuales de datos factuales, con enlaces CSAF y CVE del editor.')
 if field=='channels':
  extra=[dict(sourceId=f'nvidia-psirt-{y}',label=f'NVIDIA PSIRT · índice {y}',format='NVIDIA_CSV',channelUrl=f'https://raw.githubusercontent.com/NVIDIA/product-security/main/{y}/CVE_index.csv',accessEvidence=access,rightsEvidence=rights,licence=notice,scope='Índice oficial destinado a procesamiento automático. Solo hechos; no reproducción de boletines ni licencia general de textos.',adapter='CSV estructurado con enlaces CSAF/CVE') for y in years]
  d=merge(d,field,key,extra)
 write(p,d)
p=root/'data/rag-tags-v1.3.json';d=read(p)
for key,label in {'nvidia':'NVIDIA','edge-ai':'Edge AI','embedded':'Sistemas empotrados','gpu':'GPU','firmware':'Firmware'}.items():
 if key in d['labels'] and d['labels'][key]!=label:raise ValueError('Etiqueta local distinta: '+key)
 d['labels'][key]=label
write(p,d)
d=read(config)
if d.get('schemaVersion')!=1 or not isinstance(d.get('enabledSources'),list) or any(x in d['enabledSources'] for x in ids):raise ValueError('Configuración inesperada')
d['enabledSources']+=ids
write(config,d)
