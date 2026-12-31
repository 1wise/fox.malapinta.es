"""Anonymous public Red Hat Bugzilla factual cache. No comments, attachments, raw bodies or identity fields."""
from __future__ import annotations
from contextlib import contextmanager
from pathlib import Path
import argparse,datetime as dt,hashlib,json,os,re,sqlite3,time,urllib.error,urllib.request
from . import reference_cache as shared, tracker_ids as trackers

BUG=re.compile(r'BUGZILLA-REDHAT-[1-9][0-9]{0,11}\Z')
CVE=re.compile(r'CVE-[0-9]{4}-[0-9]{4,12}\Z')
ENDPOINT='https://bugzilla.redhat.com/jsonrpc.cgi'
POLICY='https://bugzilla.redhat.com/page.cgi?id=faq.html'
FIELDS=('id','groups','product','component','version','status','resolution','severity','priority','creation_time','last_change_time','is_open','alias','target_milestone')
TEXT_FIELDS=('product','component','version','status','resolution','severity','priority','target_milestone')
INTERVAL=660
REFRESH=7*86400
MAX_PENDING=1000
# No arbitrary free text, URL, email, personal name fields or model instructions.
TOKEN=re.compile(r'[A-Za-z0-9][A-Za-z0-9 ._+:/()-]{0,119}\Z')
ENUM=re.compile(r'[A-Za-z0-9_-]{1,40}\Z')
def checked(ref):
    trackers.provider(ref)
    return ref
