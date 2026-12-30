"""Separately curated publisher library; no network or mailbox access."""
from __future__ import annotations
import html,json,re
from pathlib import Path
from urllib.parse import urlsplit
from collections import Counter
from . import tag_engine
from urllib.parse import quote
ROOT=Path(__file__).resolve().parent.parent
DATA=ROOT/'dist'/'biblioteca.json'
ID=re.compile(r'[a-z0-9][a-z0-9_-]{0,95}\Z')
DATE=re.compile(r'\d{4}(?:-\d{2}(?:-\d{2})?)?\Z')
STAT={'verified':'Canal documentado / acceso oficial','documented-pending':'Alta o formato por verificar','documentary':'Referencia documental; no es alta confirmada'}
NAV='<p><a href="/index.html">Consola</a> · <a href="/observatorio.html">Observatorio</a> · <a href="/biblioteca.html">Biblioteca</a> · <a href="/taller-rag.html">RAG / modelos</a> · <a href="https://fox.t42.pro/">Juego FOX T42</a> · <a href="https://fox.malapinta.es/noc-observatorio.html">Guild</a> · <a href="/suscripciones.html">Suscripciones</a> · <a href="/biblioteca-postquantum.html">PostQuantum</a> · <a href="/contacto.html">Contacto</a> · <a href="https://github.com/1wise/fox.malapinta.es/tree/edicion/fox-crawler-preliminar">Git</a></p>'
def esc(v):return html.escape(str(v or ''),quote=True)
def safe_url(v):
    if not isinstance(v,str) or len(v)>1500 or any(c.isspace() or ord(c)<32 for c in v):return False
    try:
        u=urlsplit(v)
        return u.scheme=='https' and bool(u.hostname) and not u.username and not u.password and (u.port is None or u.port==443)
    except ValueError:return False
def link(url,label):
    return f'<a href="{esc(url)}" rel="noopener noreferrer">{esc(label)}</a>' if safe_url(url) else esc(label)+' (enlace no verificado)'
def publisher_link(p):return f'<a href="/biblioteca-editor-{esc(p["id"])}.html">{esc(p["name"])}</a>'
def data():
    d=json.loads(DATA.read_text(encoding='utf-8'))
    if d.get('schemaVersion')!=1 or d.get('collectionMode')!='referencias-editoriales':raise ValueError('Biblioteca incompatible')
    # Built-in directory entry; merge without rewriting the operator's curated library.
    if not any(p.get('id')=='nvd' for p in d['publishers']):
        d['publishers'].append({'id':'nvd','name':'NIST · National Vulnerability Database (NVD)','group':'CERT, CSIRT e instituciones','home':'https://nvd.nist.gov/','sources':['nvd-cve'],'tags':['nvd','cve','api'],'channels':[
            {'id':'nvd-api','title':'NVD CVE API 2.0 · consulta documental','kind':'api','status':'verified','url':'https://services.nvd.nist.gov/rest/json/cves/2.0','signup':None,'evidence':'https://nvd.nist.gov/developers/vulnerabilities','note':'Consulta general incremental en FOX; sin simular un catálogo histórico completo.','rights':'Campos factuales, condiciones de uso NVD y advertencia de no aval.','rightsEvidence':'https://nvd.nist.gov/developers/terms-of-use'},
            {'id':'nvd-notifications','title':'Actualizaciones técnicas NVD por correo','kind':'email','status':'verified','url':'https://nvd.nist.gov/developers/start-here','signup':'https://nvd.nist.gov/developers/start-here','evidence':'https://nvd.nist.gov/developers/start-here','note':'El editor documenta la lista técnica GovDelivery; abrir su página para inscripción voluntaria.','rights':'Referencia a canal de suscripción; no alta automática.','rightsEvidence':'https://nvd.nist.gov/developers/terms-of-use'}],'documents':[],'notes':[]})
    international=json.loads((ROOT/'data/international.json').read_text())
    existing={p['id'] for p in d['publishers']}
    for x in international['editors']:
        if x['id'] in existing:continue
        active=x['status'].startswith('active')
        d['publishers'].append({'id':x['id'],'name':x['name'],'group':'Cobertura internacional · '+x['country'],'home':x['home'],'sources':x['sources'],'tags':['referencia'],'channels':[{'id':x['id']+'-international','title':'Canal oficial '+x['language'],'kind':'api' if active else 'documentary','status':'verified' if active else 'documented-pending','url':x['channel'],'signup':None,'evidence':x['evidence'],'note':x['note'],'rights':x['rights'],'rightsEvidence':x['rightsEvidence']}],'documents':[],'notes':[x['note']]})
    return tag_engine.library_view(d)
def docs(d):
    return [(p,x) for p in d['publishers'] for x in p['documents']]
def counts(d):
    return len(d['publishers']),sum(len(p['channels']) for p in d['publishers']),len(docs(d))
def tag_link(t):
    return '/biblioteca-postquantum.html' if t=='PostQuantum' else '/biblioteca-tag-'+quote(t.lower(),safe='')+'.html'
