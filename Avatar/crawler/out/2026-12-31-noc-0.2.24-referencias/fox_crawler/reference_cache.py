"""Bounded demand queue for known CWE identifiers. Official fixed endpoint only."""
from pathlib import Path
from contextlib import contextmanager
import argparse,json,os,re,sqlite3,time,urllib.request,urllib.error
CWE=re.compile(r'CWE-[1-9][0-9]{0,5}\Z')
MAX_PENDING=1000
INTERVAL=660
NOTICE='CWE™ · Copyright © 2006–2026, The MITRE Corporation. Título de referencia; términos originales aplicables (no CC).'
def checked(ref):
    if not isinstance(ref,str) or not CWE.fullmatch(ref):raise ValueError('CWE')
    return ref
@contextmanager
def db(state,readonly=False):
    p=Path(state)/'reference-cache.sqlite'
    if readonly:c=sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True,timeout=4)
    else:
        c=sqlite3.connect(p,timeout=10);os.chmod(p,0o600)
        c.execute('PRAGMA journal_mode=WAL')
        c.executescript("""CREATE TABLE IF NOT EXISTS cwe(ref TEXT PRIMARY KEY,status TEXT NOT NULL,requested INTEGER NOT NULL,last INTEGER,attempted INTEGER NOT NULL DEFAULT 0,name TEXT,abstraction TEXT,sourceStatus TEXT);
        CREATE TABLE IF NOT EXISTS provider(id INTEGER PRIMARY KEY CHECK(id=1),last INTEGER,paused INTEGER NOT NULL DEFAULT 0);
        INSERT OR IGNORE INTO provider(id,paused) VALUES(1,0);""")
    c.row_factory=sqlite3.Row
    try:yield c
    finally:c.close()
def get(state,ref):
    checked(ref)
    try:
        with db(state,True) as c:
            row=c.execute('SELECT ref,status,name,abstraction,sourceStatus,last FROM cwe WHERE ref=?',(ref,)).fetchone()
            if row:return dict(row,notice=NOTICE,source='https://cwe.mitre.org/data/definitions/'+ref[4:]+'.html')
    except (OSError,sqlite3.Error):pass
    return None
def request(state,ref,known,now=None):
    checked(ref)
    if known is not True:raise ValueError('reference not in public index')
    now=int(time.time() if now is None else now)
    with db(state) as c:
        with c:
            c.execute('BEGIN IMMEDIATE')
            row=c.execute('SELECT status FROM cwe WHERE ref=?',(ref,)).fetchone()
            if row:return row[0]
            if c.execute("SELECT count(*) FROM cwe").fetchone()[0]>=MAX_PENDING:raise ValueError('queue bound')
            c.execute("INSERT INTO cwe(ref,status,requested) VALUES(?,'pending',?)",(ref,now))
            return 'pending'
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a,**kw):raise ValueError('redirect')
def fetch(ref):
    checked(ref)
    url='https://cwe-api.mitre.org/api/v1/cwe/weakness/'+ref[4:]
    req=urllib.request.Request(url,headers={'Accept':'application/json','Accept-Encoding':'identity','User-Agent':'FOX-Documental/0.2 (+https://fox.ask-jeeves.pro/contacto.html)'})
    op=urllib.request.build_opener(NoRedirect(),urllib.request.ProxyHandler({}))
    try:
        with op.open(req,timeout=20) as r:
            if r.status!=200 or r.geturl()!=url or r.headers.get_content_type()!='application/json' or r.headers.get('Content-Encoding','identity').lower()!='identity':raise ValueError('unexpected response')
            b=r.read(2*1024*1024+1)
            if len(b)>2*1024*1024:raise ValueError('response too large')
            return r.status,b
    except urllib.error.HTTPError as e:return e.code,b''
def project(ref,raw):
    checked(ref);d=json.loads(raw);rows=d.get('Weaknesses')
    if not isinstance(rows,list) or len(rows)!=1:raise ValueError('CWE response')
    r=rows[0]
    if str(r.get('ID'))!=ref[4:]:raise ValueError('CWE mismatch')
    name=r.get('Name');abstraction=r.get('Abstraction');status=r.get('Status')
    if not isinstance(name,str) or not 0<len(name)<=240 or any(ord(x)<32 for x in name):raise ValueError('name')
    if abstraction not in ('Pillar','Class','Base','Variant','Compound') or status not in ('Draft','Incomplete','Stable','Deprecated','Obsolete'):raise ValueError('metadata')
    # Never retain prose, demonstrative examples, exploit data, references, or raw response.
    return name,abstraction,status
def tick(state,now=None,fetcher=fetch):
    now=int(time.time() if now is None else now)
    with db(state) as c:
        with c:
            c.execute('BEGIN IMMEDIATE')
            gate=c.execute('SELECT last,paused FROM provider WHERE id=1').fetchone()
            if gate['paused']:return 'paused'
            if gate['last'] is not None and now-gate['last']<INTERVAL:return 'wait'
            r=c.execute("""SELECT ref FROM cwe WHERE status='pending' OR (status='transient' AND last<=? AND attempted<3) OR (status='running' AND last<=? AND attempted<3) ORDER BY requested,ref LIMIT 1""",(now-21600,now-3600)).fetchone()
            if not r:return 'idle'
            ref=r['ref'];c.execute("UPDATE cwe SET status='running',attempted=attempted+1,last=? WHERE ref=?",(now,ref));c.execute('UPDATE provider SET last=? WHERE id=1',(now,))
        status='transient';meta=(None,None,None);paused=0
        try:
            http,raw=fetcher(ref)
            if http==200:meta=project(ref,raw);status='verified'
            elif http in (403,429):status='paused';paused=1
            elif http==404:status='not-found'
            elif http not in (408,500,502,503,504):status='unavailable'
        except (OSError,ValueError,TypeError,AttributeError):pass
        with c:
            if status=='transient' and c.execute('SELECT attempted FROM cwe WHERE ref=?',(ref,)).fetchone()[0]>=3:status='review'
            c.execute('UPDATE cwe SET status=?,name=?,abstraction=?,sourceStatus=?,last=? WHERE ref=?',(status,*meta,now,ref))
            if paused:c.execute('UPDATE provider SET paused=1 WHERE id=1')
        return status
def main():
    p=argparse.ArgumentParser();p.add_argument('--state',type=Path,default=Path(os.environ.get('FOX_STATE','/var/lib/fox-ask-jeeves')));p.add_argument('command',choices=('tick','resume'));a=p.parse_args()
    if a.command=='resume':
        with db(a.state) as c:
            with c:c.execute('UPDATE provider SET paused=0 WHERE id=1');c.execute("UPDATE cwe SET status='pending' WHERE status='paused'")
        print('resume autorizado por operador')
    else:print('CWE documentary queue:',tick(a.state),flush=True)
if __name__=='__main__':main()
