"""Read-only automatically published bibliographic metadata, not a technical assessment."""
from __future__ import annotations
import html, json, hashlib, os, tempfile
from collections import Counter
from pathlib import Path
from urllib.parse import urlencode, urlsplit

ROOT=Path(__file__).resolve().parent.parent
TAX=json.loads((ROOT/'data/tags.json').read_text())
POLICY=json.loads((ROOT/'data/permisos-canales.json').read_text())
LABELS=TAX['labels']
PAGE_SIZE=30
MAX_PUBLIC=2000
esc=lambda v:html.escape(str(v),quote=True)
def tags_for(sid):
    # These classify the documentary channel, not the vulnerabilities or local systems.
    tags=set(TAX['kindDefaults']['national-cert'])|{'rss','trazabilidad'}
    if sid=='fr-cert-recommandations':tags|={'sistemas','mantenimiento','control'}
    return sorted(tags)
def load_policy():
    # Keep the live allowlist limited to the existing tested RSS adapters.
    return {x['sourceId']:x for x in POLICY['channels'] if x['sourceId'] in ('fr-cert-avis','fr-cert-recommandations')}
def canonical_key(value):
    from . import worker as w
    # Both hostnames are already accepted by the collector. Preserve the actual
    # published URL; use the allowed path only for deduplication/withdrawal.
    try:
        if w.valid_link(value)!=value:return None
        return urlsplit(value).path.rstrip('/')
    except (TypeError,ValueError):return None
def write_snapshot(db, enabled, state, withheld=()):
    from . import worker as w
    policy=load_policy()
    result=[]; seen=set(); total=0
    withheld_keys={canonical_key(x) for x in withheld}
    # No arbitrary URLs; revalidate source, path, metadata hash and evidence at export.
    for r in db.execute('SELECT * FROM proposals ORDER BY observed DESC, rowid DESC'):
        sid=r['source_id']; url=r['url']
        key=canonical_key(url)
        if sid not in enabled or sid not in policy or not key or key in withheld_keys or key in seen or r['review']=='withheld':continue
        p=w.PILOTS[sid]; c=policy[sid]
        if not key.startswith('/'+('avis/' if sid=='fr-cert-avis' else 'dur/')):continue
        try:
            v=json.loads(r['reference'])
            if w.digest(w.stable_json(v).encode())!=r['metadata_hash']:continue
            if v['url']!=url or v['title']!=r['title'] or v['publisher']!=p.publisher or v['feed']!=p.channel or v['rightsEvidence']!=c['rightsEvidence'] or v['accessEvidence']!=c['accessEvidence']:continue
        except (KeyError,TypeError,ValueError):continue
        seen.add(key);total+=1
        if len(result)>=MAX_PUBLIC:continue
        result.append({'id':hashlib.sha256((sid+'\0'+key).encode()).hexdigest(),'sourceId':sid,'title':r['title'],'url':url,'published':r['published'],'observed':r['observed'],'language':p.lang,'publisher':p.publisher,'licence':c['licence'],'rightsEvidence':c['rightsEvidence'],'accessEvidence':c['accessEvidence'],'metadataSha256':r['metadata_hash'],'tags':tags_for(sid),'state':'syndicated_metadata_unreviewed'})
    target=state/'public';target.mkdir(mode=0o755,exist_ok=True)
    status=db.execute('SELECT source_id,at,outcome,http FROM attempts ORDER BY id DESC LIMIT 1').fetchone()
    last={**dict(status),'at':w.utc(status['at'])} if status else None
    payload={'schemaVersion':1,'lastAttempt':last,'mode':'metadata_only','generatedAt':w.utc(),'enabledSourceIds':list(enabled),'totalDistinct':total,'publicLimit':MAX_PUBLIC,'entries':result}
    # One atomic snapshot for all HTML, JSON, cards and counts.
    tmp=None
    try:
        with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',dir=target,prefix='.observatorio-',delete=False) as out:
            tmp=Path(out.name);json.dump(payload,out,ensure_ascii=False,indent=2);out.write('\n')
            out.flush();os.fsync(out.fileno())
        os.chmod(tmp,0o644);os.replace(tmp,target/'observatorio.json')
    finally:
        if tmp:tmp.unlink(missing_ok=True)
