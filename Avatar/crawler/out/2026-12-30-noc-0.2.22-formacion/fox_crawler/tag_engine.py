"""Deterministic documentary tags. No network, models, execution or rights decisions."""
from __future__ import annotations
from functools import lru_cache
from pathlib import Path
import json, re, unicodedata, hashlib
ROOT=Path(__file__).resolve().parent.parent
ID=re.compile(r'[A-Za-z0-9_-]{1,64}\Z')
def normalize(s):
    s=''.join(c for c in unicodedata.normalize('NFKD',s.casefold()) if not unicodedata.combining(c))
    return ' '.join(re.findall(r'[^\W_]+',s,flags=re.UNICODE))
@lru_cache(maxsize=1)
def registry():
    tax_raw=(ROOT/'data/rag-tags-v1.3.json').read_bytes()
    tax=json.loads(tax_raw)
    raw=(ROOT/'data/tag-rules.json').read_bytes()
    config=json.loads(raw)
    labels=tax['labels']; seen=set(); compiled=[]
    for r in config['rules']:
        key=r['id']
        if key in seen or key not in labels or not ID.fullmatch(key):raise ValueError('Invalid rule ID: '+key)
        seen.add(key)
        if any(k not in labels for k in r['implies']):raise ValueError('Unknown implied tag: '+key)
        aliases=sorted({normalize(a) for a in r['aliases']},key=lambda x:(-len(x),x))
        if not aliases or any(len(a)<3 or len(a)>120 for a in aliases):raise ValueError('Invalid alias: '+key)
        # Match full words/phrases; no externally supplied regular expressions.
        compiled.append((key,tuple(r['implies']),tuple((a,re.compile(r'(?<!\w)'+re.escape(a)+r'(?!\w)')) for a in aliases)))
    return tax,config['version'],hashlib.sha256(raw+b'\0'+tax_raw).hexdigest(),compiled
@lru_cache(maxsize=1)
def alias_index():
    # Normalized aliases consist only of complete, space-separated tokens.
    # Preserve the original longest-first and lexical tie-breaking order.
    index={}
    for tag,implies,aliases in registry()[3]:
        for rank,(alias,_) in enumerate(aliases):
            words=tuple(alias.split())
            index.setdefault(words[0],[]).append((words,tag,implies,rank,alias))
    return index

@lru_cache(maxsize=8192)
def lexical_matches(normalized):
    words=tuple(normalized.split()); index=alias_index(); found={}
    for i,word in enumerate(words):
        for phrase,tag,implies,rank,alias in index.get(word,()):
            if (tag not in found or rank<found[tag][0]) and words[i:i+len(phrase)]==phrase:
                found[tag]=(rank,implies,alias)
    # No mutation of cached result by callers.
    return tuple((tag,implies,alias) for tag,(_,implies,alias) in found.items())

def classify(collection,existing=(),fields=None,source_ids=(),detail=False,channel=None,group=''):
    tax,version,digest,rules=registry()
    out={}
    def add(tag,reason):
        if isinstance(tag,str) and ID.fullmatch(tag):
            out.setdefault(tag,set()).add(reason)
    for tag in existing:add(tag,'editor-or-source')
    for tag in ('procedencia','derechos'):add(tag,'documentary-metadata')
    if collection=='atlas':
        add('hipotesis','collection');add('formacion','collection')
    elif collection=='observatorio':
        add('observado','collection')
        add('conjunto-datos' if channel in ('JSON','ALPINE','NVIDIA_CSV') else 'api' if channel in ('NVD','INDEX','BODHI','NVD_GENERAL','OESA_INDEX','ALT_ADVISORY') else 'rss','channel')
        if channel in ('INDEX','NVIDIA_CSV'):add('csaf','channel')
        add(('conjunto-datos' if channel in ('ALPINE','NVIDIA_CSV') else 'api') if detail else 'laguna','detail-status')
    elif collection=='biblioteca':
        add('referencia','collection')
    else:raise ValueError('Unknown collection')
    if channel in ('rss','email/rss'):add('rss','channel')
    if channel=='api/csaf':add('api','channel');add('csaf','channel')
    for sid in source_ids:
        for tag in tax.get('sourceAdditions',{}).get(sid,[]):add(tag,'source-registry:'+sid)
    if group=='Mantenimiento Linux':
        add('mantenimiento','publisher-group');add('proyecto-libre','publisher-group')
    fields=fields or {}
    for field in ('title','summary','affected','risks','note'):
        value=fields.get(field,'')
        if not isinstance(value,str):continue
        normalized=normalize(value[:16000])
        for tag,implies,match in lexical_matches(normalized):
            reason='lexical:'+field+':'+match
            add(tag,reason)
            for implied in implies:add(implied,'related:'+tag)
    if collection=='observatorio' and fields.get('hasCve') is True:add('cve','structured-identifiers')
    return {'tags':sorted(out),'tagEvidence':{k:sorted(v) for k,v in sorted(out.items())},'tagEngine':{'version':version,'configurationSha256':digest,'taxonomy':tax['version']}}
