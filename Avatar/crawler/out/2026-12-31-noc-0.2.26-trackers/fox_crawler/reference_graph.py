"""Read-only reference navigation over public projections + incremental local index.
No exploit details or inference about local exposure. Separate corpus counts.
"""
from __future__ import annotations
import argparse, collections, html, json, math, os, re, sqlite3, threading
from pathlib import Path
from urllib.parse import urlencode
from contextlib import contextmanager
from . import library, observatory, tracker_ids as trackers
ESC=lambda v:html.escape(str(v),quote=True)
CVE=re.compile(r'CVE-[0-9]{4}-[0-9]{4,12}\Z')
CWE=re.compile(r'CWE-[1-9][0-9]{0,5}\Z')
BUG=re.compile(r'BUGZILLA-REDHAT-[1-9][0-9]{0,11}\Z')
DEB=re.compile(r'DEBIAN-BUG-[1-9][0-9]{0,11}\Z')
SCORE=re.compile(r'CVSS-(2\.0|3\.0|3\.1|4\.0):(?:[0-9]\.[0-9]|10\.0)\Z')
BATCH=10000
PUBLIC=('nvd','alpine')
def normalize_ref(s):
    if not isinstance(s,str) or len(s)>64:raise ValueError('reference')
    s=s.strip().upper()
    if any(x.fullmatch(s) for x in (CVE,CWE,SCORE)) or trackers.matches(s):return s
    raise ValueError('reference')
def score_ref(version,score):
    if version not in ('2.0','3.0','3.1','4.0') or type(score) not in (int,float) or not math.isfinite(score) or not 0<=score<=10:return None
    # Published standardized decimal scores only; never round more precise data.
    if abs(round(score,1)-score)>1e-8:return None
    return f'CVSS-{version}:{score:.1f}'
def official(ref):
    r=normalize_ref(ref)
    if CVE.fullmatch(r):return 'https://nvd.nist.gov/vuln/detail/'+r
    if CWE.fullmatch(r):return 'https://cwe.mitre.org/data/definitions/'+r[4:]+'.html'
    if trackers.matches(r):return trackers.official(r)
    return 'https://www.first.org/cvss/v'+('2' if r.startswith('CVSS-2.0:') else r[5:].split(':')[0])+'/'
def href(ref):
    return '/noc-referencia.html?'+urlencode({'ref':normalize_ref(ref)})
def link(ref,label=None):
    try:return '<a href="'+ESC(href(ref))+'">'+ESC(label if label is not None else ref)+'</a>'
    except ValueError:return ESC(label if label is not None else ref)
def links(refs):
    return ', '.join(link(t) for t in refs) or 'No consta'
def codes(values,pattern):
    return {v.upper() for v in values if isinstance(v,str) and pattern.fullmatch(v.upper())}
def arr(v):return v if isinstance(v,list) else []
def obj(v):return v if isinstance(v,dict) else {}
def live_refs(e):
    refs=set(re.findall(r'\bCVE-[0-9]{4}-[0-9]{4,12}\b',str(e.get('title','')).upper()))
    for field in ('detail','intelMetadata','debianMetadata','osvMetadata'):
        refs|=codes(arr(obj(e.get(field)).get('cves')),CVE)
    for f in arr(e.get('securityFixes')):refs|=codes(arr(obj(f).get('cves')),CVE)
    kev=obj(e.get('kevMetadata'));nv=obj(e.get('nvidiaMetadata'));n=obj(e.get('nvdMetadata'));bodhi=obj(e.get('bodhiMetadata'))
    refs|=codes([kev.get('cveID'),kev.get('cve'),nv.get('cve')],CVE)
    if n:
        refs|=codes([str(e.get('url','')).rsplit('/',1)[-1]],CVE)
        refs|=codes(arr(n.get('cwes')),CWE)
        for x in arr(n.get('scores')):
            if isinstance(x,dict) and (ref:=score_ref(x.get('version'),x.get('baseScore'))):refs.add(ref)
    for x in arr(nv.get('products')):
        refs|=codes([obj(x).get('cwe')],CWE)
        # NVIDIA historic CSV doesn't establish a comparable CVSS version.
    if e.get('sourceId')=='nvd-cve':
        refs|={r for r in arr(n.get('trackerRefs')) if trackers.matches(r)}
    if e.get('sourceId')=='fedora-security':
        for bug in arr(bodhi.get('bugIds')):
            if re.fullmatch(r'[1-9][0-9]{0,11}',str(bug)):refs.add('BUGZILLA-REDHAT-'+str(bug))
    return refs