def number(ref):return int(checked(ref).rsplit('-',1)[1])
def official(ref):return trackers.official(ref)
def stable(d):return json.dumps(d,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def utc(v):
    if not isinstance(v,str) or not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z',v):raise ValueError('timestamp')
    dt.datetime.strptime(v,'%Y-%m-%dT%H:%M:%SZ')
    return v
@contextmanager
def db(state,readonly=False):
    with shared.db(state,readonly) as c:
        if not readonly:
            c.executescript("""CREATE TABLE IF NOT EXISTS bugzilla(ref TEXT PRIMARY KEY,status TEXT NOT NULL,requested INTEGER NOT NULL,last INTEGER,attempted INTEGER NOT NULL DEFAULT 0,checkedAt INTEGER,record TEXT);
            CREATE TABLE IF NOT EXISTS bugzilla_provider(id INTEGER PRIMARY KEY CHECK(id=1),last INTEGER,paused INTEGER NOT NULL DEFAULT 0);
            INSERT OR IGNORE INTO bugzilla_provider(id,paused) VALUES(1,0);
            CREATE TABLE IF NOT EXISTS bugzilla_versions(ref TEXT NOT NULL,sha TEXT NOT NULL,record TEXT NOT NULL,firstSeen INTEGER NOT NULL,PRIMARY KEY(ref,sha));
            CREATE TABLE IF NOT EXISTS bugzilla_cves(cve TEXT NOT NULL,ref TEXT NOT NULL,PRIMARY KEY(cve,ref));
            CREATE INDEX IF NOT EXISTS bugzilla_cves_ref ON bugzilla_cves(ref);
            CREATE TABLE IF NOT EXISTS other_tracker_provider(id TEXT PRIMARY KEY,last INTEGER,paused INTEGER NOT NULL DEFAULT 0);
            INSERT OR IGNORE INTO other_tracker_provider(id,paused) VALUES('debian',0),('alpine',0);""")
        yield c
def request(state,ref,known,now=None):
    checked(ref);prefix=trackers.PREFIX[trackers.provider(ref)]+'%'
    if known is not True:raise ValueError('reference not in public index')
    now=int(time.time() if now is None else now)
    with db(state) as c:
        with c:
            c.execute('BEGIN IMMEDIATE')
            row=c.execute('SELECT status,checkedAt,last FROM bugzilla WHERE ref=?',(ref,)).fetchone()
            if row:
                if row['status'] in ('pending','running','transient','paused','review','unavailable','not-found','withdrawn'):return row['status']
                if row['checkedAt'] is not None and now-row['checkedAt']<REFRESH:return row['status']
            if c.execute("SELECT count(*) FROM bugzilla WHERE ref LIKE ? AND status IN ('pending','running','transient','paused')",(prefix,)).fetchone()[0]>=MAX_PENDING:raise ValueError('queue bound')
            # Only the pending queue is bounded. Verified historical snapshots remain on /srv.
            c.execute("""INSERT INTO bugzilla(ref,status,requested) VALUES(?,'pending',?)
                ON CONFLICT(ref) DO UPDATE SET status='pending',requested=excluded.requested,attempted=0""",(ref,now))
            return 'pending'
def fetch(ref):
    if not BUG.fullmatch(ref):raise ValueError('redhat reference')
    n=number(ref)
    payload=stable({'method':'Bug.get','params':[{'ids':[n],'include_fields':list(FIELDS)}],'id':1}).encode()
    req=urllib.request.Request(ENDPOINT,data=payload,method='POST',headers={'Content-Type':'application/json','Accept':'application/json','Accept-Encoding':'identity','User-Agent':'FOX-Documental/0.2 (+https://t42.pro/contacto/)'})
    op=urllib.request.build_opener(shared.NoRedirect(),urllib.request.ProxyHandler({}))
    try:
        with op.open(req,timeout=20) as r:
            if r.status!=200 or r.geturl()!=ENDPOINT or r.headers.get_content_type()!='application/json' or r.headers.get('Content-Encoding','identity').lower()!='identity':raise ValueError('unexpected response')
            raw=r.read(256*1024+1)
            if len(raw)>256*1024:raise ValueError('response too large')
            return 200,raw
    except urllib.error.HTTPError as e:return e.code,b''
class NotPublic(ValueError):pass
class NotFound(ValueError):pass
def project(ref,raw):
    if not BUG.fullmatch(ref):raise ValueError('redhat reference')
    n=number(ref)
    d=json.loads(raw)
    if type(d.get('id')) is not int or d['id']!=1:raise ValueError('RPC mismatch')
    err=d.get('error')
    if err:
        if isinstance(err,dict) and err.get('code')==102:raise NotPublic()
        if isinstance(err,dict) and err.get('code') in (100,101):raise NotFound()
        raise ValueError('RPC error')
    rows=d.get('result',{}).get('bugs')
    if not isinstance(rows,list) or len(rows)!=1 or not isinstance(rows[0],dict):raise ValueError('bug response')
    r=rows[0]
    if type(r.get('id')) is not int or r['id']!=n:raise ValueError('bug mismatch')
    if r.get('groups')!=[]:raise NotPublic()
    out={'id':n,'source':'redhat-bugzilla','reference':ref,'sourceUrl':official(ref),'rightsEvidence':POLICY,'rights':'Public structured data under Red Hat Bugzilla data reuse policy, not a CC licence','creationTime':utc(r.get('creation_time')),'lastChangeTime':utc(r.get('last_change_time'))}
    if out['creationTime']>out['lastChangeTime'] or type(r.get('is_open')) is not bool:raise ValueError('state')
    out['isOpen']=r['is_open']
    for key in TEXT_FIELDS:
        v=r.get(key)
        # These fields come from controlled Bugzilla taxonomy, not summary/comment/identity fields.
        # Redact anything outside the conservative representation.
        pat=ENUM if key in ('status','resolution','severity','priority') else TOKEN
        if isinstance(v,str) and (v in ('','---') or (pat.fullmatch(v) and '://' not in v)):out[key]=v
        elif key in ('status','product','component'):raise ValueError('required field')
    if not all(out.get(k) for k in ('status','product','component')):raise ValueError('empty required field')
    alias=r.get('alias',[])
    if not isinstance(alias,list):raise ValueError('alias')
    out['cves']=sorted({v.upper() for v in alias if isinstance(v,str) and CVE.fullmatch(v.upper())})
    return out
def purge(c,ref):
    c.execute('DELETE FROM bugzilla_versions WHERE ref=?',(ref,))
    c.execute('DELETE FROM bugzilla_cves WHERE ref=?',(ref,))
def adapter(provider):
    if provider=='redhat':return fetch,project,NotPublic,NotFound
    if provider=='debian':from . import debian_bts as a
    elif provider=='alpine':from . import alpine_issues as a
    else:raise ValueError('unknown tracker')
    return a.fetch,a.project,a.NotPublic,a.NotFound
def tick(state,now=None,fetcher=None,provider='redhat'):
    network,projection,notpublic,notfound=adapter(provider)
    fetcher=fetcher or network
    table,key=('bugzilla_provider',1) if provider=='redhat' else ('other_tracker_provider',provider)
    prefix=trackers.PREFIX[provider]+'%'
    now=int(time.time() if now is None else now)
    with db(state) as c:
        with c:
            c.execute('BEGIN IMMEDIATE')
            gate=c.execute(f'SELECT last,paused FROM {table} WHERE id=?',(key,)).fetchone()
            c.execute("UPDATE bugzilla SET status='review',record=NULL,checkedAt=NULL WHERE ref LIKE ? AND status='running' AND attempted>=3 AND last<=?",(prefix,now-3600))
            if gate['paused']:return 'paused'
            if gate['last'] is not None and now-gate['last']<INTERVAL:return 'wait'
            row=c.execute("""SELECT ref FROM bugzilla WHERE ref LIKE ? AND (status='pending' OR (status='transient' AND last<=? AND attempted<3)
                OR (status='running' AND last<=? AND attempted<3)) ORDER BY requested,ref LIMIT 1""",(prefix,now-21600,now-3600)).fetchone()
            if not row:return 'idle'
            ref=row['ref'];c.execute("UPDATE bugzilla SET status='running',attempted=attempted+1,last=? WHERE ref=?",(now,ref))
            c.execute(f'UPDATE {table} SET last=? WHERE id=?',(now,key))
        status='transient';record=None;pause=False
        try:
            http,raw=fetcher(ref)
            if http==200:record=projection(ref,raw);status='verified'
            elif http in (401,403,429):status='paused';pause=True
            elif http==404:status='not-found'
            elif http not in (408,500,502,503,504):status='unavailable'
        except notpublic:status='unavailable'
        except notfound:status='not-found'
        except (OSError,ValueError,TypeError,AttributeError,KeyError):pass
        with c:
            c.execute('BEGIN IMMEDIATE')
            # An operator withdrawal may occur while the network call is in progress.
            # The result can never resurrect such a withdrawn fiche.
            if c.execute('SELECT status FROM bugzilla WHERE ref=?',(ref,)).fetchone()[0]=='withdrawn':return 'withdrawn'
            if status=='transient' and c.execute('SELECT attempted FROM bugzilla WHERE ref=?',(ref,)).fetchone()[0]>=3:status='review'
            if status=='verified':
                s=stable(record);sha=hashlib.sha256(s.encode()).hexdigest()
                c.execute('UPDATE bugzilla SET status=?,record=?,checkedAt=?,last=? WHERE ref=?',(status,s,now,now,ref))
                c.execute('INSERT OR IGNORE INTO bugzilla_versions VALUES(?,?,?,?)',(ref,sha,s,now))
                c.execute('DELETE FROM bugzilla_cves WHERE ref=?',(ref,))
                c.executemany('INSERT INTO bugzilla_cves VALUES(?,?)',[(v,ref) for v in record['cves']])
            else:
                # Fail closed: never surface previously cached metadata after a new failed access check.
                c.execute('UPDATE bugzilla SET status=?,record=NULL,checkedAt=NULL,last=? WHERE ref=?',(status,now,ref))
                if status in ('not-found','unavailable','paused'):purge(c,ref)
            if pause:c.execute(f'UPDATE {table} SET paused=1 WHERE id=?',(key,))
        return status
def fresh(row,now):
    return row['status']=='verified' and row['checkedAt'] is not None and 0<=now-row['checkedAt']<REFRESH and row['record'] is not None
def get(state,ref,now=None):
    checked(ref);now=int(time.time() if now is None else now)
    try:
        with db(state,True) as c:
            r=c.execute('SELECT * FROM bugzilla WHERE ref=?',(ref,)).fetchone()
            if not r:return None
            ok=fresh(r,now)
            record=json.loads(r['record']) if ok else None
            # Unsettled source rights retain facts in the local private cache only.
            review=bool(record and (record.get('reviewRequired') or record.get('publishable') is False))
            return {'reference':ref,'status':('rights-review' if review else 'stale' if r['status']=='verified' and not ok else r['status']),'checkedAt':r['checkedAt'],'source':official(ref),'rightsEvidence':trackers.POLICY[trackers.provider(ref)],'record':record if not review else None,'historicalVersions':c.execute('SELECT count(*) FROM bugzilla_versions WHERE ref=?',(ref,)).fetchone()[0] if ok and not review else None}
    except (OSError,sqlite3.Error,ValueError,TypeError):return None
def records(state,now=None):
    if state is None:return []
    now=int(time.time() if now is None else now)
    try:
        with db(state,True) as c:
            return [json.loads(r['record'])|{'checkedAt':r['checkedAt']} for r in c.execute("SELECT status,record,checkedAt FROM bugzilla WHERE status='verified' AND checkedAt>? AND checkedAt<=? ORDER BY ref",(now-REFRESH,now)) if fresh(r,now) and not json.loads(r['record']).get('reviewRequired') and json.loads(r['record']).get('publishable') is not False]
    except (OSError,sqlite3.Error,ValueError,TypeError):return []
def linked(state,cve,now=None):
    if not CVE.fullmatch(cve):return []
    now=int(time.time() if now is None else now)
    try:
        with db(state,True) as c:
            return [r['ref'] for r in c.execute("""SELECT b.ref,b.status,b.record,b.checkedAt FROM bugzilla_cves a JOIN bugzilla b USING(ref)
                WHERE a.cve=? AND b.status='verified' AND b.checkedAt>? AND b.checkedAt<=? ORDER BY b.ref""",(cve,now-REFRESH,now)) if fresh(r,now) and not json.loads(r['record']).get('reviewRequired') and json.loads(r['record']).get('publishable') is not False]
    except (OSError,sqlite3.Error,ValueError,TypeError):return []
def withdraw(state,ref):
    checked(ref)
    with db(state) as c:
        with c:
            c.execute('BEGIN IMMEDIATE')
            c.execute("""INSERT INTO bugzilla(ref,status,requested) VALUES(?,'withdrawn',?)
                ON CONFLICT(ref) DO UPDATE SET status='withdrawn',record=NULL,checkedAt=NULL""",(ref,int(time.time())))
            purge(c,ref)
def main():
    p=argparse.ArgumentParser();p.add_argument('--state',type=Path,default=Path(os.environ.get('FOX_STATE','/var/lib/fox-ask-jeeves')));p.add_argument('command',choices=('tick','tick-all','resume','withdraw','inspect','enqueue-local'));p.add_argument('ref',nargs='?');a=p.parse_args()
    if a.command=='withdraw':
        if not a.ref:p.error('withdraw requires a namespaced reference')
        withdraw(a.state,a.ref);print('Ficha retirada y futuras solicitudes bloqueadas')
    elif a.command=='enqueue-local':
        if not a.ref or trackers.provider(a.ref) not in ('debian','alpine'):p.error('Debian/Alpine reference required')
        # Trusted local operator supplies an official, already reviewed ticket identifier.
        # Never available through public HTTP; result remains private pending rights review.
        print(request(a.state,a.ref,True))
    elif a.command=='inspect':
        if not a.ref:p.error('inspect requires a namespaced reference')
        checked(a.ref)
        with db(a.state,True) as c:
            row=c.execute('SELECT * FROM bugzilla WHERE ref=?',(a.ref,)).fetchone()
            if not row or not fresh(row,int(time.time())):p.error('no fresh local record')
            print(json.dumps(json.loads(row['record']),ensure_ascii=False,indent=2))
    elif a.command=='resume':
        provider=a.ref or 'redhat'
        if provider not in trackers.PREFIX:p.error('unknown provider')
        with db(a.state) as c:
            with c:
                if provider=='redhat':c.execute('UPDATE bugzilla_provider SET paused=0 WHERE id=1')
                else:c.execute('UPDATE other_tracker_provider SET paused=0 WHERE id=?',(provider,))
                c.execute("UPDATE bugzilla SET status='pending',attempted=0 WHERE status='paused' AND ref LIKE ?",(trackers.PREFIX[provider]+'%',))
        print('resume autorizado por operador:',provider)
    elif a.command=='tick-all':
        from concurrent.futures import ThreadPoolExecutor
        # Initialise tables first; no concurrent migrations. One independent request per provider.
        with db(a.state):pass
        with ThreadPoolExecutor(max_workers=3) as pool:
            for provider,result in zip(trackers.PREFIX,pool.map(lambda pr:tick(a.state,provider=pr),trackers.PREFIX)):
                print('Tracker documentary queue:',provider,result,flush=True)
    else:print('Bugzilla documentary queue:',tick(a.state),flush=True)
if __name__=='__main__':main()
