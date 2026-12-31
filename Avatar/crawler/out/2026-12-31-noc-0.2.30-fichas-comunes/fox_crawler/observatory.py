"""Read-only automatically published bibliographic metadata, not a technical assessment."""
from __future__ import annotations
import html, json, hashlib, os, tempfile
from collections import Counter
from pathlib import Path
from urllib.parse import urlencode, urlsplit

ROOT=Path(__file__).resolve().parent.parent
TAX=json.loads((ROOT/'data/tags.json').read_text())
POLICY=json.loads((ROOT/'data/permisos-canales.json').read_text())
LABELS={**TAX['labels'],**json.loads((ROOT/'data/rag-tags-v1.3.json').read_text())['labels']}
PAGE_SIZE=30
MAX_PUBLIC=None
esc=lambda v:html.escape(str(v),quote=True)
def tags_for(sid):
    tags=set(TAX['kindDefaults']['national-cert'])|{'trazabilidad'}
    if sid=='openeuler-osv':tags|={'openeuler','linux','sistemas','api','gestion-parches'}
    elif sid=='altlinux-advisory':tags|={'altlinux','linux','sistemas','api','gestion-parches'}
    elif sid=='us-cisa':tags|={'cisa-kev','cve','gestion-parches','conjunto-datos'}
    elif sid=='intel-security':tags|={'api','csaf','intel','hardware','vendor'}
    elif sid.startswith('nvidia-psirt-'):tags|={'conjunto-datos','csaf','nvidia','hardware','vendor','cve','gestion-parches'}
    elif sid.startswith('debian-'):tags|={'debian','linux','sistemas','mantenimiento','rss','gestion-parches'}
    elif sid=='nvd-cve':tags|={'api','nvd','cve','gestion-parches'}
    elif sid=='fedora-security':tags|={'fedora','linux','sistemas','mantenimiento','api','gestion-parches'}
    elif sid.startswith('alpine-'):tags|={'alpine','linux','sistemas','mantenimiento','conjunto-datos','cve','gestion-parches'}
    elif sid in ('amd-security','arm-security','oracle-security-alerts','mongodb-security-bulletins','redhat-nvd'):tags|={'api','nvd','cve','vendor'}
    else:tags.add('rss')
    if sid=='eff':tags|={'eff','derechos-digitales'}
    if sid=='letsencrypt':tags|={'letsencrypt','criptografia','certificados'}
    if sid.startswith('fr-cert-'):tags.add('cert-fr')
    if sid.startswith('eu-cert-'):tags.add('cert-eu')
    if sid in ('fr-cert-recommandations','eu-cert-security-guidance'):tags|={'sistemas','mantenimiento','control','formacion'}
    return sorted(tags)
def load_policy():
    from . import worker as w
    return {x['sourceId']:x for x in POLICY['channels'] if x['sourceId'] in w.PILOTS}
def canonical_key(value):
    from . import worker as w
    try:
        if w.valid_link(value)!=value:return None
        if value.startswith(w.CISA_BASE):return '/cisa-kev/'+value[len(w.CISA_BASE):]
        if value.startswith(w.ALT_API+'?input='):return '/alt-advisory/'+value[len(w.ALT_API+'?input='):]
        return urlsplit(value).path.rstrip('/')
    except (TypeError,ValueError):return None
def allowed_record(sid,url):
    from . import worker as w
    p=w.PILOTS.get(sid)
    if not p or not isinstance(url,str) or w.link_for(url,p)!=url:return False
    if sid=='fr-cert-avis':return canonical_key(url).startswith('/avis/')
    if sid=='fr-cert-recommandations':return canonical_key(url).startswith('/dur/')
    return True
ENRICH_FIELDS=('detail','document','nvdMetadata','kevMetadata','intelMetadata','debianMetadata','bodhiMetadata','securityFixes','osvMetadata','altMetadata','nvidiaMetadata')
def enrichment_counts(entries):
    by=Counter(e['sourceId'] for e in entries if any(e.get(k) for k in ENRICH_FIELDS))
    return {'totalEnrichedCount':sum(by.values()),'pendingEnrichmentCount':len(entries)-sum(by.values()),'enrichmentBySource':dict(by)}