def tag_block(d=None):
    d=d or data(); c=Counter(t for _,x in docs(d) for t in set(x['tags']))
    return '<section class="panel"><h2>Biblioteca documental · B</h2><p>Las etiquetas B cuentan referencias editoriales, no incidencias del observatorio ni fichas del Atlas.</p><div class="tag-cloud">'+''.join(f'<a href="{esc(tag_link(t))}">{esc(t)} <small>B {n}</small></a>' for t,n in sorted(c.items(),key=lambda a:(a[0]!='PostQuantum',-a[1],a[0])))+'</div><p><a href="/biblioteca.html">Explorar por editor</a></p></section>'
def layout(title,body):
    return '<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>'+esc(title)+' | FOX Ask-Jeeves</title><link rel="icon" href="/fox.svg"><link rel="stylesheet" href="/noc.css"></head><body><main class="shell"><p class="eyebrow">FOX // BIBLIOTECA DOCUMENTAL</p><h1>'+esc(title)+'</h1>'+NAV+body+'</main><footer>FOX / OpenMinds · Referencias documentales · <a href="/biblioteca.json">JSON</a> · <a href="/contacto.html">Contacto institucional</a></footer></body></html>'
def evidence(x):
    return '<details><summary>Origen de etiquetas</summary><ul>'+''.join('<li>'+esc(k)+': '+esc(', '.join(v))+'</li>' for k,v in x.get('tagEvidence',{}).items())+'</ul></details>'
def doc_card(p,x):
    tags=' '.join('<a class="pill cyan" href="'+esc(tag_link(t))+'">'+esc(t)+'</a>' for t in x['tags'])
    return '<article class="panel" id="'+esc(x['id'])+'"><h2>'+link(x['url'],x['title'])+'</h2><p>'+publisher_link(p)+' · '+esc(x['date'])+' · '+esc(x['kind'])+' · REFERENCIA</p><p>'+esc(x['note'])+'</p><p>'+tags+'</p>'+evidence(x)+'<p class="small">Derechos: '+esc(x['rights'])+(' · '+link(x['rightsEvidence'],'Política del editor') if safe_url(x.get('rightsEvidence')) else '')+'</p><p>'+link(x['url'],'Consultar original en el editor')+'</p></article>'
def channel_card(c):
    return '<li class="source"><div><h3>'+esc(c['title'])+'</h3><p>'+esc(c['kind'])+' · '+esc(STAT[c['status']])+'</p><p>'+esc(c['note'])+'</p><p>'+link(c['url'],'Consultar canal')+(' · '+link(c['signup'],'Alta / recepción oficial') if c['status']=='verified' and safe_url(c.get('signup')) else '')+' · '+link(c['evidence'],'Evidencia documental')+'</p>'+('<p class="small">'+esc(c['rights'])+(' · '+link(c['rightsEvidence'],'Derechos') if safe_url(c.get('rightsEvidence')) else '')+'</p>' if c['rights'] else '')+'</div></li>'
def subscription_fragment(d=None):
    d=d or data()
    count=sum(bool(c.get('signup')) and c['status']=='verified' for p in d['publishers'] for c in p['channels'])
    groups={}
    for p in d['publishers']:groups.setdefault(p['group'],[]).append(p)
    main='<section class="panel" id="biblioteca-canales"><div class="panel-head"><h2>Capítulo IV · Canales de editores y mantenimiento</h2><span class="small">DIRECTORIO AMPLIADO · SIN ALTAS AUTOMÁTICAS</span></div><p>Biblioteca y canales: '+str(count)+' vías de alta/recepción documentadas; incluye los canales ya presentes en el directorio base. Las demás referencias distinguen foros, archivos, API y altas pendientes. No se inicia ninguna suscripción ni se cambia el crawler.</p>'
    for group,ps in sorted(groups.items()):
        main+='<h3>'+esc(group)+'</h3><ul class="cards">'
        for p in ps:
            main+='<li class="source"><div><h3>'+publisher_link(p)+'</h3>'
            for c in p['channels']:
                main+='<p>'+esc(c['title'])+' · '+(link(c['signup'],'Alta oficial') if c['status']=='verified' and safe_url(c.get('signup')) else link(c['url'],STAT[c['status']]))+'</p>'
            if not p['channels']:main+='<p>Sin canal de suscripción verificado.</p>'
            main+='</div></li>'
        main+='</ul>'
    return main+'</section>'
