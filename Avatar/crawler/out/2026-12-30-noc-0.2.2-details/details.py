"""Bounded enrichment of previously collected CERT-FR advisory references.
Official API: https://cert.cyber.gouv.fr/openapi (no arbitrary URL input).
"""
from __future__ import annotations
import hashlib,ipaddress,json,re,socket,time
from http.client import HTTPException
from . import worker as w
from .observatory import canonical_key
HOST='www.cert.cyber.gouv.fr'
API_EVIDENCE='https://cert.cyber.gouv.fr/openapi'
SOURCE='fr-cert-avis'
INTERVAL=1800
RETRY=86400
REFRESH=7*86400
REF=re.compile(r'^CERTFR-20[2-9][0-9]-AVI-[0-9]{3,4}$')
def reference(url):
    key=canonical_key(url)
    if not key or not key.startswith('/avis/'):return None
    r=key.split('/')[-1]
    return r if REF.fullmatch(r) else None
def schema(db):
    db.executescript("""
    CREATE TABLE IF NOT EXISTS detail_attempts(
      id INTEGER PRIMARY KEY, reference TEXT NOT NULL, at INTEGER NOT NULL, outcome TEXT NOT NULL, http INTEGER);
    CREATE TABLE IF NOT EXISTS advisory_details(
      reference TEXT PRIMARY KEY, metadata_hash TEXT NOT NULL, raw BLOB NOT NULL,
      raw_sha256 TEXT NOT NULL, checked_at INTEGER NOT NULL, fetched_at INTEGER NOT NULL,
      etag TEXT, last_modified TEXT);
    """)
    db.commit()
def safe_header(v):
    return v if isinstance(v,str) and 0<len(v)<=512 and not any(ord(c)<32 or ord(c)>126 for c in v) else None
def fetch(ref,contact,etag,last_modified):
    if not REF.fullmatch(ref):raise ValueError('Invalid advisory reference')
    addrs=sorted({x[4][0] for x in socket.getaddrinfo(HOST,443,type=socket.SOCK_STREAM)})
    if not addrs or any(not ipaddress.ip_address(x).is_global for x in addrs):raise ValueError('Non-public resolution')
    conn=w.PinnedHTTPS(HOST,addrs[0])
    headers={'User-Agent':f'FoxMalapinta-Documental/0.2 (+{contact})','Accept':'application/json','Accept-Encoding':'identity'}
    for name,val in [('If-None-Match',etag),('If-Modified-Since',last_modified)]:
        if safe_header(val):headers[name]=val
    try:
        conn.request('GET','/avis/'+ref+'/json/',headers=headers)
        r=conn.getresponse()
        if r.status!=200:return r.status,{},b''
        if r.getheader('Content-Encoding','identity').lower()!='identity':raise ValueError('Unexpected encoding')
        if r.getheader('Content-Type','').split(';')[0].lower().strip()!='application/json':raise ValueError('Unexpected MIME')
        length=r.getheader('Content-Length')
        if length is not None and int(length)>w.MAX_BYTES:raise ValueError('Oversize')
        body=bytearray();deadline=time.monotonic()+w.TIMEOUT
        while time.monotonic()<deadline:
            b=r.read1(min(65536,w.MAX_BYTES+1-len(body)))
            if not b:break
            body.extend(b)
            if len(body)>w.MAX_BYTES:raise ValueError('Oversize')
        else:raise TimeoutError('Deadline')
        return r.status,{'etag':safe_header(r.getheader('ETag')),'last_modified':safe_header(r.getheader('Last-Modified'))},bytes(body)
    finally:conn.close()
def validate(raw,ref):
    if len(raw)>w.MAX_BYTES:raise ValueError('Oversize')
    d=json.loads(raw)
    if not isinstance(d,dict) or d.get('reference')!=ref or not isinstance(d.get('title'),str) or not d['title']:raise ValueError('Mismatched advisory')
    # Do not assume new optional fields are content of the same type.
    return d
def clean(v,limit=1500):
    if not isinstance(v,str):return None
    return ''.join(c for c in v if c in '\n\t' or ord(c)>=32)[:limit].strip() or None
def dicts(d,key,maxn=80):
    v=d.get(key)
    return [x for x in v[:maxn] if isinstance(x,dict)] if isinstance(v,list) else []
