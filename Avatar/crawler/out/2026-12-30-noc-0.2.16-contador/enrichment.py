"""Independent provider enrichment. Fixed official API/RSS endpoints, private originals, public factual projections."""
from __future__ import annotations
from concurrent.futures import ThreadPoolExecutor
import json, time, re, urllib.parse, socket, ipaddress, http.client, sqlite3, xml.etree.ElementTree as ET
from contextlib import closing
from pathlib import Path
from . import worker as w
NVD='nvd-cve'
INTEL='intel-security'
DEBIAN={'debian-dsa':'https://www.debian.org/security/dsa-long','debian-dla':'https://www.debian.org/lts/security/dla-long'}
NVD_BATCH=50
RETRY=w.DAY
def schema(db):
 db.executescript("""
 CREATE TABLE IF NOT EXISTS structured_details(kind TEXT NOT NULL,ref TEXT NOT NULL,raw BLOB NOT NULL,raw_hash TEXT NOT NULL,projection TEXT NOT NULL,projection_hash TEXT NOT NULL,fetched INTEGER NOT NULL,PRIMARY KEY(kind,ref));
 CREATE TABLE IF NOT EXISTS structured_attempts(id INTEGER PRIMARY KEY,provider TEXT NOT NULL,kind TEXT NOT NULL,target TEXT NOT NULL,at INTEGER NOT NULL,outcome TEXT NOT NULL,http INTEGER);
 CREATE TABLE IF NOT EXISTS structured_members(attempt_id INTEGER NOT NULL,kind TEXT NOT NULL,ref TEXT NOT NULL,PRIMARY KEY(attempt_id,kind,ref));
 CREATE INDEX IF NOT EXISTS structured_members_ref ON structured_members(kind,ref);
 """)
 db.commit()
def save(db,kind,ref,raw,projection,now):
 body=w.stable_json(projection)
 db.execute('INSERT OR REPLACE INTO structured_details VALUES(?,?,?,?,?,?,?)',(kind,ref,raw,w.digest(raw),body,w.digest(body.encode()),now))
def projected(db,kind,ref):
 r=db.execute('SELECT projection,projection_hash,raw_hash,fetched FROM structured_details WHERE kind=? AND ref=?',(kind,ref)).fetchone()
 if not r or w.digest(r['projection'].encode())!=r['projection_hash']:return None
 p=json.loads(r['projection']);return dict(p,structuredSha256=r['raw_hash'],structuredCapturedAt=w.utc(r['fetched']))
def ingest_nvd(db,raw,now):
 """Reuse every received official record; store canonical complete API object privately."""
 data=json.loads(raw);rows=data.get('vulnerabilities',[])
 for wrapper in rows:
  if not isinstance(wrapper,dict) or not isinstance(wrapper.get('cve'),dict):continue
  c=wrapper['cve'];ref=c.get('id')
  if not isinstance(ref,str) or not w.CVE_RE.fullmatch(ref):continue
  try:
   [record],_,_,_=w.nvd_page(w.stable_json({'startIndex':0,'totalResults':1,'resultsPerPage':1,'vulnerabilities':[wrapper]}).encode(),w.PILOTS[NVD],0)
  except (ValueError,TypeError,KeyError):continue
  old=db.execute('SELECT projection FROM structured_details WHERE kind=? AND ref=?',('nvd',ref)).fetchone()
  if old and json.loads(old['projection']).get('lastModified','')>record['nvdMetadata']['lastModified']:continue
  save(db,'nvd',ref,w.stable_json(wrapper).encode(),record['nvdMetadata'],now)