def observe(e):
    d=e.get('detail') or {}
    fields={'title':e.get('title',''),'summary':d.get('summary','') or (e.get('document') or {}).get('excerpt',''),
            'affected':' '.join(str(x.get(k) or '') for x in d.get('affected',[]) if isinstance(x,dict) for k in ('vendor','product')),
            'risks':' '.join(x for x in d.get('risks',[]) if isinstance(x,str)),
            'hasCve':any(isinstance(x,str) and re.fullmatch(r'CVE-\d{4}-\d{4,}',x) for x in d.get('cves',[]))}
    n=e.get('nvdMetadata') or {}
    if n:
        fields['affected']+=' '+' '.join(str(x.get('vendor',''))+' '+str(x.get('product','')) for x in n.get('products',[]))
        fields['hasCve']=True
    tags=list(e.get('tags',[]))
    # Only factual structured fields already projected by the documentary adapters.
    for value in (e.get('kevMetadata') or {}, e.get('altMetadata') or {}):
        fields['affected']+=' '+' '.join(str(value.get(k) or '') for k in ('vendor','product','package','branch'))
    for k,field in (('osvMetadata','packages'),('bodhiMetadata','builds')):
        value=e.get(k) or {}
        fields['affected']+=' '+' '.join(str(v) for v in value.get(field,[]) if isinstance(v,str))
    if e.get('securityFixes') or e.get('bodhiMetadata') or e.get('osvMetadata') or e.get('altMetadata'):tags.append('paquetes')
    if n.get('cwes'):tags.append('cwe')
    if n.get('scores'):tags.append('cvss')
    nv=e.get('nvidiaMetadata') or {}
    if nv:
        products=' '.join(x.get('product','') for x in nv['products'])
        fields['affected']+=' '+products;fields['hasCve']=True
        if re.search(r'\b(jetson|tegra|orin|igx)\b',products,re.I):tags+=['edge-ai','embedded']
        if re.search(r'\b(gpu|vgpu|geforce|quadro|rtx)\b',products,re.I):tags+=['gpu']
        if re.search(r'\bfirmware\b',products,re.I):tags+=['firmware']
        if any(x.get('cwe') for x in nv['products']):tags.append('cwe')
        if any(x.get('baseScore') is not None for x in nv['products']):tags.append('cvss')
        severity={'CRITICAL':'severidad-critica','HIGH':'severidad-alta','MEDIUM':'severidad-media','LOW':'severidad-baja','NONE':'severidad-ninguna'}
        for product in nv['products']:
            t=severity.get(str(product.get('severity') or '').upper())
            if t:tags.append(t)

    tagged=classify('observatorio',tags,fields,[e.get('sourceId')],bool(d or any(e.get(k) for k in ('nvdMetadata','securityFixes','kevMetadata','intelMetadata','debianMetadata','bodhiMetadata','osvMetadata','altMetadata','nvidiaMetadata'))),channel=e.get('channelFormat','RSS'))
    topics=(e.get('document') or {}).get('topics',{})
    for tag,reasons in topics.items():
        if tag in registry()[0]['labels']:
            tagged['tagEvidence'].setdefault(tag,[]).extend('document:'+r for r in reasons)
    tagged['tagEvidence']={k:sorted(set(v)) for k,v in sorted(tagged['tagEvidence'].items())}
    tagged['tags']=sorted(tagged['tagEvidence'])
    return dict(e,**tagged)
def bibliographic(p,x):
    return dict(x,**classify('biblioteca',x.get('tags',[]),{'title':x.get('title',''),'note':x.get('note','')},p.get('sources',[]),group=p.get('group','')))
def snapshot(data):
    return dict(data,tagConfigurationSha256=registry()[2],entries=[observe(e) for e in data['entries']])
def library_view(data):
    return dict(data,publishers=[dict(p,documents=[bibliographic(p,x) for x in p['documents']]) for p in data['publishers']])
