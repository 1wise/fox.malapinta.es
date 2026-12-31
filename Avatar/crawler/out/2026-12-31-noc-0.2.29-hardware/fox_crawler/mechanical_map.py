"""Deterministic Cátedra navigation and v2 RAG. No reclassification or network."""
import hashlib,json
from pathlib import Path
from functools import lru_cache
from urllib.parse import urlencode
ROOT=Path(__file__).resolve().parent.parent
MECHANICAL=ROOT/'data/fox-mechanical-map-v1.6.json'
NAVIGATION=ROOT/'data/fox-catedra-navigation-v2.json'
MECHANICAL_SHA='7d7310d5a6a7f0fc87fde1da918d7a5ba3d7f55b289ee6900a8c4aa7fa6cd95d'
MAP_SHA='dcfc224b00f3cdf61ca26dad920467b21f12e44e50e74f1e3d22859ab64ead35'
SCOPE='Orientación pedagógica, no psicometría ni prueba de incidente; relaciones de estudio, no causalidad. Las 40 etiquetas hardware requieren mención contextual; no acreditan impacto ni observación local.'
def sha(b):return hashlib.sha256(b).hexdigest()
def require(ok):
    if not ok:raise ValueError('Mapa mecánico no coincide con la edición revisada')
@lru_cache(maxsize=1)
def load():
    from . import tag_engine
    try:
        raw=MECHANICAL.read_bytes();nav=NAVIGATION.read_bytes()
        require(sha(raw)==MECHANICAL_SHA and sha(nav)==MAP_SHA)
        m=json.loads(raw);tree=json.loads(nav)
        require(m['schema']=='fox.catedra-mechanical-map.v1' and m['status']=='active_contextual' and m['mapSha256']==MAP_SHA)
        tax=tag_engine.registry()
        require(m['labels']==tax[0]['labels'] and m['taxonomyConfigurationSha256']==tax[2] and len(m['candidateTags'])==0 and len(m['activatedTags'])==40)
        labels=set(m['labels']);pending=set(m['candidateTags']);all_ids=labels|pending
        require(len(labels)==180 and len(all_ids)==180 and set(m['activatedTags'])<=labels and all(x['state']=='active_contextual' for x in m['activatedTags'].values()))
        group=[x for a in m['groups'].values() for x in a];require(len(group)==180 and set(group)==all_ids)
        branches={b['id']:(d,b) for d in tree['disciplines'] for b in d['branches']}
        require(len(branches)==48 and set(m['branches'])==set(branches) and tree['connections']==m['connections'] and len(m['connections'])==67)
        for id,x in m['branches'].items():
            d,b=branches[id]
            require(x['discipline']==d['id'] and x['layer']==b['layer'] and x['anchor']==b.get('anchor'))
            require(set(x['primaryTags']+x['relatedTags'])<=all_ids and not (set(x['primaryTags'])&set(m['facetOnly'])))
            if b['layer']=='hardware':require(b['atlasBindings']==[] and b['anchor'] in branches)
        for tag,rel in m['tagToBranches'].items():
            require(tag in all_ids and rel['primary']==sorted(k for k,v in m['branches'].items() if tag in v['primaryTags']) and rel['related']==sorted(k for k,v in m['branches'].items() if tag in v['relatedTags']))
        require(set(m['tagToBranches'])==all_ids)
        return m,tree
    except (OSError,KeyError,TypeError,ValueError) as e:
        raise ValueError('Mapa mecánico no coincide con la edición revisada') from e
def active_groups(m):
    return {g:[t for t in ids if t in m['labels']] for g,ids in m['groups'].items()}
def route(branch_id,rel):
    anchor='#rama-'+branch_id if rel['layer']=='hardware' else '#theme-'+rel['discipline']+'-'+branch_id
    return 'https://fox.ask-jeeves.pro/catedra/guia.html'+anchor
def links(tag):
    m,_=load()
    if not tag:return []
    if tag not in m['labels']:raise ValueError('Etiqueta no activa')
    out=[]
    for k in ('primary','related'):
        for b in m['tagToBranches'][tag][k]:
            rel=m['branches'][b]
            out.append({'branchId':b,'discipline':rel['discipline'],'layer':rel['layer'],'anchor':rel['anchor'],'label':rel['label'],'relation':k,'url':route(b,rel),'ragUrl':'https://fox.ask-jeeves.pro/rag-export.html?'+urlencode({'collection':'catedra-v2','theme':b,'model':'gemma'}),'navigationOnly':True})
    return out
def options():
    m,_=load();return {k:v['label'] for k,v in m['branches'].items()}
def documents():
    from . import rag,catedra_rag
    m,tree=load();_,old=catedra_rag.documents();old={r['id']:r for r in old}
    labels=m['labels'];rows=[];branches={b['id']:(d,b) for d in tree['disciplines'] for b in d['branches']}
    for id,rel in m['branches'].items():
        d,b=branches[id]
        profile='riesgos' if d['id']=='analisis_riesgos' else d['id']
        active=sorted(set(t for t in rel['primaryTags']+rel['relatedTags'] if t in labels and t not in ('datos','sistemas','monitorizacion','riesgos'))|{profile})
        pending=sorted(set(rel['primaryTags']+rel['relatedTags'])&set(m['candidateTags']))
        if b['layer']=='fundamentos':
            v=old[id];r={k:v[k] for k in v if k!='sha256'}
            r['curriculum']={**r['curriculum'],'layer':'fundamentos','anchor':None,'mechanicalTags':{'primary':[t for t in rel['primaryTags'] if t in labels],'related':[t for t in rel['relatedTags'] if t in labels],'inactiveCandidates':pending}}
        else:
            r={'id':id,'title':d['label']+' · '+b['label'],'text':SCOPE+' Objetivo: '+b['obligation']+' Práctica y evidencia a contrastar: '+b['evidence']+' Fundamento asociado (referencia, no equivalencia): '+branches[b['anchor']][1]['label']+'. Lectura complementaria: '+branches[b['crossReading']][1]['label']+'. Sin fichas Atlas propias de hardware.','publisher':'FOX Cátedra · OpenMinds (1wise)','date':'','rights':'CC BY 4.0 · formulación formativa original FOX; referencias conservan derechos','rightsEvidence':'https://creativecommons.org/licenses/by/4.0/','status':catedra_rag.STATUS,'curriculum':{'discipline':d['id'],'layer':'hardware','anchor':b['anchor'],'crossReading':b['crossReading'],'obligation':b['obligation'],'evidenceToContrast':b['evidence'],'atlasBindings':[],'steps':[],'mechanicalTags':{'primary':[t for t in rel['primaryTags'] if t in labels],'related':[t for t in rel['relatedTags'] if t in labels],'inactiveCandidates':pending}}}
        r['collection']='catedra-v2';r['source']=route(id,rel);r['tags']=active
        r['sha256']=sha(rag.stable(r).encode());rows.append(r)
    require(len(rows)==48)
    return tree,rows