def fetch(url,contact,kind):
 u=urllib.parse.urlsplit(url)
 if u.scheme!='https' or u.username or u.password or u.port is not None or u.fragment:raise ValueError('URL')
 if kind=='nvd':
  if u.hostname!='services.nvd.nist.gov' or u.path!='/rest/json/cves/2.0':raise ValueError('NVD host')
  q=urllib.parse.parse_qs(u.query,strict_parsing=True)
  if set(q)!={'cveIds'} or len(q['cveIds'])!=1:raise ValueError('NVD params')
  ids=q['cveIds'][0].split(',')
  if not 0<len(ids)<=NVD_BATCH or len(ids)!=len(set(ids)) or not all(w.CVE_RE.fullmatch(x) for x in ids):raise ValueError('NVD IDs')
 elif kind=='intel':
  if u.hostname!='raw.githubusercontent.com' or u.query or not re.fullmatch(r'/intel/security-center/main/advisories/INTEL-SA-[0-9]{5}\.JSON',u.path,re.I):raise ValueError('Intel path')
 elif kind=='debian':
  if url not in DEBIAN.values():raise ValueError('Debian channel')
 else:raise ValueError('Unknown kind')
 addrs=sorted({x[4][0] for x in socket.getaddrinfo(u.hostname,443,type=socket.SOCK_STREAM)})
 if not addrs or any(not ipaddress.ip_address(x).is_global for x in addrs):raise ValueError('Nonpublic DNS')
 c=w.PinnedHTTPS(u.hostname,addrs[0]);limit=4*1024*1024 if kind=='nvd' else w.MAX_BYTES
 try:
  c.request('GET',u.path+('?' + u.query if u.query else ''),headers={'User-Agent':'FoxMalapinta-Documental/0.3 (+'+contact+')','Accept':'application/rss+xml, application/rdf+xml, application/xml, text/xml, text/plain;q=0.8' if kind=='debian' else 'application/json, text/plain','Accept-Encoding':'identity'})
  r=c.getresponse()
  if r.status!=200:return r.status,b''
  if r.getheader('Content-Encoding','identity').lower()!='identity':raise ValueError('encoding')
  mime=r.getheader('Content-Type','').split(';')[0].lower().strip()
  if mime not in (('application/rdf+xml','application/xml','text/xml','application/rss+xml','text/plain') if kind=='debian' else ('application/json','text/plain')):raise ValueError('MIME')
  length=r.getheader('Content-Length')
  if length is not None and int(length)>limit:raise ValueError('Too large')
  body=bytearray();deadline=time.monotonic()+w.TIMEOUT
  while time.monotonic()<deadline:
   b=r.read1(min(65536,limit+1-len(body)))
   if not b:break
   body.extend(b)
   if len(body)>limit:raise ValueError('Too large')
  else:raise TimeoutError('Deadline')
  return 200,bytes(body)
 finally:c.close()
def eligible(db,enabled,withheld):
 from .observatory import allowed_record,canonical_key
 denied={canonical_key(x) for x in withheld}
 current={x[0] for x in db.execute('SELECT proposal_id FROM catalog_current')}
 seen=set()
 for row in db.execute('SELECT * FROM proposals ORDER BY observed DESC,rowid DESC'):
  sid=row['source_id'];url=row['url'];key=(sid,url)
  if sid not in enabled or key in seen or canonical_key(url) in denied or row['review'] in ('withheld','source-removed'):continue
  if not allowed_record(sid,url) or (w.PILOTS[sid].format in w.CATALOG_FORMATS and row['id'] not in current):continue
  try:
   v=json.loads(row['reference'])
   if w.digest(w.stable_json(v).encode())!=row['metadata_hash'] or v['url']!=url or v['feed']!=w.PILOTS[sid].channel:continue
  except (KeyError,TypeError,ValueError):continue
  seen.add(key);yield row,v
def recently(db,kind,ref,now):
 r=db.execute('SELECT a.at,a.kind,a.http FROM structured_members m JOIN structured_attempts a ON a.id=m.attempt_id WHERE m.kind=? AND m.ref=? ORDER BY a.at DESC,a.id DESC LIMIT 1',(kind,ref)).fetchone()
 if not r:return False
 # A single ordinary provider-paced retry of the old 406 negotiation; new 406s keep the daily retry.
 delay=w.PROVIDER_INTERVAL if kind=='debian' and r['kind']=='debian' and r['http']==406 else RETRY
 return now-r['at']<delay
def intel_projection(raw,ref):
 data=json.loads(raw);doc=data.get('document') if isinstance(data,dict) else None
 if not isinstance(doc,dict) or doc.get('csaf_version')!='2.0' or not isinstance(doc.get('tracking'),dict) or doc['tracking'].get('id')!=ref:raise ValueError('CSAF identity')
 tlp=doc.get('distribution',{}).get('tlp',{}).get('label') if isinstance(doc.get('distribution',{}),dict) else None
 if tlp not in ('WHITE','CLEAR',None):raise ValueError('Nonpublic TLP')
 cves=sorted({v['cve'] for v in data.get('vulnerabilities',[]) if isinstance(v,dict) and isinstance(v.get('cve'),str) and w.CVE_RE.fullmatch(v['cve'])})
 track=doc['tracking']
 # Exact factual IDs and dates only; Intel BY-ND original is not republished/adapted.
 return {'reference':ref,'title':doc.get('title') if isinstance(doc.get('title'),str) and len(doc['title'])<=300 else None,'cves':cves,'initialRelease':track.get('initial_release_date'),'currentRelease':track.get('current_release_date'),'revision':track.get('version'),'scope':'Original CSAF privado; CC BY-ND 4.0. Identificadores y fechas únicamente.'}
