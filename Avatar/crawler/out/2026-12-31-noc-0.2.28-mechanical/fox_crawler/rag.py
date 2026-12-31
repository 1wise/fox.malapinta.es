"""Deterministic retrieval of the public FOX documentary corpus. No inference or remote access."""
from __future__ import annotations
import hashlib,json,math,re,unicodedata,html
from collections import Counter
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit
from . import library,tag_engine,observatory,formative_trees
ROOT=Path(__file__).resolve().parent.parent
PROFILES={'all':'Todas las disciplinas','datos':'Datos','sistemas':'Sistemas','monitorizacion':'Monitorización','riesgos':'Análisis de riesgos'}
COLLECTIONS={'all':'Todos los conjuntos (separados)','biblioteca':'Biblioteca · referencias editoriales','observatorio':'Observatorio · publicaciones sindicadas','atlas':'Atlas · ejercicios ficticios','bugzilla':'Incidencias · Bugzilla / Debian BTS / Alpine Aports','catedra':'Cátedra v1 · 24 fundamentos (opt-in)','catedra-v2':'Cátedra v2 · 48 ramas, hardware y relaciones (opt-in)'}
MODELS={'gemma':'Gemma local · orientación analítica','deepseek':'DeepSeek local · contraste','gpt-oss':'GPT-OSS local · síntesis','openai':'OpenAI API','gemini':'Gemini API','anthropic':'Claude API','mistral':'Mistral API','deepseek-api':'DeepSeek API','compatible':'Otro proveedor OpenAI-compatible'}
def clean(v,n=1500):
    if not isinstance(v,str):return ''
    return ''.join(c for c in v if ord(c)>=32 or c in '\n\t')[:n]
def norm(s):
    return ''.join(c for c in unicodedata.normalize('NFKD',s.casefold()) if not unicodedata.combining(c))
