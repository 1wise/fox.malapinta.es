"""FOX historical archive. Independent disk-backed index; no raw source payloads published."""
from __future__ import annotations
import argparse, datetime as dt, hashlib, html, json, os, re, sqlite3, tempfile, time, urllib.parse, shutil
from contextlib import contextmanager
from pathlib import Path
from . import archive_tags as at
from collections import Counter

STATE=Path(os.environ.get('FOX_STATE','/var/lib/fox-ask-jeeves'))
ARCHIVE=STATE/'archive'
SOURCES={
 'nvd':{'publisher':'NIST / NVD','accessEvidence':'https://nvd.nist.gov/vuln/data-feeds','rightsEvidence':'https://nvd.nist.gov/developers/terms-of-use','licenseNotice':'NVD: datos factuales; sin aval de NIST, conservar atribución y condiciones de terceros.','public':True},
 'debian':{'publisher':'Debian Security Tracker','accessEvidence':'https://security-tracker.debian.org/tracker/','rightsEvidence':'https://www.debian.org/license','licenseNotice':'Licencia de base masiva pendiente; índice local de campos factuales, no publicación.','public':False},
 'alpine':{'publisher':'Alpine Linux SecDB','accessEvidence':'https://secdb.alpinelinux.org/','rightsEvidence':'https://secdb.alpinelinux.org/license.txt','licenseNotice':'CC BY-SA 4.0, Alpine Linux SecDB; selección y transformación factual FOX.','license':'CC BY-SA 4.0','attribution':'Alpine Linux Security Database','public':True},
}
PART=re.compile(r'[a-z0-9][a-z0-9.-]{0,63}\Z')
YEAR=re.compile(r'(?:[0-9]{4}|undated)\Z')
def stable(x): return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def sha(b): return hashlib.sha256(b).hexdigest()
def utc(): return dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')
def schema(c):
    c.executescript("""
    CREATE TABLE IF NOT EXISTS feeds(source TEXT NOT NULL, partition TEXT NOT NULL, fetched TEXT NOT NULL, digest TEXT NOT NULL, records INTEGER NOT NULL, PRIMARY KEY(source,partition));
    CREATE TABLE IF NOT EXISTS records(source TEXT NOT NULL, partition TEXT NOT NULL, id TEXT NOT NULL, year TEXT NOT NULL, title TEXT NOT NULL, url TEXT NOT NULL, body TEXT NOT NULL, PRIMARY KEY(source,partition,id));
    CREATE INDEX IF NOT EXISTS archive_idx ON records(source,year,partition,id);
    CREATE INDEX IF NOT EXISTS archive_id ON records(id);
    CREATE TABLE IF NOT EXISTS refs(ref TEXT NOT NULL,source TEXT NOT NULL,partition TEXT NOT NULL,id TEXT NOT NULL,PRIMARY KEY(ref,source,partition,id));
    CREATE INDEX IF NOT EXISTS refs_partition ON refs(source,partition);
    CREATE TABLE IF NOT EXISTS job(source TEXT NOT NULL, partition TEXT NOT NULL, last INTEGER, status TEXT NOT NULL, detail TEXT, etag TEXT, modified TEXT, PRIMARY KEY(source,partition));
    """)
    at.schema(c)
@contextmanager
def db(path=ARCHIVE, *, readonly=False):
    path=Path(path)
    if readonly:
        c=sqlite3.connect(path.joinpath('records.sqlite').resolve().as_uri()+'?mode=ro',uri=True,timeout=5)
    else:
        path.mkdir(parents=True,exist_ok=True)
        c=sqlite3.connect(path/'records.sqlite',timeout=30)
        os.chmod(path/'records.sqlite',0o600)
        c.execute('PRAGMA journal_mode=WAL');c.execute('PRAGMA synchronous=FULL')
        schema(c)
    c.row_factory=sqlite3.Row
    try:yield c
    finally:c.close()