def archive_refs(row):
    if row.get('source') not in PUBLIC:return set()
    f=obj(row.get('fields'));refs=codes([row.get('id'),f.get('cve')],CVE)|codes(arr(f.get('cves')),CVE)|codes(arr(f.get('cwe')),CWE)
    # Alpine stores CVEs by fixed version; restrict parsing to exact documented IDs.
    for x in arr(f.get('fixedVersions')):refs|=codes(arr(obj(x).get('cves')),CVE)
    for x in arr(f.get('cvss')):
        if isinstance(x,dict) and (ref:=score_ref(x.get('version'),x.get('score'))):refs.add(ref)
    return refs
def period(date):
    return date[:7] if isinstance(date,str) and re.match(r'^\d{4}-(0[1-9]|1[0-2])',date) else 'sin-fecha'
def db_path(state):return Path(state)/'reference-index.sqlite'
@contextmanager
def graph_db(state,readonly=False):
    p=db_path(state)
    if readonly:c=sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True,timeout=4)
    else:
        c=sqlite3.connect(p,uri=True,timeout=15);os.chmod(p,0o600)
        c.execute('PRAGMA journal_mode=WAL');c.execute('PRAGMA synchronous=FULL')
        c.executescript("""CREATE TABLE IF NOT EXISTS progress(source TEXT,partition TEXT,digest TEXT,last TEXT,indexed INTEGER NOT NULL,done INTEGER NOT NULL,PRIMARY KEY(source,partition));
        CREATE TABLE IF NOT EXISTS docs(source TEXT,partition TEXT,id TEXT,title TEXT,url TEXT,date TEXT,period TEXT,PRIMARY KEY(source,partition,id));
        CREATE TABLE IF NOT EXISTS edges(ref TEXT,source TEXT,partition TEXT,id TEXT,PRIMARY KEY(source,partition,id,ref));
        CREATE INDEX IF NOT EXISTS edge_ref ON edges(ref,source,partition,id);
        CREATE TABLE IF NOT EXISTS ref_counts(source TEXT,partition TEXT,ref TEXT,period TEXT,n INTEGER NOT NULL,PRIMARY KEY(source,partition,ref,period));
        CREATE INDEX IF NOT EXISTS ref_counts_lookup ON ref_counts(ref,source,partition,period);""")
    c.row_factory=sqlite3.Row
    try:yield c
    finally:c.close()
def attach(c,state):
    p=Path(state)/'archive'/'records.sqlite'
    c.execute('ATTACH DATABASE ? AS arc',(p.resolve().as_uri()+'?mode=ro',))