def debian_records(raw,sid,known):
 from . import documents
 text=raw.decode('utf-8-sig','strict')
 if '<!DOCTYPE' in text.upper() or '<!ENTITY' in text.upper():raise ValueError('RDF DTD')
 root=ET.fromstring(text);ns='{http://purl.org/rss/1.0/}'
 if root.tag!='{http://www.w3.org/1999/02/22-rdf-syntax-ns#}RDF':raise ValueError('RDF root')
 kind=w.PILOTS[sid].keyword
 for item in root.findall(ns+'item'):
  title=item.findtext(ns+'title') or '';m=re.match(r'('+kind+r'-[0-9]{1,7}-[0-9]{1,3})\s',title)
  if not m or m[1] not in known:continue
  fragment=item.findtext(ns+'description') or item.findtext('{http://purl.org/rss/1.0/modules/content/}encoded') or ''
  if not fragment:continue
  text=documents.extract(fragment)
  if len(text)<30:continue
  cves=sorted(set(re.findall(r'\bCVE-[0-9]{4}-[0-9]{4,10}\b',text)))
  yield m[1],fragment.encode(),{'reference':m[1],'cves':cves,'wordCount':len(text.split()),'scope':'Texto editorial del RSS largo privado; publicación de identificadores factuales.'}
def group_job(db,ids,enabled,contact,state,reg_hash,withheld,now=None,fetcher=fetch):
 """Reserve one job in an eligible provider. No global budget or count of records."""
 from . import documents,details
 now=int(time.time() if now is None else now);sid=ids[0];provider=w.provider_key(sid)
 db.execute('BEGIN IMMEDIATE')
 if w.provider_gate(db,sid,now)!='ready':db.commit();return 'wait'
 kind=None;target=None;members=[];known={}
 if provider=='services.nvd.nist.gov' and NVD in enabled:
  seen=set()
  # Enrich actual already-listed CVE records, independent of their source and without duplicate CVE queries.
  for row,v in eligible(db,enabled,withheld):
   src=row['source_id']
   if src not in (NVD,'us-cisa',*w.NVD_VENDORS):continue
   ref=row['url'].rsplit('/',1)[-1] if src!='us-cisa' else row['url'][len(w.CISA_BASE):]
   if not w.CVE_RE.fullmatch(ref) or ref in seen:continue
   seen.add(ref)
   if db.execute('SELECT 1 FROM structured_details WHERE kind=? AND ref=?',('nvd',ref)).fetchone() or recently(db,'nvd',ref,now):continue
   # New general records already contain the structured public fields, but raw received after this update is stored anyway.
   if src==NVD and 'products' in v.get('nvdMetadata',{}) and 'cwes' in v.get('nvdMetadata',{}):continue
   members.append(ref)
   if len(members)==NVD_BATCH:break
  if members:
   kind='nvd';target=w.PILOTS[NVD].channel+'?'+urllib.parse.urlencode({'cveIds':','.join(members)})
 elif provider=='github.com' and INTEL in enabled:
  for row,v in eligible(db,[INTEL],withheld):
   name=row['url'].rsplit('/',1)[-1];ref=name[:-5].upper()
   if db.execute('SELECT 1 FROM structured_details WHERE kind=? AND ref=?',('intel',ref)).fetchone() or recently(db,'intel',ref,now):continue
   kind='intel';target='https://raw.githubusercontent.com/intel/security-center/main/advisories/'+name;members=[ref];break
 elif provider=='www.debian.org':
  for src in ids:
   if src not in DEBIAN:continue
   for row,v in eligible(db,[src],withheld):
    ref=row['url'].rsplit('/',1)[-1]
    if not db.execute('SELECT 1 FROM structured_details WHERE kind=? AND ref=?',('debian',ref)).fetchone() and not recently(db,'debian',ref,now):known[ref]=row['metadata_hash']
   if known:kind='debian';target=DEBIAN[src];members=sorted(known);sid=src;break
 if kind:
  aid=db.execute("INSERT INTO structured_attempts(provider,kind,target,at,outcome) VALUES(?,?,?,?,'reserved')",(provider,'debian-rss-v2' if kind=='debian' else kind,target,now)).lastrowid
  db.executemany('INSERT INTO structured_members VALUES(?,?,?)',[(aid,kind,ref) for ref in members]);db.commit()
  http=None;outcome='error'
  try:
   http,raw=fetcher(target,contact,kind)
   if http in (403,429):
    db.execute("UPDATE sources SET suspended=1,status='suspended',detail=? WHERE id=?",(str(http),sid));outcome='suspended'
   elif http==200:
    if kind=='nvd':
     j=json.loads(raw);found={x.get('cve',{}).get('id') for x in j.get('vulnerabilities',[]) if isinstance(x,dict)}
     if not found or not found<=set(members):raise ValueError('Unexpected CVE result')
     ingest_nvd(db,raw,now)
    elif kind=='intel':save(db,kind,members[0],raw,intel_projection(raw,members[0]),now)
    else:
     for ref,fragment,projection in debian_records(raw,sid,known):save(db,kind,ref,fragment,projection,now)
    outcome='ok'
   else:outcome='http-error'
  except (OSError,ValueError,TypeError,KeyError,http.client.HTTPException,ET.ParseError):db.rollback();outcome='error'
  db.execute('UPDATE structured_attempts SET outcome=?,http=? WHERE id=?',(outcome,http,aid));db.commit()
  return kind+'-'+outcome
 db.commit()
 if 'fr-cert-avis' in ids:
  result=details.tick(db,ids,contact,state,reg_hash,withheld,now=now,publish=False)
  if result not in ('detail-idle','detail-disabled','detail-wait'):return result
 documents.poll(db,ids,contact,state,reg_hash,withheld,now=now,publish=False)
 return 'document-checked'