def project(row,source,partition):
    if not isinstance(row,dict) or row.get('source')!=source or source not in SOURCES or not PART.fullmatch(partition):raise ValueError('source/partition')
    rid=row.get('id');year=row.get('year');title=row.get('title');url=row.get('url');date=row.get('date')
    if not isinstance(rid,str) or not 0<len(rid)<=512 or any(ord(x)<32 for x in rid) or not isinstance(year,str) or not YEAR.fullmatch(year):raise ValueError('identity')
    if not isinstance(title,str) or not 0<len(title)<=512 or any(ord(x)<32 for x in title):raise ValueError('title')
    if not isinstance(url,str) or len(url)>2048:raise ValueError('url')
    u=urllib.parse.urlsplit(url)
    hosts={'nvd':{'nvd.nist.gov'},'debian':{'security-tracker.debian.org'},'alpine':{'secdb.alpinelinux.org','pkgs.alpinelinux.org'}}
    if u.scheme!='https' or u.hostname not in hosts[source] or u.username or u.password or u.port not in (None,443):raise ValueError('source URL')
    if date is not None:
        if not isinstance(date,str) or len(date)>60:raise ValueError('date')
        dt.datetime.fromisoformat(date.replace('Z','+00:00'))
    if not isinstance(row.get('fields'),dict):raise ValueError('fields')
    v={'id':rid,'source':source,'partition':partition,'year':year,'title':title,'url':url,'date':date,'fields':row['fields'],**SOURCES[source], 'scope':'documentary_reference_not_local_incident'}
    raw=stable(v)
    if len(raw.encode())>2*1024*1024:raise ValueError('record too large')
    v['rowSha256']=sha(raw.encode())
    return v
def ingest(c,source,partition,records,digest):
    """Replace only this complete feeder's partition. A malformed feed rolls back in full."""
    if source not in SOURCES or not PART.fullmatch(partition) or not re.fullmatch(r'[0-9a-f]{64}',digest):raise ValueError('partition/digest')
    count=0
    counts=Counter()
    with c:
        c.execute('BEGIN IMMEDIATE')
        c.execute('DELETE FROM records WHERE source=? AND partition=?',(source,partition))
        c.execute('DELETE FROM refs WHERE source=? AND partition=?',(source,partition))
        at.clear(c,source,partition)
        for row in records:
            r=project(row,source,partition)
            c.execute('INSERT INTO records VALUES(?,?,?,?,?,?,?)',(source,partition,r['id'],r['year'],r['title'],r['url'],stable(r)))
            refs=set(re.findall(r'\bCVE-[0-9]{4}-[0-9]{4,12}\b',stable(r['fields'])+' '+r['id'],re.I))
            c.executemany('INSERT INTO refs VALUES(?,?,?,?)',[(v.upper(),source,partition,r['id']) for v in sorted(refs)])
            at.add(c,r,counts)
            count+=1
        if count==0:
            prior=c.execute('SELECT records FROM feeds WHERE source=? AND partition=?',(source,partition)).fetchone()
            if source!='alpine' or (prior and prior[0]):raise ValueError('empty partition; keeping previous snapshot')
        c.execute('INSERT OR REPLACE INTO feeds VALUES(?,?,?,?,?)',(source,partition,utc(),digest,count))
        at.flush(c,source,partition,counts);at.finish(c,source,partition,count)
    return count
