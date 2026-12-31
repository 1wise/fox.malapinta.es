"""Unified navigational cloud; counts are independent by corpus."""
from __future__ import annotations
import html, sqlite3
from collections import Counter
from urllib.parse import urlencode
from functools import lru_cache
from . import tag_engine, rag, formative_trees as ft, formative_dossiers as fd, mechanical_map as mm
from fox_archive import archive, archive_tags
ESC=lambda x:html.escape(str(x),quote=True)
CORPORA={'sindicado':'Observatorio (reciente)','historico':'Archivo histórico (público)','atlas':'Atlas (conceptual)','biblioteca':'Biblioteca (referencias)'}
NOC='https://fox.ask-jeeves.pro'
@lru_cache(maxsize=1)
def study_rows():
    # Static editorial corpus; tag counts regenerated at process/version change.
    rows=rag.records(snapshot=None)
    return tuple(x for x in rows if x['collection'] in ('atlas','biblioteca'))
def snapshot(live,state,tag=''):
    tax=tag_engine.registry()[0];labels=tax['labels']
    if tag and tag not in labels:raise ValueError('Unknown tag')
    samples=study_rows()
    counts={'atlas':Counter(t for x in samples if x['collection']=='atlas' for t in x['tags']),
            'biblioteca':Counter(t for x in samples if x['collection']=='biblioteca' for t in x['tags']),
            'sindicado':Counter(t for x in live['entries'] for t in x['tags']) if live is not None else None,
            'historico':None}
    metadata={'version':tax['version'],'observatoryAvailable':live is not None,'observatoryGeneratedAt':(live or {}).get('generatedAt'),'archiveAvailable':False,'archiveIndexed':None,'archivePublic':None}
    try:
        with archive.db(state/'archive',readonly=True) as c:
            hc,indexed=archive_tags.scope(c,public=True)
            metadata['archiveAvailable']=True
            metadata['archiveIndexed']=indexed
            metadata['archivePublic']=c.execute("SELECT coalesce(sum(records),0) FROM feeds WHERE source IN ('nvd','alpine')").fetchone()[0]
            counts["historico"]=hc if indexed else None
    except (OSError,sqlite3.Error):pass
    tags={k:{'label':v,**{corpus:None if cnt is None else cnt.get(k,0) for corpus,cnt in counts.items()}} for k,v in labels.items()}
    links=fd.links(tag) if tag else []
    match=[{'collection':x['collection'],'title':x['title'],'source':x['source'],'publisher':x['publisher'],'status':x['status']} for x in samples if tag and tag in x['tags']]
    mechanical,_=mm.load()
    out={'schema':'fox.tag-cloud.v1','tag':tag,'tags':tags,'groups':mm.active_groups(mechanical),'coverage':metadata,'treeLinks':links,'mechanicalLinks':mm.links(tag),'mechanicalNavigation':{'version':mechanical['version'],'status':'navigation_only','candidateTagsActive':True,'activatedHardwareTags':mechanical['activatedTags'],'mapSha256':mm.MAP_SHA,'mechanicalSha256':mm.MECHANICAL_SHA,'branches':48,'connections':67,'pendingTags':mechanical['candidateTags'],'url':'/noc-etiquetas.json'},'examples':{k:[x for x in match if x['collection']==k][:30] for k in ('atlas','biblioteca')},'countsIndependent':True,'note':'No sumar corpus: una referencia puede repetirse entre observatorio y archivo. Atlas: hipótesis ficticias. Archivo: índice derivado progresivo, Debian local excluido.'}
    if not tag:out['mechanicalMap']=mechanical
    return out
