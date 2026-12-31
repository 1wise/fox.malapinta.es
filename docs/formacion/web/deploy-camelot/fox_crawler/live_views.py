"""Production documentary pages, rendered from the same atomic public snapshot."""
from __future__ import annotations
import datetime as dt
import json,re
from collections import Counter
from pathlib import Path
from . import observatory as o
from . import library as lib
ROOT=Path(__file__).resolve().parent.parent
DIST=ROOT/'dist'
CORE={'index','informe','tags','crawler','permissions'}
esc=o.esc

def fresh(d):
    try:
        age=(dt.datetime.now(dt.timezone.utc)-dt.datetime.fromisoformat(d['generatedAt'])).total_seconds()
        return -60<=age<=900
    except (ValueError,TypeError,KeyError):return False

def runtime(d):
    if d is None:
        return {'connected':False,'fresh':False,'generatedAt':None,'enabledSourceIds':None,'lastAttempt':None,'publicCount':None,'totalDistinct':None,'tagCounts':{}}
    return {'connected':True,'fresh':fresh(d),'generatedAt':d['generatedAt'],'enabledSourceIds':d['enabledSourceIds'],'lastAttempt':d['lastAttempt'],'publicCount':len(d['entries']),'totalDistinct':d['totalDistinct'],'tagCounts':dict(Counter(t for e in d['entries'] for t in e['tags'])),'enrichedCount':d.get('enrichedCount',0),'totalEnrichedCount':d.get('totalEnrichedCount',0),'pendingEnrichmentCount':d.get('pendingEnrichmentCount',0),'structuredEnrichedCount':d.get('structuredEnrichedCount',0),'documentCount':d.get('documentCount',0),'enrichmentBySource':d.get('enrichmentBySource',{}),'enrichmentStatus':d.get('enrichmentStatus',[]),'detailLastAttempt':d.get('detailLastAttempt')}

def report(d):
    r=json.loads((DIST/'informe.json').read_text())
    r['runtime']=runtime(d)
    r['runtime']['note']='Referencias de publicaciones externas; no son incidentes locales ni fichas del Atlas.'
    return r

def state_caption(d):
    if d is None:return '■ ESTADO NO DISPONIBLE'
    if not fresh(d):return '■ INSTANTÁNEA ANTIGUA'
    if not d['enabledSourceIds']:return '■ ONLINE · SIN FUENTES'
    return '■ ONLINE · SINDICACIÓN DOCUMENTAL'

def panel(title,body,tag=''):
    return f'<section class="panel"><div class="panel-head"><h2>{esc(title)}</h2><span class="small">{esc(tag)}</span></div>{body}</section>'

def stat(n, label):
    return f'<div class="stat"><strong>{esc(n)}</strong><span>{esc(label)}</span></div>'

def list_items(entries):
    if not entries:return '<p>Sin referencias en esta vista. No indica ausencia de alertas.</p>'
    return '<ul class="links">'+''.join('<li><a href="'+o.href(ficha=e['id'])+'">'+esc(e['title'])+'</a><br><small>'+esc(e['publisher'])+' · '+esc(e['published'] or 'fecha no indicada')+' · '+esc(e['licence'])+'</small></li>' for e in entries)+'</ul>'