def index_round(state,limit=BATCH):
    if type(limit)!=int or not 1<=limit<=BATCH:raise ValueError('limit')
    with graph_db(state) as c:
        attach(c,state)
        # Separate DB; hold source read snapshot only for one bounded batch.
        c.execute('BEGIN IMMEDIATE')
        try:
            p=c.execute("""SELECT f.source,f.partition,f.digest,p.digest AS old,p.last,p.indexed
                FROM arc.feeds f LEFT JOIN progress p USING(source,partition)
                WHERE f.source IN ('nvd','alpine') AND (p.digest IS NULL OR p.digest<>f.digest OR p.done=0)
                ORDER BY f.source DESC,f.partition DESC LIMIT 1""").fetchone()
            if not p:c.commit();return 0
            source,part,digest,old,last,indexed=tuple(p)
            if old!=digest:
                c.execute('DELETE FROM edges WHERE source=? AND partition=?',(source,part))
                c.execute('DELETE FROM docs WHERE source=? AND partition=?',(source,part))
                c.execute('DELETE FROM ref_counts WHERE source=? AND partition=?',(source,part))
                last=None;indexed=0
            sql='SELECT id,body FROM arc.records WHERE source=? AND partition=?'
            args=[source,part]
            if last is not None:sql+=' AND id>?';args.append(last)
            rows=c.execute(sql+' ORDER BY id LIMIT ?',(*args,limit)).fetchall()
            counts=collections.Counter()
            for r in rows:
                row=json.loads(r['body']);refs=archive_refs(row)
                if not refs:continue
                c.execute('INSERT INTO docs VALUES(?,?,?,?,?,?,?)',(source,part,r['id'],row['title'],row['url'],row['date'],period(row['date'])))
                c.executemany('INSERT INTO edges VALUES(?,?,?,?)',[(ref,source,part,r['id']) for ref in sorted(refs)])
                counts.update((ref,period(row['date'])) for ref in refs)
            c.executemany('INSERT INTO ref_counts VALUES(?,?,?,?,?) ON CONFLICT(source,partition,ref,period) DO UPDATE SET n=n+excluded.n',[(source,part,ref,month,n) for (ref,month),n in counts.items()])
            c.execute('INSERT OR REPLACE INTO progress VALUES(?,?,?,?,?,?)',(source,part,digest,rows[-1]['id'] if rows else last,indexed+len(rows),int(len(rows)<limit)))
            c.commit();return len(rows)
        except BaseException:c.rollback();raise