def query(c, source='',year='',q='',page=1,*,public=True,tag=''):
    if source and source not in SOURCES or year and not YEAR.fullmatch(year) or type(page)!=int or not 1<=page<=1000000 or not isinstance(q,str) or len(q)>160:raise ValueError('query')
    if not isinstance(tag,str) or tag and tag not in at.labels():raise ValueError('tag')
    wh=[];args=[]
    if tag:
        if at.available(c):
            wh.append('EXISTS (SELECT 1 FROM archive_record_tags t JOIN archive_tag_progress v USING(source,partition) WHERE t.tag=? AND v.fingerprint=? AND t.source=records.source AND t.partition=records.partition AND t.id=records.id)');args.extend((tag,at.fingerprint()))
        else:wh.append('0=1')
    if public:wh.append("source IN ('nvd','alpine')")
    if source:wh.append('source=?');args.append(source)
    if year:wh.append('year=?');args.append(year)
    if q and re.fullmatch(r'CVE-[0-9]{4}-[0-9]{4,12}',q,re.I):
        wh.append('EXISTS (SELECT 1 FROM refs WHERE refs.ref=? AND refs.source=records.source AND refs.partition=records.partition AND refs.id=records.id)');args.append(q.upper())
    elif q:
        q=q.replace('\\','\\\\').replace('%','\\%').replace('_','\\_')
        wh.append("(id LIKE ? ESCAPE '\\' OR title LIKE ? ESCAPE '\\')");args.extend(('%'+q+'%',)*2)
    where=' WHERE '+' AND '.join(wh) if wh else ''
    count=c.execute('SELECT count(*) FROM records'+where,args).fetchone()[0]
    # Bounded *page*, not total catalog. Indexed ordering; no full JSON to browsers.
    entries=[json.loads(r['body']) for r in c.execute('SELECT body FROM records'+where+' ORDER BY source,year,partition,id LIMIT 50 OFFSET ?',(*args,(page-1)*50))]
    at.page_tags(c,entries)
    tag_counts,indexed=at.scope(c,source,year,public)
    feeds=[dict(r) for r in c.execute('SELECT * FROM feeds ORDER BY source,partition')]
    jobs=[dict(r) for r in c.execute('SELECT source,partition,last,status,detail FROM job ORDER BY source,partition')]
    return {'schema':'fox.archive.v1','totalDistinct':sum(x['records'] for x in feeds if not public or SOURCES[x['source']]['public']),'localOnlyCount':sum(x['records'] for x in feeds if not SOURCES[x['source']]['public']),'filteredCount':count,'page':page,'pages':max(1,(count+49)//50),'entries':entries,'tagCounts':tag_counts,'tagFilter':tag,'tagConfigurationSha256':at.fingerprint(),'tagIndexedCount':indexed,'tagIndexScope':'source/year facets; ignores text and selected tag; indexed count by source, not year; partial during backfill; entry tags derived separately and excluded from rowSha256','partitions':feeds,'jobs':jobs,'sourceRights':SOURCES,'note':'Referencias históricas por fuente, no incidentes únicos; no añadir a ciegas a los totales del observatorio.'}
def render(d,source='',year='',q='',tag=''):
    from fox_crawler import reference_graph as rg
    e=lambda x:html.escape(str(x),quote=True)
    def url(p):return '/noc-archivo.html?'+urllib.parse.urlencode(dict(source=source,year=year,q=q,page=p,tag=tag))
    def tagurl(t):return '/noc-archivo.html?'+urllib.parse.urlencode(dict(source=source,year=year,q=q,tag=t))
    summary={}
    for x in d['partitions']:summary[x['source']]=summary.get(x['source'],0)+x['records']
    opts=''.join('<option value="'+e(k)+'"'+(' selected' if source==k else '')+'>'+e(v['publisher'])+'</option>' for k,v in SOURCES.items())
    # No active script, original documents link directly to publishers.
    out=['<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>FOX · Archivo histórico</title><style>body{background:#10171d;color:#e6ebee;font:16px monospace;margin:1rem}a{color:#6ee7a8}main{max-width:1100px;margin:auto}article{border:1px solid #39545b;padding:1rem;margin:.6rem 0;overflow-wrap:anywhere}pre{white-space:pre-wrap;overflow-wrap:anywhere}input,select,button{font:inherit;max-width:95%}</style><main><nav><a href="https://fox.ask-jeeves.pro/observatorio.html">Observatorio</a> · <a href="https://fox.malapinta.es/noc-observatorio.html">Guild</a> · <a href="/noc-referencia.html">Referencias y tendencias</a> · <a href="/noc-formacion.html">Árboles formativos</a> · <a href="/noc-etiquetas.html">Nube común</a> · <a href="/noc-archivo.json">JSON</a></nav><h1>FOX · Archivo histórico</h1>', '<p>'+e(d['note'])+'</p>','<p>Total archivo: '+e(d['totalDistinct'])+' · '+e(d['filteredCount'])+' resultados</p>','<ul>'+''.join('<li>'+e(k)+': '+e(v)+(' (índice local; consulta pública no habilitada)' if not SOURCES[k]['public'] else '')+'</li>' for k,v in sorted(summary.items()))+'</ul>',
       '<form action="/noc-archivo.html"><label>Fuente <select name="source"><option value="">Todas</option>'+opts+'</select></label> <label>Año <input name="year" value="'+e(year)+'"></label> <label>Buscar <input name="q" maxlength="160" value="'+e(q)+'"></label> <input type="hidden" name="tag" value="'+e(tag)+'"> <button>Consultar</button></form>']
    clouds=d.get('tagCounts',{});max_count=max(clouds.values(),default=1)
    out+=['<section><h2>Nube histórica de etiquetas</h2><p>Índice derivado: '+e(d.get('tagIndexedCount',0))+' referencias clasificadas (por fuente); cifras de fuente/año, independientes del texto de búsqueda. Puede estar completándose.</p><a href="'+e(tagurl(''))+'">Todas</a> · '+ ' '.join('<a style="font-size:'+str(round(1+0.55*(n/max_count)**.5,2))+'rem" href="'+e(tagurl(t))+'">'+e(at.labels().get(t,t))+' · '+e(n)+'</a>' for t,n in clouds.items())+'</section>']
    if not d['partitions']:out+=['<p>Archivo todavía sin importar; no significa ausencia de registros.</p>']
    for r in d['entries']:
        out+=['<article><h2>'+e(r['title'])+'</h2><p>'+e(r['source'])+' · '+e(r['partition'])+' · '+e(r['year'])+'</p><a href="'+e(r['url'])+'">Fuente oficial</a><p>'+ ' · '.join('<a href="'+e(tagurl(t))+'">'+e(at.labels().get(t,t))+'</a>' for t in r.get('tags',[]))+'</p><p>Referencias cruzadas: '+rg.links(sorted(rg.archive_refs(r)))+'</p><pre>'+e(json.dumps(r['fields'],ensure_ascii=False,indent=2))+'</pre><small>'+e(r['licenseNotice'])+'</small></article>']
    p=d['page'];out+=['<p>Página '+e(p)+'/'+e(d['pages'])+' '+('<a href="'+e(url(p-1))+'">Anterior</a> ' if p>1 else '')+('<a href="'+e(url(p+1))+'">Siguiente</a>' if p<d['pages'] else '')+'</p>','<details><summary>Cobertura por lote</summary><ul>'+''.join('<li>'+e(x['source']+' / '+x['partition']+' · '+str(x['records'])+' · '+x['fetched'])+'</li>' for x in d['partitions'])+'</ul></details>','<details><summary>Estado de obtención</summary><ul>'+''.join('<li>'+e(x['source']+' / '+x['partition']+' · '+x['status']+' · '+str(x['detail'] or ''))+'</li>' for x in d['jobs'])+'</ul></details></main></html>']
    return ''.join(out)
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--state',type=Path,default=ARCHIVE);p=ap.add_subparsers(dest='cmd',required=True)
    p.add_parser('init');p.add_parser('status');p.add_parser('tick');p.add_parser('export')
    l=p.add_parser('lookup');l.add_argument('--source',choices=SOURCES,default='');l.add_argument('--q',default='');l.add_argument('--page',type=int,default=1);l.add_argument('--tag',default='')
    v=p.add_parser('verify');v.add_argument('path',type=Path)
    v=p.add_parser('resume');v.add_argument('source',choices=SOURCES)
    args=ap.parse_args()
    if args.cmd=='verify':
        from . import exporter
        print(stable(exporter.verify(args.path)));return
    if args.cmd=='tick':
        from . import scheduler
        scheduler.tick(args.state);return
    if args.cmd=='resume':
        from . import scheduler
        scheduler.resume(args.source);return
    with db(args.state) as c:
        if args.cmd=='status':
            status=query(c,public=False);status.pop('entries');print(stable(status))
        elif args.cmd=='lookup':
            print(stable(query(c,source=args.source,q=args.q,page=args.page,public=False,tag=args.tag)))
        elif args.cmd=='export':
            from . import exporter
            print(exporter.export(c,args.state/'git'))
if __name__=='__main__':main()