def enrichment_panel(data):
    total=data.get('totalEnrichedCount',0);pending=data.get('pendingEnrichmentCount',0)
    out='<div class="notice"><h2>Enriquecimiento documental · fichas únicas</h2><p><strong>'+esc(total)+'</strong> con contenido o datos estructurados · <strong>'+esc(pending)+'</strong> referencias sin enriquecimiento publicado (algunas pueden requerir permisos).</p><p>Desglose (no necesariamente disjunto): '+esc(data.get('structuredEnrichedCount',0))+' estructuradas · '+esc(data.get('documentCount',0))+' lecturas documentales · '+esc(data.get('enrichedCount',0))+' API CERT-FR. El total no cuenta dos veces la misma ficha.</p></div>'
    counts=data.get('enrichmentBySource',{})
    policy=load_policy()
    rows=''.join('<li><a href="'+href(source=sid)+'">'+esc(policy.get(sid,{}).get('label',sid))+'</a> · '+esc(counts.get(sid,0))+' / '+esc(data.get('sourceCounts',{}).get(sid,0))+'</li>' for sid in data.get('enabledSourceIds',[]))
    out+='<details><summary>Avance por fuente</summary><ul>'+rows+'</ul></details>'
    statuses=data.get('enrichmentStatus',data.get('structuredStatus',[]))
    out+='<details open><summary>Últimos intentos de enriquecimiento por proveedor</summary><ul>'+(''.join('<li>'+esc(r['provider'])+' · '+esc(r['kind'])+' · '+esc(r['outcome'])+' · HTTP '+esc(r['http'] if r['http'] is not None else '—')+' · '+esc(r['at'])+'</li>' for r in statuses) or '<li>Sin consultas registradas.</li>')+'</ul></details>'
    return out