def archive_query(state,ref,page):
    try:
        with graph_db(state,True) as c:
            attach(c,state)
            c.execute('BEGIN')
            join=""" FROM edges e JOIN progress p USING(source,partition)
              JOIN arc.feeds f ON f.source=e.source AND f.partition=e.partition AND f.digest=p.digest
              JOIN docs d ON d.source=e.source AND d.partition=e.partition AND d.id=e.id
              WHERE e.ref=? AND e.source IN ('nvd','alpine')"""
            counts=[dict(x) for x in c.execute('''SELECT t.source,t.period,SUM(t.n) AS count FROM ref_counts t JOIN progress p USING(source,partition)
                 JOIN arc.feeds f ON f.source=t.source AND f.partition=t.partition AND f.digest=p.digest
                 WHERE t.ref=? AND t.source IN ('nvd','alpine') GROUP BY t.source,t.period ORDER BY t.period,t.source''',(ref,))]
            indexed=c.execute("""SELECT coalesce(sum(p.indexed),0) FROM progress p JOIN arc.feeds f USING(source,partition) WHERE p.digest=f.digest AND p.source IN ('nvd','alpine')""").fetchone()[0]
            total=c.execute("SELECT coalesce(sum(records),0) FROM arc.feeds WHERE source IN ('nvd','alpine')").fetchone()[0]
            # The count is a reference count; historical assessments lack issuer/role.
            n=sum(x['count'] for x in counts)
            sample=[dict(x) for x in c.execute('SELECT d.*'+join+" ORDER BY CASE WHEN d.period='sin-fecha' THEN 1 ELSE 0 END,d.period DESC,e.source,e.partition,e.id LIMIT 30 OFFSET ?",(ref,(page-1)*30))]
            return {'available':True,'indexed':indexed,'public':total,'count':n,'byPeriod':counts,'entries':sample,'page':page,'pages':max(1,(n+29)//30)}
    except (OSError,sqlite3.Error):return {'available':False,'indexed':None,'public':None,'count':None,'byPeriod':[],'entries':[],'page':page,'pages':None}
_lock=threading.Lock()
_generation=None
_live_map={}
def live_query(live,ref):
    from .git_feed import public_access
    global _generation,_live_map
    if live is None:return {'available':False,'count':None,'entries':[],'byPeriod':[]}
    key=(live.get('generatedAt'),len(live.get('entries',[])),live.get('tagConfigurationSha256'))
    with _lock:
        if key!=_generation:
            m=collections.defaultdict(list);policies=observatory.load_policy()
            for e in live.get('entries',[]):
                p=policies.get(e.get('sourceId'))
                if not p or not public_access(e) or not public_access(p) or e.get('rightsEvidence')!=p['rightsEvidence'] or e.get('licence')!=p['licence'] or not observatory.allowed_record(e['sourceId'],e.get('url','')):continue
                for r in live_refs(e):m[r].append(e)
            _live_map=m;_generation=key
        records=list(_live_map.get(ref,[]))
    records.sort(key=lambda x:(x.get('published') or '',x['id']),reverse=True)
    counts=collections.Counter((e['sourceId'],period(e.get('published'))) for e in records)
    out=[]
    for e in records[:30]:
        row={'id':e['id'],'publisher':e['publisher'],'title':e['title'],'date':e.get('published'),'url':e['url'],'rightsEvidence':e['rightsEvidence'],'source':e['sourceId']}
        if SCORE.fullmatch(ref):
            row['ratings']=[{k:x.get(k) for k in ('version','baseScore','type','source')} for x in arr(obj(e.get('nvdMetadata')).get('scores')) if isinstance(x,dict) and score_ref(x.get('version'),x.get('baseScore'))==ref]
        out.append(row)
    return {'available':True,'count':len(records),'entries':out,'byPeriod':[{'source':src,'period':p,'count':n} for (src,p),n in sorted(counts.items())],'generatedAt':live.get('generatedAt')}
def query(state,live,ref,page=1):
    r=normalize_ref(ref)
    if type(page)!=int or not 1<=page<=100000:raise ValueError('page')
    from . import reference_cache,bugzilla_cache
    recent=live_query(live,r);hist=archive_query(state,r,page)
    return {'schema':'fox.reference-graph.v1','reference':r,'official':official(r),'observatory':recent,'historical':hist,
            'dictionary':reference_cache.get(state,r) if CWE.fullmatch(r) else None,
            'bugzilla':bugzilla_cache.get(state,r) if trackers.matches(r) else None,
            'relatedBugzilla':bugzilla_cache.linked(state,r) if CVE.fullmatch(r) else [],
            'canRequest':bool((CWE.fullmatch(r) or trackers.matches(r)) and ((recent.get('count') or 0) or (hist.get('count') or 0))),
            'note':'Recuentos por fecha de publicación y fuente, no incidentes únicos ni explotación. Sin fecha se conserva separada. Un CVSS de otra versión o emisor no es directamente comparable.'}
def render(d):
    ref=d['reference'];a=d['observatory'];h=d['historical']
    parts=['<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>FOX · Referencias</title><style>body{background:#10171d;color:#e5eef3;font:16px/1.5 monospace;margin:1rem}main{max-width:1100px;margin:auto}a{color:#70dacc}section{border:1px solid #39545b;padding:1rem;margin:.8rem 0}td,th{padding:.3rem;text-align:left}button,input{font:inherit;max-width:95%}a:focus{outline:2px solid #fff}</style><main><nav><a href="/noc-etiquetas.html">Nube de etiquetas</a> · <a href="/noc-formacion.html">Formación</a> · <a href="/noc-archivo.html">Archivo</a> · <a href="/noc-referencia.json?'+ESC(urlencode({'ref':ref}))+'">JSON</a></nav><h1>'+ESC(ref)+'</h1><p>'+ESC(d['note'])+'</p><p><a href="'+ESC(d['official'])+'" rel="noopener noreferrer">Fuente oficial / metodología</a></p><form action="/noc-referencia.html"><label>Referencia <input name="ref" value="'+ESC(ref)+'" maxlength="64"></label> <button>Consultar</button></form>']
    topic='cwe' if CWE.fullmatch(ref) else 'cve' if CVE.fullmatch(ref) else 'cvss' if SCORE.fullmatch(ref) else 'paquetes'
    parts.append('<p><a href="/noc-etiquetas.html?tag='+topic+'">Dossiers formativos relacionados y nube</a></p>')
    if SCORE.fullmatch(ref):parts.append('<p>Valor citado de la fuente, no cálculo FOX. La captura histórica no conserva emisor, rol ni vector; consultar el documento original y el estándar antes de comparar.</p>')
    if d['dictionary']:
        c=d['dictionary'];parts.append('<section><h2>Ficha de referencia CWE</h2><p>Estado del cotejo: '+ESC(c['status'])+'</p>')
        if c.get('name'):parts.append('<p>'+ESC(c['name'])+' · '+ESC(c.get('abstraction',''))+' · '+ESC(c.get('sourceStatus',''))+'</p><small>'+ESC(c['notice'])+' · <a href="https://cwe.mitre.org/about/termsofuse.html">Condiciones de MITRE</a></small>')
        parts.append('</section>')
    if CWE.fullmatch(ref) and d['canRequest'] and not (d['dictionary'] or {}).get('name'):
        parts.append('<form method="post" action="/noc-referencia-solicitar"><input type="hidden" name="ref" value="'+ESC(ref)+'"><button>Solicitar cotejo oficial CWE</button></form><p>Cola acotada y deduplicada; no hace una consulta inmediata ni almacena el documento completo.</p>')
    if trackers.matches(ref):
        provider=trackers.provider(ref); label=trackers.LABEL[provider]
        b=d['bugzilla'] or {}; r=b.get('record')
        parts.append('<section><h2>Ficha '+ESC(label)+' · bajo demanda</h2><p>Estado del cotejo: '+ESC(b.get('status','no solicitado'))+'</p>')
        if provider!='redhat':parts.append('<p>La consulta documental conserva los metadatos localmente para revisión de derechos; no se publican automáticamente.</p>')
        if b.get('status')=='rights-review':parts.append('<p>Metadatos verificados y reservados para revisión editorial local; consulta el enlace original. No exportados a Git ni al RAG público.</p>')
        if r:
            parts.append('<dl>')
            for key,title in [('product','Producto'),('component','Componente'),('package','Paquete'),('sourcePackage','Paquete fuente'),('fixedVersions','Versiones corregidas'),('foundVersions','Versiones afectadas'),('state','Estado'),('closedTime','Cerrado'),('version','Versión reportada'),('status','Estado'),('resolution','Resolución'),('severity','Severidad del ticket'),('priority','Prioridad'),('target_milestone','Hito declarado'),('creationTime','Creado'),('lastChangeTime','Última modificación')]:
                if key in r:parts.append('<dt>'+ESC(title)+'</dt><dd>'+ESC(r[key])+'</dd>')
            parts.append('</dl><p>Alias CVE publicados: '+links(r.get('cves',[]))+'</p><p>Versiones locales distintas: '+ESC(b.get('historicalVersions'))+' · caché de hechos; no prueba instalación ni exposición local.</p><p><a href="https://fox.ask-jeeves.pro/taller-rag.html">Disponible para taller RAG · colección de incidencias</a></p>')
        if d['canRequest'] and not r and b.get('status') not in ('pending','running','transient','paused','review','not-found','unavailable','withdrawn','rights-review'):
            parts.append('<form method="post" action="/noc-referencia-solicitar"><input type="hidden" name="ref" value="'+ESC(ref)+'"><button>Solicitar ficha oficial '+ESC(label)+'</button></form>')
        parts.append('<p>Se consulta únicamente un ticket público enlazado; caché local, sin datos personales, comentarios, adjuntos ni licencia CC atribuida. <a href="'+ESC(trackers.POLICY[provider])+'">Fuente y condiciones</a>.</p></section>')
    if d.get('relatedBugzilla'):
        parts.append('<section><h2>Alias CVE declarados por los gestores</h2><p>'+links(d['relatedBugzilla'])+'</p></section>')
    for label,data in [('Observatorio',a),('Archivo histórico',h)]:
        parts.append('<section><h2>'+ESC(label)+'</h2><p>'+ESC(data['count'] if data['available'] else 'No disponible')+' referencias</p>')
        if label=='Archivo histórico' and data['available']:parts.append('<p>Cobertura del índice: '+ESC(data['indexed'])+' / '+ESC(data['public'])+'; parcial hasta completar.</p>')
        parts.append('<details open><summary>Tendencia por mes y editor</summary><table><thead><tr><th>Fecha</th><th>Fuente</th><th>Referencias</th></tr></thead><tbody>')
        parts.extend('<tr><td>'+ESC(x['period'])+'</td><td>'+ESC(x['source'])+'</td><td>'+ESC(x['count'])+'</td></tr>' for x in data['byPeriod']);parts.append('</tbody></table></details><ol>')
        for x in data['entries']:
            source=x['url'];title=ESC(x['title'])
            if label=='Observatorio':title='<a href="https://fox.ask-jeeves.pro/observatorio.html?'+ESC(urlencode({'ficha':x['id']}))+'">'+title+'</a>'
            if library.safe_url(source):title+=' · <a href="'+ESC(source)+'">Original</a>'
            parts.append('<li>'+title+' · '+ESC(x.get('date') or 'sin fecha')+' · '+ESC(x['source']))
            for v in x.get('ratings',[]):parts.append('<p>CVSS '+ESC(v['version'])+' · '+ESC(v['baseScore'])+' · '+ESC(v['source'])+' ('+ESC(v['type'])+')</p>')
            parts.append('</li>')
        parts.append('</ol>')
        if label=='Archivo histórico' and data['available']:
            p=data['page'];pages=data['pages']
            for target,caption in [(p-1,'Anterior'),(p+1,'Siguiente')]:
                if 1<=target<=pages:parts.append('<a href="/noc-referencia.html?'+ESC(urlencode({'ref':ref,'page':target}))+'">'+caption+'</a> ')
            parts.append('<p>Página '+str(p)+'/'+str(pages)+'</p>')
        parts.append('</section>')
    return ''.join(parts)+'</main></html>'

def overview(state,live):
    recent=live_query(live,'CWE-1')
    with _lock:
        top=sorted(((r,len(items)) for r,items in _live_map.items() if CWE.fullmatch(r)),key=lambda x:(-x[1],x[0]))[:20] if live is not None else []
        bug=sorted(((r,len(items)) for r,items in _live_map.items() if BUG.fullmatch(r)),key=lambda x:(-x[1],x[0]))[:20] if live is not None else []
        other={p:sorted(((r,len(items)) for r,items in _live_map.items() if trackers.PATTERNS[p].fullmatch(r)),key=lambda x:(-x[1],x[0]))[:20] for p in ('debian','alpine')} if live is not None else {'debian':[],'alpine':[]}
    hist={'available':False,'indexed':None,'public':None,'topCwe':[]}
    try:
        with graph_db(state,True) as c:
            attach(c,state)
            idx=c.execute("SELECT coalesce(sum(p.indexed),0) FROM progress p JOIN arc.feeds f USING(source,partition) WHERE p.digest=f.digest AND p.source IN ('nvd','alpine')").fetchone()[0]
            total=c.execute("SELECT coalesce(sum(records),0) FROM arc.feeds WHERE source IN ('nvd','alpine')").fetchone()[0]
            h=c.execute('''SELECT t.ref,SUM(t.n) AS n FROM ref_counts t JOIN progress p USING(source,partition)
              JOIN arc.feeds f ON f.source=t.source AND f.partition=t.partition AND f.digest=p.digest
              WHERE t.ref>='CWE-' AND t.ref<'CWF' AND t.source IN ('nvd','alpine')
              GROUP BY t.ref ORDER BY n DESC,t.ref LIMIT 20''').fetchall()
            hist={'available':True,'indexed':idx,'public':total,'topCwe':[{'reference':r[0],'count':r[1]} for r in h]}
    except (OSError,sqlite3.Error):pass
    return {'schema':'fox.reference-overview.v1','observatory':{'available':recent['available'],'topCwe':[{'reference':r,'count':n} for r,n in top],'topBugzilla':[{'reference':r,'count':n} for r,n in bug],'topDebianBTS':[{'reference':r,'count':n} for r,n in other['debian']],'topAlpineAports':[{'reference':r,'count':n} for r,n in other['alpine']]},'historical':hist,'note':'Frecuencia por corpus e identificador; un registro puede tener varios CWE. No prueba explotación, impacto ni incidencia local.'}
def render_overview(data):
    out=['<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>FOX · Referencias cruzadas</title><style>body{background:#10171d;color:#e5eef3;font:16px/1.5 monospace;margin:1rem}main{max-width:1100px;margin:auto}a{color:#70dacc}section{border:1px solid #39545b;padding:1rem;margin:.8rem 0}input,button{font:inherit;max-width:95%}</style><main><nav><a href="/noc-etiquetas.html">Nube</a> · <a href="/noc-formacion.html">Formación</a> · <a href="/noc-archivo.html">Archivo</a> · <a href="/noc-referencia.json">JSON</a></nav><h1>FOX · Referencias y tendencias</h1><p>'+ESC(data['note'])+'</p><form action="/noc-referencia.html"><label>CVE, CWE, CVSS o ticket <input name="ref" maxlength="64" placeholder="CWE-252"></label> <button>Consultar</button></form><p>Ejemplos de navegación: '+link('CWE-252')+' · '+link('CWE-787')+' · '+link('CVSS-4.0:9.2')+' · '+link('CVSS-3.1:9.8')+'</p>']
    out.append('<p>Gestores prioritarios: <a href="https://bugzilla.redhat.com/">Fedora/Red Hat</a> · <a href="https://www.debian.org/Bugs/">Debian BTS</a> · <a href="https://gitlab.alpinelinux.org/alpine/aports/-/issues">Alpine Aports</a>. Identificadores: BUGZILLA-REDHAT-N, DEBIAN-BUG-N, ALPINE-APORTS-N. Las nuevas referencias de Debian y Alpine aparecerán al actualizar las fichas NVD que las citan expresamente; sin autorización editorial sus metadatos se conservan únicamente en local.</p>')
    h=data['historical'];out.append('<p>Índice histórico: '+ESC(h['indexed'] if h['available'] else 'no disponible')+' / '+ESC(h['public'] if h['available'] else '—')+'</p>')
    for title,rows in [('CWE · histórico',h['topCwe']),('CWE · observatorio',data['observatory']['topCwe']),('Bugzilla Red Hat · observatorio Fedora',data['observatory']['topBugzilla']),('Debian BTS · referencias citadas',data['observatory']['topDebianBTS']),('Alpine Aports · referencias citadas',data['observatory']['topAlpineAports'])]:
        out.append('<section><h2>'+ESC(title)+'</h2><ol>')
        out.extend('<li>'+link(x['reference'])+' · '+ESC(x['count'])+'</li>' for x in rows);out.append('</ol></section>')
    return ''.join(out)+'</main></html>'

def main():
    p=argparse.ArgumentParser();p.add_argument('--state',type=Path,default=Path(os.environ.get('FOX_STATE','/var/lib/fox-ask-jeeves')));a=p.parse_args()
    print('reference-index',index_round(a.state),flush=True)
if __name__=='__main__':main()