def run(db,enabled,contact,state,reg_hash,withheld=(),prefer=False):
 """Distinct providers in parallel. SQLite transactional reservation ensures provider pacing; publish exactly once."""
 groups={}
 for sid in enabled:groups.setdefault(w.provider_key(sid),[]).append(sid)
 now=int(time.time());jobs=[]
 for provider,ids in groups.items():
  if w.provider_gate(db,ids[0],now)!='ready':continue
  if prefer:
   # Initial channels are discovered first. Then alternate shared provider budget between catalogue and enrichment.
   if any(db.execute('SELECT last_attempt FROM sources WHERE id=?',(sid,)).fetchone()[0] is None for sid in ids):continue
   dates=[db.execute('SELECT last_attempt FROM sources WHERE id=?',(sid,)).fetchone()[0] or 0 for sid in ids]
   if max(dates)!=(w.provider_state(db)[provider]['last'] or 0):continue
  jobs.append(ids)
 if not jobs:return []
 def job(ids):
  with closing(sqlite3.connect(state/'state.sqlite',timeout=30)) as conn:
   conn.row_factory=sqlite3.Row
   try:return group_job(conn,ids,enabled,contact,state,reg_hash,withheld,now)
   except (OSError,ValueError,TypeError,KeyError,sqlite3.Error,http.client.HTTPException) as exc:return 'provider-error:'+w.provider_key(ids[0])+':'+type(exc).__name__
 with ThreadPoolExecutor(max_workers=min(8,len(jobs))) as pool:results=list(pool.map(job,jobs))
 w.snapshot(db,enabled,reg_hash,state,withheld)
 return results

def main():
 import argparse,sys
 p=argparse.ArgumentParser(description="Original oficial privado; sin consultas de red.")
 p.add_argument('--kind',choices=('nvd','intel','debian'),required=True);p.add_argument('--ref',required=True);a=p.parse_args()
 with closing(sqlite3.connect('file:'+str(w.DEFAULT_STATE/'state.sqlite')+'?mode=ro',uri=True)) as db:
  row=db.execute('SELECT raw,raw_hash FROM structured_details WHERE kind=? AND ref=?',(a.kind,a.ref)).fetchone()
  if not row:raise SystemExit('Sin original archivado todavía.')
  if w.digest(row[0])!=row[1]:raise SystemExit('Huella no coincide.')
  sys.stdout.buffer.write(row[0]+b'\n')
if __name__=='__main__':main()