def projected(row):
    raw=row['raw'];ref=row['reference']
    if hashlib.sha256(raw).hexdigest()!=row['raw_sha256']:return None
    try:d=validate(raw,ref)
    except (ValueError,TypeError,UnicodeError,RecursionError):return None
    # Original JSON is private; no new terms or third-party content inferred.
    notice=' '.join(str(d.get(k,'')) for k in ('licence','license','tlp','summary','content'))
    if re.search(r'\bTLP\s*:\s*(AMBER|RED|GREEN)\b',notice,re.I):return None
    if any(d.get(k) and not re.search(r'licence ouverte|open licen[cs]e|etalab|LO-2\.0',str(d[k]),re.I) for k in ('licence','license')):return None
    affected=[]
    for x in dicts(d,'affected_systems',80):
        p=x.get('product') if isinstance(x.get('product'),dict) else {}
        vendor=p.get('vendor') if isinstance(p.get('vendor'),dict) else {}
        affected.append({'product':clean(p.get('name'),160),'vendor':clean(vendor.get('name'),160),'description':clean(x.get('description'),500)})
    cves=sorted({x['name'] for x in dicts(d,'cves',200) if isinstance(x.get('name'),str) and re.fullmatch(r'CVE-\d{4}-\d{4,}',x['name'])})
    refs=[{'title':clean(x.get('title'),250),'published':clean(x.get('published_at'),40),'url':clean(x.get('url'),600)} for x in dicts(d,'vendor_advisories',40)]
    links=[{'title':clean(x.get('title'),250),'url':clean(x.get('url'),600)} for x in dicts(d,'links',40)]
    return {'reference':ref,'apiUrl':'https://'+HOST+'/avis/'+ref+'/json/','apiEvidence':API_EVIDENCE,'originalSha256':row['raw_sha256'],'retrievedAt':w.utc(row['fetched_at']),'checkedAt':w.utc(row['checked_at']),'summary':clean(d.get('summary'),2000),'affectedGeneral':clean(d.get('affected_systems_content'),1500),'affected':affected,'cves':cves,'risks':[clean(x.get('description'),500) for x in dicts(d,'risks',40) if clean(x.get('description'),500)],'revisions':[{'date':clean(x.get('revision_date'),80),'description':clean(x.get('description'),400)} for x in dicts(d,'revisions',40)],'vendorAdvisories':refs,'references':links,'fullDocument':'original_json_private; public_defensive_projection; see source for complete contents'}
def tick(db,enabled,contact,state,reg_hash,withheld=(),now=None,fetcher=fetch):
    now=int(time.time() if now is None else now)
    if SOURCE not in enabled:return 'detail-disabled'
    schema(db)
    db.execute('BEGIN IMMEDIATE')
    sr=db.execute('SELECT suspended FROM sources WHERE id=?',(SOURCE,)).fetchone()
    if not sr or sr['suspended']:db.commit();return 'detail-suspended'
    last=db.execute('SELECT max(at) FROM detail_attempts').fetchone()[0]
    rss=db.execute('SELECT max(at) FROM attempts').fetchone()[0]
    if (last is not None and now-last<INTERVAL) or (rss is not None and now-rss<300):
        db.commit();return 'detail-wait'
    withheld_keys={canonical_key(u) for u in withheld}
    candidates=[];seen=set()
    for p in db.execute('SELECT * FROM proposals WHERE source_id=? ORDER BY observed DESC,rowid DESC',(SOURCE,)):
        ref=reference(p['url'])
        if not ref or ref in seen or canonical_key(p['url']) in withheld_keys or p['review']=='withheld':continue
        # An unverified or corrupted proposal cannot create a network destination.
        try:
            v=json.loads(p['reference'])
            if w.digest(w.stable_json(v).encode())!=p['metadata_hash'] or v.get('url')!=p['url'] or v.get('feed')!=w.PILOTS[SOURCE].channel:continue
        except (ValueError,TypeError):continue
        seen.add(ref)
        old=db.execute('SELECT * FROM advisory_details WHERE reference=?',(ref,)).fetchone()
        attempt=db.execute('SELECT max(at) FROM detail_attempts WHERE reference=?',(ref,)).fetchone()[0]
        if attempt is not None and now-attempt<RETRY:continue
        if old and old['metadata_hash']==p['metadata_hash'] and now-old['checked_at']<REFRESH:continue
        candidates.append((bool(old),-int(ref.split('-')[-1]),ref,p['metadata_hash'],old))
    if not candidates:db.commit();return 'detail-idle'
    _,_,ref,mhash,old=min(candidates,key=lambda x:x[:3])
    aid=db.execute("INSERT INTO detail_attempts(reference,at,outcome) VALUES(?,?,'reserved')",(ref,now)).lastrowid
    db.commit()
    http=None;outcome='error'
    try:
        http,h,raw=fetcher(ref,contact,old['etag'] if old else None,old['last_modified'] if old else None)
        if http in (403,429):
            db.execute("UPDATE sources SET suspended=1,status='suspended',detail=? WHERE id=?",(str(http),SOURCE))
            outcome='suspended'
        elif http==304 and old:
            db.execute('UPDATE advisory_details SET checked_at=?,metadata_hash=? WHERE reference=?',(now,mhash,ref));outcome='not-modified'
        elif http==200:
            validate(raw,ref)
            db.execute('INSERT OR REPLACE INTO advisory_details(reference,metadata_hash,raw,raw_sha256,checked_at,fetched_at,etag,last_modified) VALUES(?,?,?,?,?,?,?,?)',(ref,mhash,raw,hashlib.sha256(raw).hexdigest(),now,now,h.get('etag'),h.get('last_modified')))
            outcome='ok'
        else:outcome='http-error'
    except (OSError,ValueError,TypeError,RecursionError,HTTPException):db.rollback();outcome='error'
    db.execute('UPDATE detail_attempts SET outcome=?,http=? WHERE id=?',(outcome,http,aid));db.commit()
    w.snapshot(db,enabled,reg_hash,state,withheld)
    return 'detail-'+outcome