def write_snapshot(db, enabled, state, withheld=()):
    from . import worker as w
    from .details import schema, reference, projected
    from . import documents,enrichment
    schema(db)
    policy=load_policy()
    result=[]; seen=set(); total=0; by_source=Counter()
    current={r['proposal_id'] for r in db.execute('SELECT proposal_id FROM catalog_current')}
    withheld_keys={canonical_key(x) for x in withheld}
    # No arbitrary URLs; revalidate source, path, metadata hash and evidence at export.
    for r in db.execute('SELECT * FROM proposals ORDER BY observed DESC, rowid DESC'):
        sid=r['source_id']; url=r['url']
        key=canonical_key(url)
        dedupe=(sid,key) if sid in w.NVD_VENDORS or sid==w.NVD_GENERAL_ID else key
        if sid not in enabled or sid not in policy or not key or key in withheld_keys or dedupe in seen or r['review'] in ('withheld','source-removed'):continue
        p=w.PILOTS[sid]; c=policy[sid]
        if p.format in w.CATALOG_FORMATS and r['id'] not in current:continue
        if not allowed_record(sid,url):continue
        try:
            v=json.loads(r['reference'])
            if w.digest(w.stable_json(v).encode())!=r['metadata_hash']:continue
            if v['url']!=url or v['title']!=r['title'] or v['publisher']!=p.publisher or v['feed']!=p.channel or v['rightsEvidence']!=c['rightsEvidence'] or v['accessEvidence']!=c['accessEvidence']:continue
        except (KeyError,TypeError,ValueError):continue
        manufacturer=None
        if p.format=='NVD':
            manufacturer=w.vendor_link(v.get('manufacturerReference'),p.keyword)
            if not manufacturer:continue
        seen.add(dedupe);total+=1;by_source[sid]+=1
        result.append({'id':hashlib.sha256((sid+'\0'+key).encode()).hexdigest(),'sourceId':sid,'title':r['title'],'url':url,'published':r['published'],'observed':r['observed'],'language':p.lang,'publisher':p.publisher,'licence':c['licence'],'rightsEvidence':c['rightsEvidence'],'accessEvidence':c['accessEvidence'],'metadataSha256':r['metadata_hash'],'tags':tags_for(sid),'channelFormat':p.format,'manufacturerReference':manufacturer,'state':'syndicated_metadata_unreviewed'})
        if p.format=='NVD_GENERAL':result[-1]['nvdMetadata']=v['nvdMetadata']
        if p.format=='JSON' and 'kevMetadata' in v:result[-1]['kevMetadata']=v['kevMetadata']
        if p.format=='BODHI' and 'bodhiMetadata' in v:result[-1]['bodhiMetadata']=v['bodhiMetadata']
        if p.format=='OESA_INDEX':result[-1]['oesaModified']=v['oesaModified']
        if p.format=='ALT_ADVISORY':result[-1]['altMetadata']=v['altMetadata']
        if p.format=='NVIDIA_CSV':result[-1]['nvidiaMetadata']=v['nvidiaMetadata']
        if p.format=='ALPINE':
            result[-1]['securityFixes']=v['securityFixes']
            result[-1]['structuredSource']=p.channel
    # Enrich the same published row with independently stored factual projection.
    for e in result:
        sid=e['sourceId'];url=e['url']
        if sid in ('nvd-cve',*w.NVD_VENDORS,'us-cisa'):
            ref=url[len(w.CISA_BASE):] if sid=='us-cisa' else url.rsplit('/',1)[-1]
            n=enrichment.projected(db,'nvd',ref)
            if n and (not e.get('nvdMetadata') or n['lastModified']>=e['nvdMetadata'].get('lastModified','')):e['nvdMetadata']=n
        elif sid=='openeuler-osv':
            ref=url.rsplit('/',1)[-1][:-5];q=enrichment.projected(db,'euler',ref)
            if q:e['osvMetadata']=q
        elif sid=='intel-security':
            ref=url.rsplit('/',1)[-1][:-5].upper(); q=enrichment.projected(db,'intel',ref)
            if q:e['intelMetadata']=q
        elif sid.startswith('debian-'):
            q=enrichment.projected(db,'debian',url.rsplit('/',1)[-1])
            if q:e['debianMetadata']=q
    # Cross-reference only existing published factual records, never query new targets.
    kev={e['title'].split(' · ',1)[0]:e for e in result if e['sourceId']=='us-cisa'}
    for e in result:
        if e['sourceId']!='nvd-cve':continue
        ref=e['url'].rsplit('/',1)[-1]; match=kev.get(ref)
        if match:e['relatedKev']={'title':match['title'],'url':match['url'],'id':match['id']}
    # Public metadata of captured text; full text remains in private SQLite.
    for e in result:
        if e['sourceId'] not in documents.RSS_SOURCES:continue
        row=db.execute('SELECT * FROM document_contents WHERE source_id=? AND url=? AND metadata_hash=?',(e['sourceId'],e['url'],e['metadataSha256'])).fetchone()
        projection=documents.public_projection(row,e['sourceId'])
        if projection:e['document']=projection
    # Attach only the defensive projection to the public window, not the archived raw JSON.
    for e in result:
        ref=reference(e['url'])
        if e['sourceId']!='fr-cert-avis' or not ref:continue
        row=db.execute('SELECT * FROM advisory_details WHERE reference=?',(ref,)).fetchone()
        detail=projected(row) if row else None
        if detail:
            e['detail']=detail
            tags=set(e['tags'])
            if detail['vendorAdvisories']:tags.add('actualizaciones')
            if detail['affected']:tags.add('sistemas')
            products=' '.join((x['product'] or '') for x in detail['affected']).casefold()
            if 'linux' in products:tags.add('linux')
            if any(x in products for x in ('postgresql','mongodb','mysql','mariadb','database')):tags|={'datos','bases-de-datos'}
            e['tags']=sorted(tags)
    target=state/'public';target.mkdir(mode=0o755,exist_ok=True)
    status=db.execute('SELECT source_id,at,outcome,http FROM attempts ORDER BY id DESC LIMIT 1').fetchone()
    last={**dict(status),'at':w.utc(status['at'])} if status else None
    detail_last=db.execute('SELECT reference,at,outcome,http FROM detail_attempts ORDER BY id DESC LIMIT 1').fetchone()
    detail_status={**dict(detail_last),'at':w.utc(detail_last['at'])} if detail_last else None
    groups=w.provider_state(db)
    doc_last=db.execute('SELECT source_id,kind,at,outcome,http FROM document_attempts ORDER BY id DESC LIMIT 1').fetchone()
    doc_status={**dict(doc_last),'at':w.utc(doc_last['at'])} if doc_last else None
    structured_status=[{**dict(r),'at':w.utc(r['at'])} for r in db.execute('SELECT provider,kind,at,outcome,http FROM structured_attempts WHERE id IN (SELECT max(id) FROM structured_attempts GROUP BY provider) ORDER BY provider')]
    recent={}
    for row in structured_status:recent[row['provider']]=row
    for row in db.execute('SELECT provider,kind,at,outcome,http FROM document_attempts WHERE id IN (SELECT max(id) FROM document_attempts GROUP BY provider)'):
        v={**dict(row),'at':w.utc(row['at'])}
        if v['provider'] not in recent or v['at']>recent[v['provider']]['at']:recent[v['provider']]=v
    if detail_last:
        v={'provider':'cert.cyber.gouv.fr','kind':'api-cert-fr','at':w.utc(detail_last['at']),'outcome':detail_last['outcome'],'http':detail_last['http']}
        if v['provider'] not in recent or v['at']>recent[v['provider']]['at']:recent[v['provider']]=v
    payload={'schemaVersion':1,**enrichment_counts(result),'enrichmentStatus':list(recent.values()),'structuredStatus':structured_status,'detailLastAttempt':detail_status,'enrichedCount':sum('detail' in e for e in result),'documentCount':sum('document' in e for e in result),'nvdRecordCount':sum(e['sourceId']=='nvd-cve' and 'nvdMetadata' in e for e in result),'structuredEnrichedCount':sum(any(k in e for k in ('nvdMetadata','kevMetadata','intelMetadata','debianMetadata','bodhiMetadata','securityFixes','osvMetadata','altMetadata','nvidiaMetadata')) for e in result),'structuredBySource':dict(Counter(e['sourceId'] for e in result if any(k in e for k in ('nvdMetadata','kevMetadata','intelMetadata','debianMetadata','bodhiMetadata','securityFixes','osvMetadata','altMetadata','nvidiaMetadata')))),'alpineRecordCount':sum('securityFixes' in e for e in result),'lastDocumentAttempt':doc_status,'documentsBySource':dict(Counter(e['sourceId'] for e in result if 'document' in e)),'documentsByMethod':dict(Counter(e['document']['method'] for e in result if 'document' in e)),'lastAttempt':last,'mode':'metadata_only','generatedAt':w.utc(),'enabledSourceIds':list(enabled),'totalDistinct':total,'sourceCounts':dict(by_source),'channelStatus':[{ 'id':r['id'],'status':r['status'],'detail':r['detail'],'suspended':bool(r['suspended']),'provider':w.provider_key(r['id']),'providerPaused':bool(groups[w.provider_key(r['id'])]['paused']),'lastAttempt':w.utc(r['last_attempt']) if r['last_attempt'] is not None else None,'providerLastAttempt':w.utc(groups[w.provider_key(r['id'])]['last']) if groups[w.provider_key(r['id'])]['last'] is not None else None} for r in db.execute('SELECT id,status,detail,suspended,last_attempt FROM sources ORDER BY id') if r['id'] in enabled],'publicSourceCounts':dict(Counter(e['sourceId'] for e in result)),'publicLimit':MAX_PUBLIC,'entries':result}
    # Classify once in the publisher, never on each HTTP request.
    from . import tag_engine
    payload=tag_engine.snapshot(payload)
    # One atomic snapshot for all HTML, JSON, cards and counts.
    tmp=None
    try:
        with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',dir=target,prefix='.observatorio-',delete=False) as out:
            tmp=Path(out.name);json.dump(payload,out,ensure_ascii=False,indent=2);out.write('\n')
            out.flush();os.fsync(out.fileno())
        os.chmod(tmp,0o644);os.replace(tmp,target/'observatorio.json')
    finally:
        if tmp:tmp.unlink(missing_ok=True)