def render(page):
    d=data(); pmap={p['id']:p for p in d['publishers']}
    if page=='biblioteca':
        np,nc,nd=counts(d); nq=sum('PostQuantum' in x['tags'] for _,x in docs(d))
        h='<p class="intro">Boletines, comunicaciones, documentos oficiales, guías y canales de mantenimiento, organizados por editor. La colección no es el observatorio de incidencias. Se publica una ficha bibliográfica y un enlace original, no el cuerpo de correos personales o de documentos protegidos.</p><div class="stats">'
        for a,b in [(np,'EDITORES'),(nc,'CANALES DOCUMENTADOS / CANDIDATOS'),(nd,'REFERENCIAS BIBLIOGRÁFICAS'),(nq,'POSTQUANTUM')]:
            h+=f'<div class="stat"><strong class="num cyan">{a}</strong><span>{b}</span></div>'
        h+='</div><p class="notice"><a href="/biblioteca-postquantum.html">PostQuantum · HNDL y criptoagilidad</a> · <a href="/suscripciones.html#biblioteca-canales">Capítulo IV: suscripciones</a> · <a href="/biblioteca.json">Exportar referencias JSON</a></p>'
        groups={}
        for p in pmap.values():groups.setdefault(p['group'],[]).append(p)
        for g,ps in sorted(groups.items()):
            h+='<section class="panel"><h2>'+esc(g)+'</h2><ul class="cards">'
            for p in ps:h+='<li class="source"><div><h3>'+publisher_link(p)+'</h3><p>'+str(len(p['documents']))+' referencias · '+str(len(p['channels']))+' canales documentados/candidatos</p></div></li>'
            h+='</ul></section>'
        return layout('Biblioteca por editores',h+tag_block(d))
    if page=='biblioteca-postquantum':
        h='<div class="notice"><strong>PostQuantum · Harvest Now, Decrypt Later (HNDL).</strong> La confidencialidad de una información depende también del plazo durante el que debe permanecer protegida. El ejercicio formativo consiste en inventariar dependencias criptográficas, estimar su horizonte de protección y planificar una transición verificable. No equivale a una alerta explotada.</div>'
        items=[(p,x) for p,x in docs(d) if 'PostQuantum' in x['tags']]
        return layout('PostQuantum',h+''.join(doc_card(p,x) for p,x in sorted(items,key=lambda i:i[1]['date'],reverse=True)))
    if page.startswith('biblioteca-tag-'):
        key=page[len('biblioteca-tag-'):]
        items=[(p,x) for p,x in docs(d) if any(t.lower()==key for t in x['tags'])]
        if not items:raise FileNotFoundError(page)
        return layout('Etiqueta · '+key,''.join(doc_card(p,x) for p,x in items))
    if page.startswith('biblioteca-editor-'):
        p=pmap.get(page[len('biblioteca-editor-'):])
        if p is None:raise FileNotFoundError(page)
        h='<p class="notice">'+esc(p['group'])+' · Sección editorial. Los documentos no se redistribuyen automáticamente.</p>'
        if p['home']:h+='<p>'+link(p['home'],'Portal oficial')+'</p>'
        if p['id']=='nvidia-psirt':h+='<p>Índices PSIRT: '+' · '.join(f'<a href="/observatorio.html?source={esc(s)}">{esc(s.rsplit("-",1)[-1])}</a>' for s in p['sources'])+'</p>'
        elif p['sources']:h+='<p>Directorio FOX: '+' · '.join(f'<a href="/source-{esc(s)}.html">{esc(s)}</a>' for s in p['sources'])+'</p>'
        if p['id']=='cert-fr':h+='<p><a href="/observatorio.html">Consultar referencias sindicadas CERT-FR en vivo</a></p>'
        if 'nvd-cve' in p['sources']:h+='<p><a href="/observatorio.html?source=nvd-cve">Consultar todas las fichas NVD de FOX</a></p>'
        h+='<section class="panel"><h2>Suscripciones, foros y canales oficiales</h2><ul class="cards">'+''.join(channel_card(c) for c in p['channels'])+'</ul>'
        if not p['channels']:h+='<p>Sin canal de alta verificado.</p>'
        h+=''.join('<p class="small">'+esc(n)+'</p>' for n in p['notes'])+'</section><h2>Boletines y documentos referenciados</h2>'
        h+=''.join(doc_card(p,x) for x in sorted(p['documents'],key=lambda x:x['date'],reverse=True)) or '<p>No hay documentos seleccionados actualmente; la sección está preparada para futuras referencias editoriales.</p>'
        return layout(p['name'],h)
    raise FileNotFoundError(page)
def validate_new(doc):
    keys={'id','title','date','kind','url','tags','rights','rightsEvidence','note','mode'}
    if set(doc)!=keys or doc['mode']!='reference-only' or not isinstance(doc['id'],str) or not ID.fullmatch(doc['id']):raise ValueError('Estructura de referencia no válida')
    if not safe_url(doc['url']) or (doc['rightsEvidence'] is not None and not safe_url(doc['rightsEvidence'])):raise ValueError('Enlace HTTPS oficial necesario')
    if not isinstance(doc['date'],str) or not DATE.fullmatch(doc['date']):raise ValueError('Fecha YYYY, YYYY-MM o YYYY-MM-DD')
    for k,limit in [('title',220),('kind',70),('rights',450),('note',450)]:
        if not isinstance(doc[k],str) or not 1<=len(doc[k])<=limit or any(ord(c)<32 for c in doc[k]):raise ValueError('Metadato de longitud o formato inválido: '+k)
    if not isinstance(doc['tags'],list) or len(doc['tags'])>12 or any(not isinstance(t,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,40}',t) for t in doc['tags']):raise ValueError('Etiquetas inválidas')
    return doc
