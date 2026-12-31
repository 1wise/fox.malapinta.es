"""Explicitly selected, approved public pedagogical map (no inference or networking)."""
from __future__ import annotations
import hashlib,json
from pathlib import Path
from urllib.parse import urlencode

ROOT=Path(__file__).resolve().parent.parent
MAP=ROOT/'data/fox-catedra-map-v1.json'
# Approved edition: changing the plan requires explicit review and updating this pin.
APPROVED_SHA256='dd839ad7e2f0437908ad900d4ae04efa213cc9af542e0318394f0e1a8948bcb2'
SOURCE_FILES={'data/formative-trees-v1.json','data/top144-alertas.json',
              'data/top144-mantenimiento.json','fox_crawler/formative_dossiers.py'}
STATUS='educational_curriculum_non_diagnostic'
SCOPE='Orientación pedagógica, no psicometría, clasificación de personas, diagnóstico, evaluación laboral ni prueba de incidente. Las relaciones son lecturas formativas, no causalidad.'
def digest(b):return hashlib.sha256(b).hexdigest()
def valid(cond):
    if not cond:raise ValueError('Plano Cátedra no disponible o no coincide con la edición aprobada')
def load():
    from . import formative_trees as ft,formative_dossiers as fd,tag_engine
    try:
        raw=MAP.read_bytes()
        valid(len(raw)<100_000 and digest(raw)==APPROVED_SHA256)
        m=json.loads(raw)
        valid(m['schema']=='fox.catedra-map.v1' and set(m['sourceSha256'])==SOURCE_FILES)
        for rel,pin in m['sourceSha256'].items():valid(digest((ROOT/rel).read_bytes())==pin)
        roots=ft.load()['roots']
        valid(len(m['disciplines'])==4 and len(m['commonObligations'])==6)
        valid(m['layout']==dict(zip(('north','east','south','west'),ft.DISCIPLINES)))
        valid(set(m['stepLabels'])==set(ft.STEPS))
        for d,original in zip(m['disciplines'],roots):
            valid(all(d[k]==original[k] for k in ('id','label','tag')) and len(d['branches'])==6)
            valid(d['complement'] in ft.DISCIPLINES and d['complement']!=d['id'])
            for b,t in zip(d['branches'],original['themes']):
                valid(all(b[k]==t[k] for k in ('id','label','tag')))
                tags,q=fd.theme_focus(t['id'])
                valid(b['studyTags']==list(tags) and b['question']==q)
                valid(b['crossReadings']==[r['theme'] for r in fd.cross_readings(t['id'])])
                valid(b['evidenceGap']==(t['id'] in fd.GAPS))
                valid(b['steps']==[{'id':x['id'],'step':x['step'],'alert':x['alert']['code'],'maintenance':x['maintenance']['code']} for x in t['leaves']])
                for x in t['leaves']:valid(m['stepLabels'][x['step']]==x['stepLabel'])
        return m
    except (OSError,KeyError,TypeError,ValueError) as exc:
        raise ValueError('Plano Cátedra no disponible o no coincide con la edición aprobada') from exc
def options():
    # Hide option list details if missing; selecting catedra still fails closed.
    try:return {b['id']:d['label']+' · '+b['label'] for d in load()['disciplines'] for b in d['branches']}
    except ValueError:return {}
def documents():
    from . import rag
    m=load();result=[]
    lookup={b['id']:(d,b) for d in m['disciplines'] for b in d['branches']}
    for d in m['disciplines']:
        for b in d['branches']:
            tagset=[d['tag'],b['tag'],*b['studyTags']]
            if d['id']=='analisis_riesgos':tagset.extend(['riesgos','analisis_riesgos'])
            source='https://fox.ask-jeeves.pro/noc-formacion.html?'+urlencode({'discipline':d['id'],'theme':b['id']})+'#dossier'
            cross=[{'id':k,'label':lookup[k][0]['label']+' · '+lookup[k][1]['label']} for k in b['crossReadings']]
            text=' '.join([SCOPE,'Orientación: '+d['orientation']+'.','Obligación: '+b['obligation'],'Práctica complementaria: '+b['complementaryPractice'],'Pregunta: '+b['question'],'Lecturas transversales: '+', '.join(x['label'] for x in cross)+'.','Fichas conceptuales: '+', '.join(x['alert']+'/'+x['maintenance'] for x in b['steps'])+'.'])
            r={'collection':'catedra','id':b['id'],'title':d['label']+' · '+b['label'],'text':text,'source':source,
               'publisher':'FOX Cátedra · Fox Malapinta / OpenMinds (1wise)','date':'',
               'rights':'CC BY 4.0 · elaboración formativa original FOX; referencias de terceros conservan sus derechos',
               'rightsEvidence':'https://creativecommons.org/licenses/by/4.0/',
               'tags':sorted(set(tagset)),'status':STATUS,
               'curriculum':{'discipline':d['id'],'complement':d['complement'],'orientation':d['orientation'],
                 'strengthsToPractice':d['strengths'],'stretch':d['stretch'],'obligation':b['obligation'],
                 'tendencyToPractice':b['tendency'],'complementaryPractice':b['complementaryPractice'],
                 'question':b['question'],'crossReadings':cross,'evidenceGap':b['evidenceGap'],
                 'steps':[dict(x,label=m['stepLabels'][x['step']]) for x in b['steps']]}}
            valid(rag.library.safe_url(source) and source.startswith('https://fox.ask-jeeves.pro/'))
            r['sha256']=digest(rag.stable(r).encode());result.append(r)
    valid(len(result)==24)
    return m,result