def href(path,**kwargs):return ESC(path+('?' + urlencode({k:v for k,v in kwargs.items() if v}) if any(kwargs.values()) else ''))
def render(d):
    tags=d['tags'];cov=d['coverage'];chosen=d['tag']
    out=['<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>FOX · Nube de etiquetas</title><style>body{background:#10171d;color:#e1ecf1;font:16px/1.5 monospace;margin:1rem}main{max-width:1100px;margin:auto}a{color:#70dacc}section{border:1px solid #39545b;padding:1rem;margin:.7rem 0}small{display:block;color:#b9c9cb}.tag{display:inline-block;border:1px solid #415b66;padding:.4rem;margin:.3rem;vertical-align:top;max-width:100%;overflow-wrap:anywhere}a:focus{outline:2px solid #fff}</style><main><nav><a href="/noc-referencia.html">Referencias y tendencias</a> · <a href="/noc-formacion.html">Árboles formativos</a> · <a href="/noc-archivo.html">Archivo</a> · <a href="https://fox.ask-jeeves.pro/observatorio.html">Observatorio</a> · <a href="/noc-etiquetas.json">JSON</a></nav><h1>Nube común FOX</h1><p>'+ESC(d['note'])+'</p><p>Vocabulario '+ESC(cov['version'])+' · '+ESC(len(tags))+' etiquetas. S = sindicado · H = histórico · A = Atlas · B = biblioteca.</p>']
    if cov['archiveAvailable']:out+=['<p>Histórico etiquetado: '+ESC(cov['archiveIndexed'])+' de '+ESC(cov['archivePublic'])+' referencias públicas. La indexación puede estar completándose.</p>']
    else:out+=['<p>Índice histórico no disponible.</p>']
    if not cov['observatoryAvailable']:out+=['<p>Instantánea sindicada no disponible.</p>']
    def cell(k):
        t=tags[k];vals=[t[x] for x in CORPORA]
        # Font reflects the most populous corpus, never a sum of overlapping records.
        strength=max([x for x in vals if x is not None]+[0])
        size=1+min(.45,strength**.25/14)
        cnt=' · '.join(key+' '+('—' if t[co] is None else str(t[co])) for key,co in zip(('S','H','A','B'),CORPORA))
        return '<div class="tag"><a style="font-size:'+f'{size:.2f}'+'rem" href="'+href('/noc-etiquetas.html',tag=k)+'">'+ESC(t['label'])+'</a><small>'+ESC(cnt)+'</small></div>'
    if chosen:
        t=tags[chosen]
        out+=['<section><h2>'+ESC(t['label'])+'</h2><p>'+cell(chosen)+'</p><ul><li><a href="'+href(NOC+'/observatorio.html',tag=chosen)+'">Observatorio por etiqueta</a></li><li><a href="'+href('/noc-archivo.html',tag=chosen)+'">Archivo histórico por etiqueta</a></li><li><a href="'+href(NOC+'/rag-export.html',profile='all',collection='atlas',tag=chosen,model='gemma')+'">Contexto formativo JSON (Atlas)</a></li></ul>']
        if d.get('mechanicalLinks'):
            out+=['<h3>Mechanical Intelligence · rutas de estudio</h3><p>Relación semántica, no evidencia de impacto ni correspondencia automática de una ficha.</p><ul>'+''.join('<li><a href="'+ESC(x['url'])+'">'+ESC(x['label'])+'</a> · '+('ruta principal' if x['relation']=='primary' else 'lectura complementaria')+' · <a href="'+ESC(x['ragUrl'])+'">RAG de la rama</a></li>' for x in d['mechanicalLinks'])+'</ul>']
        if d['treeLinks']:out+=['<h3>Ramas formativas y dossiers vivos</h3><ul>'+''.join('<li><a href="'+href('/noc-formacion.html',discipline=x['discipline'],theme=x['theme'])+'">'+ESC(x['label'])+'</a> · '+ESC(x['relation'])+'</li>' for x in d['treeLinks'])+'</ul>']
        for k,v in d['examples'].items():
            out+=['<h3>'+ESC(CORPORA[k])+' · hasta 30 referencias</h3><ul>'+''.join('<li><a href="'+ESC(x['source'])+'">'+ESC(x['title'])+'</a> · '+ESC(x['publisher'])+'</li>' for x in v)+'</ul>']
        out+=['<p><a href="/noc-etiquetas.html">Volver a todas</a></p></section>']
    shown=set()
    names={'disciplinas':'Disciplinas','entidades-productos-editores':'Entidades, productos y editores','ecosistemas':'Ecosistemas','hardware':'Hardware','operaciones':'Operaciones y prácticas','tecnologia':'Tecnología y componentes','temas':'Conceptos formativos','evaluacionDocumentada':'Evaluación publicada','tipoFuente':'Tipo de fuente','canal':'Canal','estadoDocumental':'Estado documental','derechos':'Derechos y procedencia'}
    for group,ids in d['groups'].items():
        ids=[k for k in ids if k in tags and k not in shown]
        shown.update(ids)
        if ids:out+=['<section><h2>'+ESC(names.get(group,group))+'</h2>'+''.join(cell(k) for k in ids)+'</section>']
    ids=sorted(set(tags)-shown,key=lambda k:tags[k]['label'].casefold())
    if ids:out+=['<section><h2>Editores y otras etiquetas</h2>'+''.join(cell(k) for k in ids)+'</section>']
    nav=d.get('mechanicalNavigation')
    if nav:out+=['<section><h2>Mechanical Intelligence · 48 ramas · 67 conexiones</h2><p>40 etiquetas hardware activas con reglas contextuales. El histórico se reindexa localmente; los recuentos parciales no indican ausencia de referencias.</p><details><summary>Ver vocabulario hardware y criterios</summary><ul>'+''.join('<li>'+ESC(v['label'])+' · '+ESC(v['activationGate'])+'</li>' for v in nav['activatedHardwareTags'].values())+'</ul></details><p><a href="/noc-etiquetas.json">Mapa mecánico JSON e índice inverso para TypeScript</a> · <a href="/catedra/">Mapa Cátedra</a></p></section>']
    return ''.join(out)+'</main></html>'