def live_block(page,d):
    if d is None:return '<div class="notice"><strong>Estado operativo no disponible.</strong> El directorio y el Atlas siguen accesibles; no se presentan ceros como mediciones.</div>'
    rt=runtime(d)
    last=d['lastAttempt']
    detail_attempt=d.get('detailLastAttempt')
    detail_line='Sin intento API registrado' if not detail_attempt else f"{detail_attempt['at']} · {detail_attempt['reference']} · {detail_attempt['outcome']} · HTTP {detail_attempt['http'] if detail_attempt['http'] is not None else '—'}"
    attempt='Sin intento registrado' if not last else f"{last['at']} · {last['source_id']} · {last['outcome']} · HTTP {last['http'] if last['http'] is not None else '—'}"
    block='<div class="notice"><strong>'+esc(state_caption(d))+'</strong> · Generada '+esc(d['generatedAt'])+' · metadatos de editor, no alertas detectadas en infraestructura propia.</div>'
    if page in CORE:
        block+='<div class="stats">'+stat(len(d['enabledSourceIds']),'CANALES HABILITADOS')+stat(d['totalDistinct'],'REFERENCIAS DISTINTAS')+stat(len(d['entries']),'REFERENCIAS CONSULTABLES')+stat(d.get('totalEnrichedCount',0),'FICHAS ENRIQUECIDAS ÚNICAS')+stat(d.get('pendingEnrichmentCount',0),'PENDIENTES DE ENRIQUECER')+stat(d.get('enrichedCount',0),'API CERT-FR')+stat(d.get('documentCount',0),'FICHAS CON CONTENIDO DOCUMENTAL')+stat(d.get('nvdRecordCount',0),'FICHAS CVE NVD')+stat(d.get('structuredEnrichedCount',0),'FICHAS ESTRUCTURADAS')+stat(d.get('alpineRecordCount',0),'FICHAS SECDB ALPINE')+stat(288,'FICHAS FORMATIVAS (ATLAS)')+'</div>'
        block+=o.enrichment_panel(d)
        block+=panel('Estado operativo','<p>Último intento: '+esc(attempt)+'</p><p>Último enriquecimiento API: '+esc(detail_line)+'</p><p>Canales habilitados: '+esc(', '.join(d['enabledSourceIds']) or 'ninguno')+'</p><p>Referencias por canal: '+esc(str(d.get('sourceCounts',{})))+'</p><p><a href="/observatorio.json">Consultar datos JSON</a> · <a href="/observatorio.html">Observatorio completo</a></p>')
    if page in ('index','informe','crawler','permissions'):
        policy=o.load_policy()
        rows=[]
        statuses={x['id']:x for x in d.get('channelStatus',[])}
        for sid in d['enabledSourceIds']:
            x=policy.get(sid)
            if x:
                rows.append('<li>'+'<a href="'+o.href(source=sid)+'">'+esc(x['label'])+'</a> · '+esc(d.get('sourceCounts',{}).get(sid,0))+' referencias · '+esc(statuses.get(sid,{}).get('status','pendiente'))+' · '+esc(('proveedor pausado · ' if statuses.get(sid,{}).get('providerPaused') else '')+(statuses.get(sid,{}).get('detail') or ''))+' · <a href="'+esc(x['accessEvidence'])+'">Canal</a> · <a href="'+esc(x['rightsEvidence'])+'">Derechos</a></li>')
        if page in ('index','permissions','informe'):
            international=json.loads((o.ROOT/'data/international.json').read_text())
            rows_int=[]
            for x in international['editors']:
                rows_int.append('<li><a href="/biblioteca-editor-'+esc(x['id'])+'.html">'+esc(x['name'])+'</a> · '+esc(x['country'])+' · '+esc(x['status'])+' · '+esc(x['rights'])+'</li>')
            block+=panel('Cobertura internacional y fabricantes','<ul>'+''.join(rows_int)+'</ul><p>Solo los canales con autorización pública documentada o metadatos factuales permitidos están activos. Directorio no equivale a crawler habilitado.</p>')
        block+=panel('Canales activos por editor','<ul>'+''.join(rows)+'</ul><p>This product uses data from the NVD API but is not endorsed or certified by the NVD.</p>')
    if page in ('index','informe','tags'):
        counts=rt['tagCounts']
        cloud='<div class="tag-cloud">'+''.join(f'<a href="{o.href(tag=t)}" style="font-size:{1+0.55*(n/max(counts.values()))**0.5:.2f}rem">{esc(o.LABELS.get(t,t))} <small>S {n}</small></a>' for t,n in sorted(counts.items(),key=lambda x:(-x[1],x[0])))+'</div>' if counts else '<p>Sin referencias etiquetadas.</p>'
        block+=panel('Nube de referencias sindicadas',cloud+'<p class="small">S = documentos sindicados consultables; F = fuentes del directorio y A = Atlas, recuentos independientes. Etiquetas por canal y campos documentales de producto; no gravedad técnica.</p>')
        block+=panel('Últimas referencias sindicadas',list_items(sorted(d['entries'],key=lambda e:(e.get('published') or '',e['observed']),reverse=True)[:12])+'<p><a href="/observatorio.html">Ver todas las referencias y fichas</a></p>')
    elif page.startswith('tag-'):
        t=page[4:];entries=[e for e in d['entries'] if t in e['tags']]
        block+=panel('Referencias sindicadas · '+o.LABELS.get(t,t),'<p>'+str(len(entries))+' en esta etiqueta.</p>'+list_items(entries[:12])+'<p><a href="'+o.href(tag=t)+'">Ver todas</a></p>')
    elif page.startswith('source-'):
        sid=page[7:];entries=[e for e in d['entries'] if e['sourceId']==sid or (sid=='eu-cert' and e['sourceId'].startswith('eu-cert-'))]
        block+=panel('Estado real de esta fuente','<p>'+('Habilitada' if any(x==sid or (sid=='eu-cert' and x.startswith('eu-cert-')) for x in d['enabledSourceIds']) else 'No habilitada')+' · '+str(len(entries))+' referencias visibles.</p>'+list_items(entries[:12]))
    elif page=='crawler':
        block+=panel('Operación local','<p>El timer comprueba los turnos cada cinco minutos: una consulta por canal cada 24 h y al menos 11 minutos entre consultas al mismo proveedor. Los proveedores independientes se atienden en una sola ronda secuencial; no esperan a los demás. Sin habilitación automática de nuevas fuentes.</p><pre>sudo systemctl enable --now fox-ask-jeeves-tick.timer\nsudo systemctl start fox-ask-jeeves-tick.service\nsudo fox-noc status</pre><p>Estos comandos se ejecutan en Camelot; no hay controles de escritura públicos.</p>')
    return block

