"""One archival job per provider per round. Shares documentary live-provider budget."""
from __future__ import annotations
import concurrent.futures, datetime as dt, hashlib, os, sqlite3, tempfile, time, urllib.error, urllib.request
from pathlib import Path
from . import archive as a
from .adapters import nvd_archive as nvd, debian_archive as deb, alpine_archive as alp
P={'nvd':'services.nvd.nist.gov','debian':'www.debian.org','alpine':'secdb.alpinelinux.org'}
INTERVAL=660; DAY=86400; BACKOFF=1800
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):raise ValueError('unexpected redirect')
def fetch(url,path,limit,contact,previous=()):
    # No user-input endpoints or redirects. Official fixed URLs only.
    if url not in {deb.SOURCE_URL,*[alp.source_url(r,p) for r,p in alp.SOURCES]}:raise ValueError('source URL')
    headers={'User-Agent':f'FoxMalapinta-Documental/0.2 (+{contact})','Accept':'application/json','Accept-Encoding':'identity'}
    for name,val in zip(('If-None-Match','If-Modified-Since'),previous):
        if isinstance(val,str) and 0<len(val)<512 and all(ord(x)>=32 for x in val):headers[name]=val
    req=urllib.request.Request(url,headers=headers)
    opener=urllib.request.build_opener(NoRedirect(),urllib.request.ProxyHandler({}))
    try:
        with opener.open(req,timeout=60) as resp:
            if resp.status!=200 or resp.geturl()!=url or resp.headers.get('Content-Encoding','identity').lower()!='identity':raise ValueError('invalid response')
            if resp.headers.get('Content-Type','').split(';')[0].lower() not in ('application/json','text/plain','application/octet-stream'):raise ValueError('unexpected content type')
            if resp.headers.get('Content-Length') and int(resp.headers['Content-Length'])>limit:raise ValueError('content too large')
            size=0;h=hashlib.sha256();deadline=time.monotonic()+900
            with path.open('xb') as f:
                while True:
                    if time.monotonic()>deadline:raise TimeoutError('deadline')
                    chunk=resp.read(min(65536,limit-size+1))
                    if not chunk:break
                    size+=len(chunk)
                    if size>limit:raise ValueError('content bound')
                    h.update(chunk);f.write(chunk)
            if not size:raise ValueError('empty response')
            return h.hexdigest(),resp.headers.get('ETag'),resp.headers.get('Last-Modified')
    except urllib.error.HTTPError as err:
        if err.code==304:return None,*previous
        raise
def partitions(today=None):
    y=(today or dt.date.today()).year
    return {'nvd':[str(i) for i in range(y,2001,-1)],'debian':['tracker'],'alpine':[f'{r}.{p}' for r,p in reversed(alp.SOURCES)]}
def choose(c,source,opts,now):
    # Unseen partitions go first; retry transient failures only after backoff.
    rows={r['partition']:r for r in c.execute('SELECT * FROM job WHERE source=?',(source,))}
    for p in opts:
        if p not in rows:return p
    due=[]
    for p in opts:
        r=rows[p]
        if r['status']=='paused':continue
        # Static releases are refreshed less often; current NVD and Debian daily.
        recent=(source=='debian' or source=='nvd' and p==opts[0] or source=='alpine' and (p.startswith('edge.') or p.startswith(alp.RELEASES[-2]+'.')))
        interval=(DAY if recent else 7*DAY) if r['status'] in ('ok','not-modified') else (DAY if r['status']=='not-found' else BACKOFF)
        if now-(r['last'] or 0)>=interval:due.append((r['last'] or 0,p))
    return min(due)[1] if due else None
def live_schema(c):
    c.execute("""CREATE TABLE IF NOT EXISTS archive_provider(provider TEXT PRIMARY KEY,last INTEGER NOT NULL,status TEXT NOT NULL,until INTEGER NOT NULL DEFAULT 0)""")
def reserve(source,now,state):
    from fox_crawler import worker as w
    with w.database(state) as c:
        live_schema(c);c.commit()
        c.execute('BEGIN IMMEDIATE')
        g=w.provider_state(c).get(P[source],{'last':None,'paused':[]})
        if g['paused'] or g['last'] is not None and now-g['last']<INTERVAL:
            c.commit();return False
        c.execute('INSERT OR REPLACE INTO archive_provider VALUES(?,?,?,?)',(P[source],now,'running',now+3600));c.commit()
    return True