def query(data,tag=None,page=1,ficha=None):
    items=data['entries']; counts=Counter(t for e in items for t in e['tags'])
    if ficha: selected=[e for e in items if e['id']==ficha]
    else: selected=[e for e in items if not tag or tag in e['tags']]
    pages=max(1,(len(selected)+PAGE_SIZE-1)//PAGE_SIZE)
    return {**data,'entries':selected[(page-1)*PAGE_SIZE:page*PAGE_SIZE], 'tagCounts':dict(counts),'publicCount':len(items),'filteredCount':len(selected),'page':page,'pages':pages}
def href(**params):return '/observatorio.html?'+esc(urlencode({k:v for k,v in params.items() if v is not None}))
def render(data, tag=None,page=1,ficha=None, preview=False):
    q=query(data,tag,page,ficha)
    title='Observatorio documental'
    def fmt(e):
        label=esc(e['title'])
        return f'''<article class="panel"><h2><a href="{href(ficha=e['id'])}">{label}</a></h2><p>{esc(e['publisher'])} · {esc(e['language'])} · {esc(e['licence'])}</p>
        <p>Fecha del editor: {esc(e['published'] or 'no indicada')} · Recogida: {esc(e['observed'])}</p>
        <p><a href="{esc(e['url'])}" rel="noopener noreferrer">Consultar fuente original</a> · <a href="{esc(e['rightsEvidence'])}">Licencia y excepciones</a> · <a href="{esc(e['accessEvidence'])}">Canal documentado</a></p>
        <p>{' '.join('<a class="pill cyan" href="'+href(tag=t)+'">'+esc(LABELS[t])+'</a>' for t in e['tags'])}</p>
        <p class="small">Sindicación documental automática. No verificación local ni gravedad propia. Etiquetas por origen. SHA-256 metadatos: {esc(e['metadataSha256'])}</p></article>'''
    cloud=' '.join(f'<a class="pill cyan" style="font-size:{1+0.6*(n/max(q["tagCounts"].values()))**0.5:.2f}rem" href="{href(tag=t)}">{esc(LABELS[t])} · {n}</a>' for t,n in sorted(q['tagCounts'].items(),key=lambda x:(-x[1],x[0])))
    pager=' | '.join(f'<a href="{href(tag=tag,page=p)}">{p}</a>' for p in range(max(1,page-2),min(q['pages'],page+2)+1))
    nav='<a href="/index.html">Consola</a> · <a href="/informe.html">Informe documental</a> · <a href="/tags.html">Atlas y etiquetas</a> · <a href="/permissions.html">Permisos</a>'
    message='PREVISUALIZACIÓN SIN CONEXIÓN. La publicación se genera en Camelot al activar los RSS.' if preview else 'Metadatos sindicados; el extractor no abre documentos enlazados ni reproduce sus cuerpos.'
    last=q.get('lastAttempt')
    attempt='Sin intento registrado' if not last else f"{last['at']} · {last['source_id']} · {last['outcome']} · HTTP {last['http'] if last['http'] is not None else '—'}"
    counts='Sin medición en el Site.' if preview else f'{q["totalDistinct"]} entradas documentales distintas · {q["publicCount"]} en ventana pública (máximo {MAX_PUBLIC}; histórico privado) · {len(q["enabledSourceIds"])} canales habilitados.'
    return f'''<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="referrer" content="no-referrer"><title>{title} · FOX</title><link rel="stylesheet" href="/noc.css"><link rel="icon" href="/fox.svg"></head><body><main class="shell"><p class="eyebrow">FOX // ASK-JEEVES NOC</p><h1>{title}</h1><p>{nav}</p><div class="notice">{esc(message)}</div><section class="panel"><h2>Informe de sindicación</h2><p>{esc(counts)}</p><p>Última generación: {esc(q['generatedAt'] or 'pendiente')}</p><p>Último intento: {esc(attempt)}</p><p>Estas entradas son referencias a publicaciones del editor, no alertas detectadas en tus sistemas ni fichas conceptuales de Avatar.</p>{'' if preview else '<p><a href="/observatorio.json">JSON</a></p>'}</section><section class="panel"><h2>Nube de etiquetas · entradas sindicadas</h2><p>Recuento independiente de fuentes y Atlas. Clasificación por origen. <a href="/observatorio.html">Todas</a></p>{cloud or '<p>Sin entradas sindicadas mostradas.</p>'}</section><h2>{esc(LABELS.get(tag,'Publicaciones'))}</h2><p>{q['filteredCount']} referencias en esta vista.</p>{''.join(fmt(e) for e in q['entries']) or '<p>No hay publicaciones en esta vista. La falta de datos no demuestra ausencia de alertas.</p>'}<p>{pager}</p></main></body></html>'''
def empty():
    return {'schemaVersion':1,'lastAttempt':None,'mode':'preview','generatedAt':None,'enabledSourceIds':[],'totalDistinct':0,'publicLimit':MAX_PUBLIC,'entries':[]}