def render_doc(page,d):
    if not re.fullmatch(r'[a-z0-9_-]+',page):raise FileNotFoundError(page)
    if page=='biblioteca' or page.startswith('biblioteca-'):return lib.render(page)
    f=DIST/(page+'.html')
    if not f.is_file() or f.is_symlink() or f.resolve().parent!=DIST.resolve():raise FileNotFoundError(page)
    text=f.read_text(encoding='utf-8')
    if page=='contacto':return text
    nav='<li><a href="https://fox.malapinta.es/noc-observatorio.html">Guild · Observatorio</a></li><li><a href="/taller-rag.html">RAG / modelos</a></li><li><a href="/noc-formacion.html">Árboles formativos</a></li><li><a href="/catedra/">Cátedra · mapa mental</a></li><li><a href="/noc-etiquetas.html">Nube común</a></li><li><a href="https://fox.t42.pro/">FOX T42 · Juego</a></li><li><a href="/biblioteca.html">Biblioteca</a></li><li><a href="/contacto.html">Contacto</a></li><li><a href="https://github.com/1wise/fox.malapinta.es/tree/main">Git</a></li>'
    if page=='terminal':
        text=text.replace('<body>','<body><p><a href="https://fox.malapinta.es/noc-observatorio.html">Guild</a> | <a href="/taller-rag.html">RAG / modelos</a> | <a href="/noc-formacion.html">Árboles formativos</a> | <a href="/catedra/">Cátedra · mapa mental</a> | <a href="/noc-etiquetas.html">Nube común</a> | <a href="https://fox.t42.pro/">Juego FOX T42</a> | <a href="/biblioteca.html">Biblioteca</a> | <a href="/biblioteca-postquantum.html">PostQuantum</a> | <a href="https://t42.pro/contacto/?origen=fox-ask-jeeves&amp;pagina=/terminal.html">Contacto directo</a> | <a href="https://github.com/1wise/fox.malapinta.es/tree/main">Git</a></p>',1)
    else:
        text=text.replace('</ul></header>',nav+'</ul></header>',1)
    if page=='observatorio':raise FileNotFoundError(page)
    text=text.replace('■ OFFLINE · PREVIEW',esc(state_caption(d)),1)
    text=text.replace('Prototipo visual independiente. Sin recogida activa, sin telemetría y sin aval institucional.','FOX independiente. Referencias públicas de canales habilitados; sin aval institucional.')
    main=re.search(r'(<main id="main" class="shell">.*?</h1>)(.*?)(</main>)',text,re.S)
    if not main:
        # Plain Links view: keep its own simple layout, with real snapshot link.
        if page=='terminal':
            return text.replace('<body>','<body>'+live_block(page,d),1)
        return text
    block=live_block(page,d)
    body=main.group(2)
    if page=='suscripciones':body+=lib.subscription_fragment()
    if page=='tags':body='<section class="panel"><h2>Nube de todos los corpus</h2><p><a href="/noc-etiquetas.html">Nube común · archivo, observatorio, Atlas y biblioteca</a> · <a href="/noc-formacion.html">Árboles formativos</a></p></section>'+body+lib.tag_block()
    if page=='index':block+='<section class="panel"><h2>Orientación formativa · un modelo por consulta</h2><p>Corpus documental exportable; consulta asistida con Gemma, DeepSeek, GPT-OSS o una API externa elegida. Sin votación entre modelos ni acceso público a credenciales.</p><p><a href="/taller-rag.html">Abrir generador RAG</a> · <a href="https://fox.t42.pro/">Ir al juego FOX T42</a></p></section><p><a href="/biblioteca.html">Biblioteca por editores</a> · <a href="/biblioteca-postquantum.html">PostQuantum</a> · <a href="/suscripciones.html#biblioteca-canales">Canales ampliados</a></p>'
    if page in CORE and page!='tags':
        body='<details class="panel"><summary>Archivo documental de diseño · anterior a la conexión</summary><p>Los estados de esta sección son los del prototipo inicial; la medición operativa vigente figura arriba.</p>'+body+'</details>'
    else:
        body=body.replace('Rastreo: NO','Registro base: no activa canales').replace('Ninguna fuente está habilitada.','El directorio base no habilita canales; el estado operativo figura arriba.').replace('DESHABILITADO','REGISTRO BASE')
        if page=='tags':body='<h2>Directorio y Atlas · clasificación documental</h2>'+body
    return text[:main.start()]+main.group(1)+block+body+main.group(3)+text[main.end():]