def query(data,tag=None,page=1,ficha=None,source=None,search=None):
    items=data['entries']; counts=Counter(t for e in items for t in e['tags'])
    terms=(search or '').casefold().split()
    def matches(e):
        if ficha:return e['id']==ficha
        if (tag and tag not in e['tags']) or (source and source!=e['sourceId']):return False
        if not terms:return True
        hay=' '.join(str(e.get(k) or '') for k in ('title','publisher','url','sourceId','securityFixes','relatedKev','kevMetadata','intelMetadata','debianMetadata','bodhiMetadata','osvMetadata','altMetadata','nvidiaMetadata')).casefold()
        n=e.get('nvdMetadata') or {}
        hay+=' '+(' '.join(str(x.get('vendor',''))+' '+str(x.get('product','')) for x in n.get('products',[]))+' '+' '.join(n.get('cwes',[]))+' '+str(n.get('vulnStatus') or '')).casefold()
        return all(t in hay for t in terms)
    selected=[e for e in items if matches(e)]
    pages=max(1,(len(selected)+PAGE_SIZE-1)//PAGE_SIZE)
    return {**data,'entries':selected[(page-1)*PAGE_SIZE:page*PAGE_SIZE], 'tagCounts':dict(counts),'publicCount':len(items),'filteredCount':len(selected),'page':page,'pages':pages,'sourceFilter':source,'search':search}
def search_form(data,path,tag=None,source=None,search=None,lang=None):
    policy=load_policy()
    words={'es':('Buscar','Fuente','Todas','Etiqueta','Buscar por título, CVE o editor'),'ca':('Cerca','Font','Totes','Etiqueta','Cerca per títol, CVE o editor'),'fr':('Rechercher','Source','Toutes','Étiquette','Titre, CVE ou éditeur'),'en':('Search','Source','All','Tag','Search title, CVE or publisher')}
    button,source_label,all_label,tag_label,prompt=words.get(lang or 'es',words['es'])
    def option(value,label,current):return '<option value="'+esc(value)+'"'+(' selected' if value==(current or '') else '')+'>'+esc(label)+'</option>'
    sources=option('',all_label,source)+''.join(option(sid,policy.get(sid,{}).get('label',sid)+' · '+str(data.get('sourceCounts',{}).get(sid,0)),source) for sid in data.get('enabledSourceIds',[]))
    tags=option('',all_label,tag)+''.join(option(t,LABELS.get(t,t),tag) for t in sorted(data.get('tagCounts',{})))
    return '<form method="get" action="'+esc(path)+'"><label>'+esc(prompt)+' <input name="q" maxlength="160" value="'+esc(search or '')+'"></label> <label>'+esc(source_label)+' <select name="source">'+sources+'</select></label> <label>'+esc(tag_label)+' <select name="tag">'+tags+'</select></label> '+('<input type="hidden" name="lang" value="'+esc(lang)+'">' if lang else '')+'<button>'+esc(button)+'</button></form>'
def page_numbers(page,pages):
    return sorted({1,pages,*range(max(1,page-2),min(pages,page+2)+1)})
def href(**params):return '/observatorio.html?'+esc(urlencode({k:v for k,v in params.items() if v is not None}))
def nvd_summary(e,detail=False):
    n=e.get('nvdMetadata')
    if not n:return ''
    products=n.get('products',[])
    selected=products if detail else products[:3]
    pname='; '.join(x['vendor']+' · '+x['product']+' ('+', '.join(x['origins'])+')' for x in selected)
    if not pname:pname='No consta un producto estructurado en esta captura.'
    from . import reference_graph as rg
    cwes=rg.links(n.get('cwes',[]))
    status=esc(n.get('vulnStatus','—'))
    scores=n.get('scores',[])
    selected_scores=scores if detail else scores[:4]
    rows=''.join('<li>CVSS '+esc(x['version'])+' · <strong>'+rg.link(rg.score_ref(x['version'],x['baseScore']),x['baseScore'])+'</strong> · '+esc(x['source'])+' ('+esc(x['type'])+')</li>' for x in selected_scores)
    if not rows:rows='<li>Sin puntuación publicada en la captura.</li>'
    extra=f'<p>Otras {len(scores)-4} puntuaciones en la ficha.</p>' if not detail and len(scores)>4 else ''
    related=e.get('relatedKev')
    kev='<p><strong>Referencia relacionada CISA KEV:</strong> '+esc(related['title'])+' · <a href="'+esc(related['url'])+'">Catálogo CISA</a></p>' if related else ''
    kev_note='<p>La referencia CISA es un registro distinto, no un campo de NVD.</p>' if related and detail else ''
    note='<p>Los nombres CPE provienen de criterios marcados como vulnerables, sujetos a sus condiciones. Las puntuaciones se reproducen tal como constan en el registro y pueden proceder de distintos emisores; no son una gravedad calculada por FOX. Consulta el aviso original para las condiciones y correcciones.</p>' if detail else ''
    return '<section class="nvd-record">'+('<h3>Ficha factual FOX · datos CVE de NVD</h3>' if detail else '<h3>Estado y contexto del CVE</h3>')+'<p><strong>Estado NVD:</strong> '+status+' · <strong>Última modificación:</strong> '+esc(n.get('lastModified','—'))+'</p><p><strong>Productos citados:</strong> '+esc(pname)+'</p><p><strong>CWE:</strong> '+cwes+'</p>'+('<p><strong>Tickets citados por NVD:</strong> '+rg.links(n['trackerRefs'])+'</p>' if n.get('trackerRefs') else '')+'<ul>'+rows+'</ul>'+extra+kev+kev_note+note+'</section>'
def structured_summary(e,detail=False):
    from . import reference_graph as rg
    out=''
    k=e.get('kevMetadata')
    if k:
        out+='<section><h3>Ficha CISA KEV · catálogo oficial (CC0)</h3><p><strong>Producto:</strong> '+esc(k['vendor'])+' · '+esc(k['product'])+' · <strong>Fecha de incorporación:</strong> '+esc(k['dateAdded'])+'</p><p><strong>Plazo CISA:</strong> '+esc(k.get('dueDate') or 'No consta')+' · <strong>Campaña ransomware conocida:</strong> '+esc(k.get('knownRansomwareCampaignUse') or 'No consta')+'</p>'
        if k.get('shortDescription'):out+='<p><strong>Descripción del editor:</strong> '+esc(k['shortDescription'])+'</p>'
        if k.get('requiredAction'):out+='<p><strong>Medida indicada por CISA:</strong> '+esc(k['requiredAction'])+'</p>'
        out+='</section>'
    i=e.get('intelMetadata')
    if i:out+='<section><h3>Intel CSAF · datos factuales</h3><p>'+esc(i.get('title') or i['reference'])+'</p><p>Publicación: '+esc(i.get('initialRelease') or 'No consta')+' · revisión: '+esc(i.get('currentRelease') or 'No consta')+'</p><p>CVE: '+rg.links(i['cves'])+'</p><p>'+esc(i['scope'])+'</p></section>'
    d=e.get('debianMetadata')
    if d:out+='<section><h3>Boletín Debian · RSS largo</h3><p>CVE: '+rg.links(d['cves'])+' · '+esc(d['wordCount'])+' palabras archivadas en privado.</p></section>'
    f=e.get('bodhiMetadata')
    if f:out+='<section><h3>Fedora Bodhi · ficha estructurada</h3><p>Release: '+esc(f['release'])+' · estado: '+esc(f['status'])+' · severidad editor: '+esc(f.get('severity') or 'No indicada')+'</p><p>Compilaciones: '+esc(', '.join(f['builds']))+'</p><p>Bugzilla: '+', '.join(rg.link('BUGZILLA-REDHAT-'+str(x),x) for x in f['bugIds'])+'</p></section>'
    v=e.get('osvMetadata')
    if v:
        out+='<section><h3>openEuler · datos OSV (CC BY 4.0)</h3><p>Modificación del registro: '+esc(v.get('modified') or 'No consta')+' · índice oficial: '+esc(e.get('oesaModified') or 'No consta')+' · '+esc(v.get('transport','OSV mirror'))+'</p><p>CVE: '+rg.links(v.get('cves',[]))+'</p><p>Paquetes: '+esc(', '.join(v.get('packages',[])))+'</p><p>Versiones corregidas: '+esc('; '.join(x['package']+' '+x['version'] for x in v.get('fixedVersions',[])))+'</p>'+('<p>Registro retirado: '+esc(v['withdrawn'])+'</p>' if v.get('withdrawn') else '')+'<p><a href="'+esc(v['mirrorUrl'])+'">Documento JSON de procedencia</a> · <a href="'+esc(e['rightsEvidence'])+'">Licencia de openEuler</a></p></section>'
    elif e.get('oesaModified'):out+='<p>Índice oficial openEuler: '+esc(e['oesaModified'])+' · ficha completa pendiente de recuperación.</p>'
    a=e.get('altMetadata')
    if a:out+='<section><h3>ALT Linux · errata pública</h3><p>Rama: '+esc(a.get('branch') or 'No consta')+' · paquete: '+esc(a.get('package') or 'No consta')+' · versión: '+esc(a.get('version') or 'No consta')+'</p><p>Actualización: '+esc(a.get('updated') or 'No consta')+'</p></section>'
    nv=e.get('nvidiaMetadata')
    if nv:
        out+='<section><h3>NVIDIA PSIRT · datos del fabricante</h3><p>Boletín '+esc(nv['bulletin'])+' · '+rg.link(nv['cve'])+'</p>'
        if detail:
            out+='<table><thead><tr><th>Producto</th><th>Versiones afectadas</th><th>Corrección del editor</th><th>CVSS</th><th>Severidad</th><th>CWE</th></tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+esc(p[k] if p[k] is not None else '—')+'</td>' for k in ('product','affectedVersion','fixedIn','baseScore','severity','cwe'))+'</tr>' for p in nv['products'])+'</tbody></table>'
        else:out+='<p>'+esc(len(nv['products']))+' variantes de producto documentadas.</p>'
        out+='<p><a href="'+esc(nv['csafUrl'])+'">CSAF original</a> · <a href="'+esc(nv['cveUrl'])+'">CVE original</a> · <a href="'+esc(nv['sourceIndex'])+'">Índice anual</a></p></section>'
    out+=nvd_summary(e,detail)
    refs=sorted(rg.live_refs(e))
    if refs and out:out+='<p>Referencias cruzadas: '+rg.links(refs if detail else refs[:12])+'</p>'
    return out
def render_document(e):
    from . import reference_graph as rg
    structured=structured_summary(e,detail=True)
    if structured:return structured
    if e.get('securityFixes'):
        return '<section><h3>Correcciones registradas · Alpine SecDB</h3><p>Datos factuales de la rama y repositorio indicados; sin fecha editorial individual. CC BY-SA 4.0.</p><ul>'+''.join('<li>'+esc(x['version'])+' · '+rg.links(x['cves'])+'</li>' for x in e['securityFixes'])+'</ul><p><a href="'+esc(e.get('structuredSource') or e['accessEvidence'])+'">Base oficial Alpine</a></p></section>'
    d=e.get('document')
    if not d:return ''
    excerpt='<p><strong>Extracto del editor:</strong> '+esc(d['excerpt'])+'</p>' if d.get('excerpt') else '<p>Texto disponible para lectura privada; no se publica extracto sin derechos confirmados.</p>'
    return '<section><h3>Ficha de contenido documental</h3><p>'+esc(d['method'])+' · '+esc(d['wordCount'])+' palabras capturadas · '+esc(d['capturedAt'])+'</p>'+excerpt+'<p><a href="'+esc(e['url'])+'" rel="noopener noreferrer">Leer publicación original</a> · Huella SHA-256 '+esc(d['textSha256'])+'</p></section>'
def render_detail(d):
    from . import reference_graph as rg
    if not d:return '<p>Referencia documental sin ficha API adicional; consulta la publicación o el catálogo original.</p>'
    rows='<p>Referencia CERT-FR: '+esc(d['reference'])+' · Recuperada '+esc(d['retrievedAt'])+' · SHA-256 '+esc(d['originalSha256'])+'</p>'
    rows+='<p><a href="'+esc(d['apiEvidence'])+'">API oficial</a> · original íntegro archivado en privado; proyección documental en francés.</p>'
    def field(label,value):
        return '<h3>'+esc(label)+'</h3><p style="white-space:pre-wrap">'+esc(value or 'No indicado por el editor')+'</p>'
    rows+=field('Resumen',d['summary'])+field('Sistemas afectados · información general',d['affectedGeneral'])
    rows+='<h3>Productos y sistemas afectados</h3><ul>'+''.join('<li>'+esc(x['vendor'] or '—')+' · '+esc(x['product'] or '—')+' — '+esc(x['description'] or '—')+'</li>' for x in d['affected'])+'</ul>'
    rows+='<h3>Identificadores CVE</h3><p>'+rg.links(d['cves'])+'</p>'+field('Riesgos según el editor','\n'.join(d['risks']))
    rows+='<h3>Revisiones</h3><ul>'+''.join('<li>'+esc(x['date'] or '—')+' · '+esc(x['description'] or '—')+'</li>' for x in d['revisions'])+'</ul>'
    for fieldname,label in [('vendorAdvisories','Avisos del fabricante / correcciones'),('references','Documentación de referencia')]:
        rows+='<h3>'+label+'</h3><ul>'+''.join('<li>'+esc(x['title'] or '—')+' · '+esc(x.get('url') or '—')+'</li>' for x in d[fieldname])+'</ul>'
    rows+='<p>Para todas las medidas y contenido completo, consulta el aviso original. No se verifican automáticamente los enlaces de terceros ni se generan conclusiones de explotación.</p>'
    return rows
def tag_evidence(e):
    return '<details><summary>Origen de etiquetas · motor '+esc(e.get('tagEngine',{}).get('version','—'))+'</summary><ul>'+''.join('<li>'+esc(LABELS.get(k,k))+': '+esc(', '.join(v))+'</li>' for k,v in e.get('tagEvidence',{}).items())+'</ul></details>'
def render(data, tag=None,page=1,ficha=None, preview=False, source=None,search=None,common=""):
    common_header,marker,common_body=common.partition('<section class="panel" id="archivo-integrado">')
    common_body=marker+common_body
    q=query(data,tag,page,ficha,source,search)
    title='Observatorio documental'
    def fmt(e):
        label=esc(e['title'])
        manufacturer=('<p><a rel="noopener noreferrer" href="'+esc(e['manufacturerReference'])+'">Referencia oficial del fabricante citada por NVD</a></p>') if e.get('manufacturerReference') else ''
        return f'''<article class="panel"><h2><a href="{href(ficha=e['id'])}">{label}</a></h2><p>{esc(e['publisher'])} · {esc(e['language'])} · {esc(e['licence'])}</p>
        <p>Fecha del editor: {esc(e['published'] or 'no indicada')} · Recogida: {esc(e['observed'])}</p>
        <p><a href="{esc(e['url'])}" rel="noopener noreferrer">Consultar fuente original</a> · <a href="{esc(e['rightsEvidence'])}">Licencia y excepciones</a> · <a href="{esc(e['accessEvidence'])}">Canal documentado</a></p>
        <p>{' '.join('<a class="pill cyan" href="'+href(tag=t)+'">'+esc(LABELS.get(t,t))+'</a>' for t in e['tags'])}</p>
        {manufacturer}{render_document(e) if ficha else (structured_summary(e) if any(e.get(k) for k in ('nvdMetadata','kevMetadata','intelMetadata','debianMetadata','bodhiMetadata','osvMetadata','altMetadata','nvidiaMetadata','oesaModified')) else '<p>Correcciones SecDB disponibles en la ficha</p>' if e.get('securityFixes') else '<p>Contenido documental capturado</p>' if e.get('document') else '')}{tag_evidence(e) if ficha else ''}{'' if any(e.get(k) for k in ('nvdMetadata','securityFixes','kevMetadata','intelMetadata','debianMetadata','bodhiMetadata','osvMetadata','altMetadata','nvidiaMetadata')) else render_detail(e.get('detail')) if ficha else '<p>Ficha API '+('disponible' if e.get('detail') else 'pendiente' if e['sourceId']=='fr-cert-avis' else 'referencia documental · consultar editor')+'</p>'}<p class="small">Sindicación documental automática. No verificación local ni gravedad propia. Etiquetas por canal y coincidencias documentales; no prueban impacto ni gravedad. SHA-256 metadatos: {esc(e['metadataSha256'])}</p></article>'''
    cloud=' '.join(f'<a class="pill cyan" style="font-size:{1+0.6*(n/max(q["tagCounts"].values()))**0.5:.2f}rem" href="{href(tag=t,source=source,q=search)}">{esc(LABELS.get(t,t))} · {n}</a>' for t,n in sorted(q['tagCounts'].items(),key=lambda x:(-x[1],x[0])))
    pager=' | '.join(f'<a href="{href(tag=tag,page=p,source=source,q=search)}">{p}</a>' for p in page_numbers(page,q['pages']))
    nav='<a href="/index.html">Consola</a> · <a href="/informe.html">Informe documental</a> · <a href="/tags.html">Atlas y etiquetas</a> · <a href="/permissions.html">Permisos</a> · <a href="/biblioteca.html">Biblioteca</a> · <a href="/noc-archivo.html">Archivo histórico</a> · <a href="/noc-formacion.html">Árboles formativos</a> · <a href="/catedra/">Cátedra · mapa mental</a> · <a href="/noc-etiquetas.html">Nube común</a> · <a href="/taller-rag.html">RAG / modelos</a> · <a href="https://fox.t42.pro/">Juego FOX T42</a> · <a href="https://fox.malapinta.es/noc-observatorio.html">Guild</a> · <a href="/contacto.html">Contacto</a> · <a href="https://github.com/1wise/fox.malapinta.es/tree/main">Git</a>'
    message='PREVISUALIZACIÓN SIN CONEXIÓN. La publicación se genera en Camelot al activar los RSS.' if preview else 'Metadatos sindicados y fichas enriquecidas según la fuente mediante RSS, API o lectura del artículo original. Los cuerpos completos permanecen en privado; solo se muestran extractos autorizados.'
    last=q.get('lastAttempt')
    attempt='Sin intento registrado' if not last else f"{last['at']} · {last['source_id']} · {last['outcome']} · HTTP {last['http'] if last['http'] is not None else '—'}"
    counts='Sin medición en el Site.' if preview else f'{q["totalDistinct"]} entradas documentales distintas · {q["publicCount"]} consultables por páginas de sindicación (archivo público integrado por separado) · {len(q["enabledSourceIds"])} canales habilitados.'
    return f'''<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="referrer" content="no-referrer"><title>{title} · FOX</title><link rel="stylesheet" href="/noc.css"><link rel="icon" href="/fox.svg"></head><body><main class="shell"><p class="eyebrow">FOX // ASK-JEEVES NOC</p><h1>{title}</h1><p>{nav}</p>{common_header}<div class="notice">{esc(message)}</div><section class="panel"><h2>Informe de sindicación</h2><p>{esc(counts)}</p><p>Última generación: {esc(q['generatedAt'] or 'pendiente')}</p><p>Último intento: {esc(attempt)}</p>{enrichment_panel(q)}<p>This product uses data from the NVD API but is not endorsed or certified by the NVD.</p><p>Estas entradas son referencias a publicaciones del editor, no alertas detectadas en tus sistemas ni fichas conceptuales de Avatar.</p>{'' if preview else '<p><a href="/observatorio.json">JSON</a></p>'}</section><section class="panel"><h2>Nube de etiquetas · entradas sindicadas</h2><p>Recuento independiente de fuentes y Atlas. Clasificación documental multilingüe. <a href="/observatorio.html">Todas</a></p>{cloud or '<p>Sin entradas sindicadas mostradas.</p>'}</section><div id="fichas-recientes"></div>{search_form(q,"/observatorio.html",tag,source,search)}<h2>{esc(LABELS.get(tag,'Publicaciones'))}</h2><p>{q['filteredCount']} referencias en esta vista.</p>{''.join(fmt(e) for e in q['entries']) or '<p>No hay publicaciones en esta vista. La falta de datos no demuestra ausencia de alertas.</p>'}<p>Página {page}/{q["pages"]} · {pager}</p>{common_body}</main></body></html>'''
def empty():
    return {'schemaVersion':1,'lastAttempt':None,'mode':'preview','generatedAt':None,'enabledSourceIds':[],'totalDistinct':0,'publicLimit':MAX_PUBLIC,'entries':[]}