def tokens(s):return re.findall(r'[a-z0-9]{2,}',norm(s))
def stable(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
@lru_cache(maxsize=1)
def taxonomy():
    return json.loads((ROOT/'data/rag-tags-v1.3.json').read_text(encoding='utf-8'))
def tag_options():
    labels=taxonomy()['labels']
    return '<datalist id="rag-tags">'+''.join('<option value="'+html.escape(k,quote=True)+'">'+html.escape(v)+'</option>' for k,v in sorted(labels.items()))+'</datalist>'
def derived(kind,tags,title,publisher,source_ids=(),has_detail=False,group=''):
    return tag_engine.classify(kind,tags,{'title':title},source_ids,has_detail,group=group)['tags']

def make(kind,id,title,content,source,rights,tags,publisher,date='',rights_evidence=None):
    if not library.safe_url(source):return None
    d={'collection':kind,'id':clean(id,180),'title':clean(title,240),'text':clean(content,1800),'source':source,'publisher':clean(publisher,180),'date':clean(date,40),'rights':clean(rights,450),'rightsEvidence':rights_evidence if library.safe_url(rights_evidence) else None,'tags':sorted(set(clean(t,64) for t in tags if isinstance(t,str))),'status':{'biblioteca':'reference_only','observatorio':'syndicated_document_not_local_incident','atlas':'fictional_training_concept','bugzilla':'verified_public_tracker_metadata'}[kind]}
    d['sha256']=hashlib.sha256(stable(d).encode()).hexdigest()
    return d
def records(snapshot=None,lib=None,atlas=None,state=None):
    if lib is None:lib=library.data()
    if atlas is None:atlas=json.loads((ROOT/'dist/atlas-fichas.json').read_text())
    out=[]
    for p,x in library.docs(lib):
        if x.get('mode')!='reference-only':continue
        r=make('biblioteca',x['id'],x['title'],'Referencia editorial, no texto original. '+clean(x['note'],450),x['url'],x['rights'],(x['tags'] if 'tagEngine' in x else tag_engine.bibliographic(p,x)['tags']),p['name'],x['date'],x.get('rightsEvidence'))
        if r:out.append(r)
    # Source/channel metadata is distinct from documents and never contains a received bulletin.
    for p in lib['publishers']:
        for c in p['channels']:
            ctags=list(p.get('tags',[]))
            if c['kind'] in ('rss','email/rss'):ctags.append('rss')
            if c['kind']=='api/csaf':ctags.extend(['api','csaf'])
            rights=c.get('rights') or 'Referencia de canal; derechos de contenidos no confirmados'
            r=make('biblioteca','canal-'+p['id']+'-'+c['id'],c['title'],'Canal documental; no es un boletín ni habilita rastreo. '+clean(c['note'],450),c['url'],rights,derived('biblioteca',ctags,c['title'],p['name'],p['sources'],group=p['group']),p['name'],rights_evidence=c.get('rightsEvidence'))
            if r:out.append(r)
    policies=observatory.load_policy()
    for e in (snapshot or {}).get('entries',[]):
        policy=policies.get(e.get('sourceId'))
        if not policy or e.get('licence')!=policy['licence'] or e.get('rightsEvidence')!=policy['rightsEvidence'] or not observatory.allowed_record(e['sourceId'],e['url']):continue
        detail=e.get('detail') or {}
        text='Referencia sindicada del editor. No confirma un incidente local.'
        doc=e.get('document') or {}
        if doc.get('excerpt'):
            text+=' Extracto documental breve del editor: '+clean(doc['excerpt'],350)
        if e.get('osvMetadata'):
            v=e['osvMetadata'];text+=' openEuler OSV · CVE: '+clean(', '.join(v['cves']),350)+' · Paquetes: '+clean(', '.join(v['packages']),450)+'.'
        if e.get('altMetadata'):
            a=e['altMetadata'];text+=' ALT Linux · rama '+clean(a.get('branch'),80)+' · paquete '+clean(a.get('package'),120)+' · versión '+clean(a.get('version'),100)+'.'
        if e.get('kevMetadata'):
            k=e['kevMetadata'];text+=' CISA KEV: '+clean(k.get('shortDescription'),650)+'. Medida oficial: '+clean(k.get('requiredAction'),350)+'.'
        if e.get('nvidiaMetadata'):
            nv=e['nvidiaMetadata'];text+=' NVIDIA PSIRT · '+nv['cve']+' · boletín '+nv['bulletin']+' · productos: '+clean('; '.join(dict.fromkeys(x['product'] for x in nv['products'])),650)+'. Consultar versiones y correcciones en CSAF original.'
        if e.get('intelMetadata'):
            k=e['intelMetadata'];text+=' Intel CSAF · CVE: '+clean(', '.join(k['cves']),400)+'.'
        if e.get('debianMetadata'):
            k=e['debianMetadata'];text+=' Debian · CVE: '+clean(', '.join(k['cves']),400)+'.'
        if e.get('bodhiMetadata'):
            k=e['bodhiMetadata'];text+=' Fedora Bodhi · compilaciones: '+clean(', '.join(k['builds']),400)+'.'
        if e.get('nvdMetadata'):
            n=e['nvdMetadata'];text+=' Estado indicado en NVD: '+clean(n['vulnStatus'],70)+'; última modificación: '+clean(n['lastModified'],70)+'.'
            products='; '.join(x['vendor']+' '+x['product'] for x in n.get('products',[]))
            if products:text+=' Productos citados: '+clean(products,500)+'.'
            if n.get('cwes'):text+=' CWE: '+clean(', '.join(n['cwes']),200)+'.'
            scores='; '.join(str(x['baseScore'])+' (CVSS '+x['version']+', '+x['source']+')' for x in n.get('scores',[]))
            if scores:text+=' Puntuaciones originales: '+clean(scores,400)+'.'
            if e.get('relatedKev'):text+=' Referencia relacionada CISA KEV: '+clean(e['relatedKev']['title'],240)+'.'
        if e.get('securityFixes'):
            fixes='; '.join(x['version']+' · '+', '.join(x['cves']) for x in e['securityFixes'])
            text+=' Ajustes registrados por Alpine SecDB (CC BY-SA 4.0): '+clean(fixes,1000)+' · Fuente de datos: '+clean(e.get('structuredSource',''),200)
        if e.get('manufacturerReference'):
            text+=' NVD cita este enlace del fabricante: '+clean(e['manufacturerReference'],600)
        if detail:
            text+=' Resumen público del editor: '+clean(detail.get('summary'),1200)
            cves=[c for c in detail.get('cves',[])[:20] if isinstance(c,str) and re.fullmatch(r'CVE-\d{4}-\d{4,}',c)]
            if cves:text+=' CVE: '+', '.join(cves)
        r=make('observatorio',e['id'],e['title'],text,e['url'],e['licence']+' · proyección pública; consultar original y excepciones',(e['tags'] if 'tagEngine' in e else tag_engine.observe(e)['tags']),e['publisher'],e.get('published') or '',e['rightsEvidence'])
        if r:out.append(r)
    if atlas.get('classification')=='conceptual_not_observed':
        for x in atlas['cards']:
            code=x.get('codigo','')
            if not re.fullmatch(r'(?:CRIT|LINUX)-\d{3}',code):continue
            tags=list(x.get('tags',[]))+list(formative_trees.atlas_tags().get(code,()))
            if x.get('disciplina')=='analisis_riesgos':tags.append('riesgos')
            text='Ejercicio ficticio; no hecho observado. '+' · '.join(clean(x.get(k),380) for k in ('scenario','evidence','focus','action','closure'))
            r=make('atlas',code,x['title'],text,'https://fox.ask-jeeves.pro/ficha-'+code.lower()+'.html','CC BY 4.0 · concepto Avatar, ampliación editorial AlaWise',derived('atlas',tags,x['title'],'Avatar · Fox Malapinta / AlaWise'),'Avatar · Fox Malapinta / AlaWise',rights_evidence='https://creativecommons.org/licenses/by/4.0/')
            if r:out.append(r)
    if state is not None:
        from . import bugzilla_cache, tracker_ids
        for b in bugzilla_cache.records(state):
            provider=tracker_ids.provider(b['reference']);publisher=tracker_ids.LABEL[provider]
            tags=['sistemas','riesgos','linux','mantenimiento','procedencia','derechos','referencia']
            tags.append({'redhat':'redhat','debian':'debian','alpine':'alpine'}[provider])
            if b.get('resolution')=='FIXED' or b.get('fixedVersions'):tags.extend(['gestion-parches','remediacion'])
            if b.get('product','').casefold().startswith('fedora'):tags.append('fedora')
            if b.get('cves'):tags.append('cve')
            title=publisher+' '+str(b['id'])+' · '+str(b.get('product') or b.get('package') or b.get('sourcePackage') or b.get('state') or b.get('status') or '')
            detail='Ficha pública cotejada. '+ ' · '.join(k+': '+str(b[k]) for k in ('product','component','package','sourcePackage','version','status','state','resolution','severity','priority','target_milestone','fixedVersions','foundVersions','creationTime','lastChangeTime','closedTime') if b.get(k))
            if b.get('cves'):detail+=' · Alias CVE publicados: '+', '.join(b['cves'])
            detail+=' · Estado del ticket no equivale a parche instalado; cotejar boletín y versión.'
            r=make('bugzilla',b['reference'],title,detail,b['sourceUrl'],b['rights'],tags,publisher,b.get('lastChangeTime') or '',b['rightsEvidence'])
            if r:out.append(r)
    return out
def pick(query,profile,collection,tag,model,snapshot=None,lib=None,atlas=None,k=10,state=None,theme=""):
    if profile not in PROFILES or collection not in COLLECTIONS or model not in MODELS:raise ValueError('Selección no válida')
    if len(query)>240 or len(tag)>64 or any(ord(c)<32 for c in query+tag):raise ValueError('Consulta demasiado larga o inválida')
    if collection=='observatorio' and snapshot is None:raise ValueError('Instantánea del observatorio no disponible')
    if theme and collection not in ('catedra','catedra-v2'):raise ValueError('La selección de subrama requiere la colección catedra')
    if collection in ('catedra','catedra-v2'):
        from . import catedra_rag,mechanical_map
        curriculum,source_rows=(catedra_rag.documents() if collection=='catedra' else mechanical_map.documents())
        if theme and theme not in {r['id'] for r in source_rows}:raise ValueError('Subrama Cátedra desconocida')
        if theme and profile!='all' and not any(r['id']==theme and profile in r['tags'] for r in source_rows):raise ValueError('La subrama no pertenece a la disciplina seleccionada')
        if theme:source_rows=[r for r in source_rows if r['id']==theme]
    else:source_rows=records(snapshot,lib,atlas,state)
    rows=[r for r in source_rows if (profile=='all' or profile in r['tags'] or (profile=='riesgos' and 'analisis_riesgos' in r['tags'])) and (collection=='all' or r['collection']==collection) and (not tag or norm(tag) in {norm(t) for t in r['tags']})]
    terms=set(tokens(query)); bags=[tokens(r['title']+' '+r['text']+' '+' '.join(r['tags'])+' '+r['publisher']) for r in rows]
    df=Counter(t for b in bags for t in set(b) if t in terms)
    av=max(1,sum(map(len,bags))/max(1,len(bags)));scores=[]
    for r,b in zip(rows,bags):
        f=Counter(b);s=0.0
        for t in sorted(terms):
            if not f[t]:continue
            idf=math.log(1+(len(rows)-df[t]+0.5)/(df[t]+0.5))
            s+=idf*(f[t]*2.2)/(f[t]+1.2*(0.25+0.75*len(b)/av))
        if not terms or s>0 or theme:scores.append((round(s,8),r))
    selected=sorted(scores,key=lambda a:(-a[0],a[1]['collection'],a[1]['id']))[:min(12,max(1,k))]
    entries=[dict(r,score=s) for s,r in selected]
    result={'schemaVersion':1,'caseUse':'orientacion-formativa-fox','mode':'monomodel-assisted-preset','modelPreset':model,'profile':profile,'collection':collection,'tag':tag,'query':query,'observatoryGeneratedAt':(snapshot or {}).get('generatedAt'),'observatoryAvailable':snapshot is not None,'matches':len(scores),'entries':entries,'contextSha256':hashlib.sha256(stable(entries).encode()).hexdigest(),'note':'Sólo datos públicos: referencias bibliográficas, proyección de avisos sindicados, fichas públicas Bugzilla cotejadas y ejercicios ficticios separados. No inferencia ni ingesta de textos de derechos no confirmados.'}
    if collection=='catedra':
        result['theme']=theme
        result['curriculum']={k:curriculum[k] for k in ('schema','layout','principle','accessibility','commonObligations','sourceSha256')}
        result['curriculum']['mapSha256']=catedra_rag.APPROVED_SHA256
        result['note']=catedra_rag.SCOPE+' El plano no evalúa ni acredita jugadores, no modifica el juego y no sustituye fuentes documentales.'
    if collection=='catedra-v2':
        result['theme']=theme
        result['curriculum']={k:curriculum[k] for k in ('schema','layout','principle','accessibility','commonObligations','sourceSha256')}
        result['curriculum'].update(mapSha256=mechanical_map.MAP_SHA,mechanicalMapSha256=mechanical_map.MECHANICAL_SHA,branches=48,connections=67,candidateTagsActive=False)
        result['note']=mechanical_map.SCOPE+' La matriz no adjudica pruebas, no altera la partida; hardware sin fichas Atlas propias.'
    return result
def page():
    e=html.escape
    from . import catedra_rag,mechanical_map
    opts=lambda d:''.join(f'<option value="{e(k)}">{e(v)}</option>' for k,v in d.items())
    p='<p class="intro">Genera un contexto documental para una sola consulta. Selecciona un modelo: los tres de Excalibur o una API externa con tu propia credencial. El índice y las referencias no dependen del modelo.</p><div class="notice">Exportación pública determinista, sin inferencia remota. Cátedra se consulta explícitamente: no se mezcla en Todos. La subrama opcional solo se aplica a Cátedra. No introduzcas datos personales, incidentes privados, contraseñas ni claves API: la consulta de exportación viaja en la URL. La exportación no ejecuta el modelo. Para contar tokens, consultar un modelo local o utilizar tu API, abre el formulario de inferencia separado.</div>'
    p+=f'<section class="panel"><h2>Generador RAG · monomodel assisted</h2><form method="get" action="/rag-export.html"><p><label for="query">Consulta formativa</label><br><input id="query" name="q" maxlength="240" size="45" placeholder="PostQuantum, HNDL, copia de seguridad"></p><p><label for="profile">Disciplina</label><br><select id="profile" name="profile">{opts(PROFILES)}</select></p><p><label for="collection">Conjunto</label><br><select id="collection" name="collection">{opts(COLLECTIONS)}</select></p><p><label for="theme">Subrama opcional (24 fundamentos v1 / 48 ramas v2)</label><br><select id="theme" name="theme">{opts(dict([("", "Selección automática"), *mechanical_map.options().items()]))}</select></p><p><label for="tag">Etiqueta opcional (p. ej. PostQuantum)</label><br><input id="tag" name="tag" maxlength="64" list="rag-tags">{tag_options()}</p><p><label for="model">Un único modelo</label><br><select id="model" name="model">{opts(MODELS)}</select></p><button type="submit">Generar RAG JSON</button></form></section>'
    p+='<p class="notice"><a href="/consultar-rag.html">Contador de tokens y consulta asistida · abrir formulario de modelos</a></p><section class="panel"><h2>Caso de uso</h2><p>Formación de sysadmins: orientación, contraste y decisiones justificadas en las cuatro disciplinas. Las fichas Atlas son ficción; los boletines se citan según editor y derechos; el observatorio no implica incidentes locales. El modelo formula una respuesta con fuentes, no acredita pruebas ni autoriza rastreos.</p><p><a href="https://fox.t42.pro/">Entrar al juego de FOX T42</a> · <a href="/biblioteca.html">Consultar biblioteca</a> · <a href="https://github.com/1wise/fox.malapinta.es/tree/edicion/fox-crawler-preliminar">Git del proyecto y cliente privado</a></p></section>'
    return library.layout('Taller RAG',p)