def release(source,state,status):
    from fox_crawler import worker as w
    with w.database(state) as c:
        live_schema(c)
        with c:c.execute('UPDATE archive_provider SET last=?,status=?,until=0 WHERE provider=?',(int(time.time()),status,P[source]))
def resume(source):
    from fox_crawler import worker as w
    with w.database(a.STATE) as c:
        live_schema(c)
        with c:c.execute("UPDATE archive_provider SET status='ok',until=0 WHERE provider=? AND status='paused'",(P[source],))
    with a.db() as c:
        with c:c.execute("UPDATE job SET status='retry' WHERE source=? AND status='paused'",(source,))
def one(source,opts,path,contact,now=None,state=None):
    now=int(time.time() if now is None else now);state=a.STATE if state is None else state
    with a.db(path) as c:
        p=choose(c,source,opts,now)
        if not p:return 'idle'
    if not reserve(source,now,state):return 'provider-wait'
    final='error'; detail=None;etag=modified=None
    try:
        with a.db(path) as c:
            j=c.execute('SELECT * FROM job WHERE source=? AND partition=?',(source,p)).fetchone()
            etag,modified=(j['etag'],j['modified']) if j else (None,None)
            prior=c.execute('SELECT digest FROM feeds WHERE source=? AND partition=?',(source,p)).fetchone()
            before=prior['digest'] if prior else None
            with c:c.execute('INSERT OR REPLACE INTO job VALUES(?,?,?,?,?,?,?)',(source,p,now,'running',None,etag,modified))
            with tempfile.TemporaryDirectory(prefix='download-',dir=path) as tmp:
                tmp=Path(tmp)
                if source=='nvd':
                    raw,meta=nvd.fetch_feed(int(p),tmp,before,contact)
                    digest=meta['sha256']
                    generator=lambda:nvd.iter_records(raw,year=int(p))
                else:
                    raw=tmp/'feed.json'
                    if source=='debian':
                        url=deb.SOURCE_URL;limit=deb.MAX_BYTES;generator=lambda:deb.iter_records(raw)
                    else:
                        rel,repo=p.rsplit('.',1);url=alp.source_url(rel,repo);limit=alp.MAX_BYTES;generator=lambda:alp.iter_records(raw,release=rel,repo=repo)
                    digest,etag,modified=fetch(url,raw,limit,contact,(etag,modified) if prior else ())
                if digest is None or digest==before:
                    if not prior:raise ValueError('not modified without existing dataset')
                    final='not-modified';detail='Sin cambios'
                else:
                    count=a.ingest(c,source,p,generator(),digest)
                    final='ok';detail=f'{count} referencias factuales'
    except urllib.error.HTTPError as err:
        final='paused' if err.code in (403,429) else 'not-found' if err.code==404 else 'error'
        detail='HTTP '+str(err.code)
    except (OSError,ValueError,KeyError,TypeError,sqlite3.Error) as err:
        final='error';detail=type(err).__name__
    finally:
        # Keep last valid snapshot and cursor. 403/429 remain paused until operator reviews.
        try:
            with a.db(path) as c:
                with c:c.execute('INSERT OR REPLACE INTO job VALUES(?,?,?,?,?,?,?)',(source,p,int(time.time()),final,detail,etag if final in ('ok','not-modified') else None,modified if final in ('ok','not-modified') else None))
        finally:release(source,state,final)
    print(source,p,final,detail,flush=True);return final
def tick(path):
    from fox_crawler import worker as w
    config=w.DEFAULT_CONFIG
    enabled,contact=w.config(config)
    active={'nvd':'nvd-cve' in enabled,'debian':any(x.startswith('debian-') for x in enabled),'alpine':any(x.startswith('alpine-') for x in enabled)}
    opts=partitions()
    with a.db(path) as c:
        a.at.backfill(c)
    # Different providers are independent. Shared reservation remains authoritative.
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        futures=[pool.submit(one,s,opts[s],Path(path),contact) for s in P if active[s]]
        for f in futures:f.result()
