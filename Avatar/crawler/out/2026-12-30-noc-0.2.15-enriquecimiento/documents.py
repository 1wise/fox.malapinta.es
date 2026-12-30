"""Bounded reading of publisher-provided RSS and a few documented public HTML pages.
Original textual projection remains private. No traversal, downloads, or model calls."""
from __future__ import annotations
import hashlib,html,http.client,ipaddress,json,re,socket,time,urllib.parse,urllib.robotparser,xml.etree.ElementTree as ET
from html.parser import HTMLParser
from . import worker as w
RSS_SOURCES={'fr-cert-recommandations','eu-cert-security-advisories','eu-cert-security-guidance','eu-cert-threat-intelligence','eff','letsencrypt'}
HTML_TARGETS={
 'fr-cert-recommandations': 'publication-content',
 'eu-cert-security-advisories':'publication--body',
 'eu-cert-security-guidance':'publication--body',
 'eu-cert-threat-intelligence':'publication--body',
 'eff':'field--name-body'}
# Publisher terms and official channels documented in the production registry.
# Let's Encrypt feed is readable; no HTML crawling nor public excerpt absent explicit rights.
EXCERPT_SOURCES=set(HTML_TARGETS)
MAX_TEXT=64000
ROBOTS_TTL=86400
RETRY=86400
SKIP={'script','style','noscript','nav','footer','header','aside','blockquote','cite','svg','iframe','form','figure','template','audio','video'}
VOID={'area','base','br','col','embed','hr','img','input','link','meta','param','source','track','wbr'}
class TextExtractor(HTMLParser):
 def __init__(self,target=None):
  super().__init__(convert_charrefs=True);self.target=target;self.stack=[];self.parts=[];self.length=0;self.found=target is None
 def handle_starttag(self,tag,attrs):
  attr=dict(attrs);parent=self.stack[-1] if self.stack else (False,self.target is None)
  banned=parent[0] or tag in SKIP or 'hidden' in attr or attr.get('aria-hidden')=='true'
  match=bool(self.target and self.target in (attr.get('class') or '').split())
  active=parent[1] or match
  if match:self.found=True
  if tag not in VOID:self.stack.append((banned,active,tag))
 def handle_startendtag(self,tag,attrs):pass
 def handle_endtag(self,tag):
  for i in range(len(self.stack)-1,-1,-1):
   if self.stack[i][2]==tag:
    del self.stack[i:];break
 def handle_data(self,data):
  banned,active=(self.stack[-1][:2] if self.stack else (False,self.target is None))
  if active and not banned and self.length<MAX_TEXT:
   value=' '.join(data.split())[:MAX_TEXT-self.length]
   if value:self.parts.append(value);self.length+=len(value)+1
 def result(self):
  if not self.found:return ''
  return ' '.join(self.parts)[:MAX_TEXT]
def extract(raw,target=None):
 p=TextExtractor(target);p.feed(raw);p.close();return p.result()
def schema(db,commit=True):
 db.executescript("""
 CREATE TABLE IF NOT EXISTS document_contents(source_id TEXT NOT NULL,url TEXT NOT NULL,metadata_hash TEXT NOT NULL,method TEXT NOT NULL,text TEXT NOT NULL,text_sha256 TEXT NOT NULL,original_sha256 TEXT NOT NULL,captured INTEGER NOT NULL,PRIMARY KEY(source_id,url));
 CREATE TABLE IF NOT EXISTS document_attempts(id INTEGER PRIMARY KEY,source_id TEXT NOT NULL,provider TEXT NOT NULL,url TEXT NOT NULL,kind TEXT NOT NULL,at INTEGER NOT NULL,outcome TEXT NOT NULL,http INTEGER);
 CREATE TABLE IF NOT EXISTS robots_cache(host TEXT PRIMARY KEY,body TEXT,status INTEGER NOT NULL,captured INTEGER NOT NULL);
 """)
 if commit:db.commit()
def save(db,sid,url,mhash,method,body,text,now):
 if not text or len(text)<30:return False
 old=db.execute('SELECT metadata_hash,method FROM document_contents WHERE source_id=? AND url=?',(sid,url)).fetchone()
 if old and old['metadata_hash']==mhash and old['method']=='html-article' and method!='html-article':return False
 db.execute('INSERT OR REPLACE INTO document_contents VALUES(?,?,?,?,?,?,?,?)',(sid,url,mhash,method,text,w.digest(text.encode()),w.digest(body),now))
 return True
def ingest_rss(db,sid,raw,items,now):
 # Called inside the worker transaction; only validated reference URLs are eligible.
 if sid not in RSS_SOURCES:return
 matched={x['url']:x for x in items}
 root=ET.fromstring(raw)
 for item in root.findall('channel/item'):
  url=(item.findtext('link') or '').strip().replace(' ','%20')
  v=matched.get(url)
  if not v:continue
  fragment=item.findtext('{http://purl.org/rss/1.0/modules/content/}encoded') or item.findtext('description') or ''
  if not fragment:continue
  text=extract(fragment)
  method='rss-summary' if sid.startswith('eu-cert-') or sid=='fr-cert-recommandations' else 'rss-text'
  save(db,sid,url,w.digest(w.stable_json(v).encode()),method,fragment.encode(),text,now)
def public_projection(row,source_id):
 if not row:return None
 txt=row['text']
 if w.digest(txt.encode())!=row['text_sha256']:return None
 # A short excerpt only where the publisher has a general reuse policy; exceptions apply.
 excerpt=' '.join(txt.split()[:25]) if source_id in EXCERPT_SOURCES else None
 from . import tag_engine
 thematic=tag_engine.classify('observatorio',fields={'summary':txt[:16000]})
 topics={k:[r for r in reasons if r.startswith(('lexical:','related:'))] for k,reasons in thematic['tagEvidence'].items() if any(r.startswith(('lexical:','related:')) for r in reasons)}
 return {'topics':topics,'method':row['method'],'capturedAt':w.utc(row['captured']),'originalSha256':row['original_sha256'],'textSha256':row['text_sha256'],'wordCount':len(txt.split()),'excerpt':excerpt,'scope':'Private textual reading copy; public short excerpt only where reuse documented. Original language; no general permission inferred.'}
def fetch(url,contact,kind):
 u=urllib.parse.urlsplit(url)
 hosts={'www.eff.org','cert.europa.eu','cert.cyber.gouv.fr','www.cert.cyber.gouv.fr'}
 if u.scheme!='https' or u.hostname not in hosts or u.username or u.password or u.port is not None or u.query or u.fragment:raise ValueError('URL not allowed')
 if kind=='robots':
  if u.path!='/robots.txt':raise ValueError('Not robots.txt')
 elif not w.valid_link(url):raise ValueError('Not validated article')
 addresses=sorted({x[4][0] for x in socket.getaddrinfo(u.hostname,443,type=socket.SOCK_STREAM)})
 if not addresses or any(not ipaddress.ip_address(x).is_global for x in addresses):raise ValueError('Non-public DNS')
 c=w.PinnedHTTPS(u.hostname,addresses[0])
 try:
  c.request('GET',u.path,headers={'User-Agent':f'FoxMalapinta-Documental/0.2 (+{contact})','Accept':'text/plain' if kind=='robots' else 'text/html','Accept-Encoding':'identity'})
  r=c.getresponse()
  if r.status!=200:return r.status,b''
  if r.getheader('Content-Encoding','identity').lower()!='identity':raise ValueError('Encoding')
  ct=r.getheader('Content-Type','').split(';')[0].strip().lower()
  if ct not in (('text/plain',) if kind=='robots' else ('text/html','application/xhtml+xml')):raise ValueError('Content type')
  max_bytes=256*1024 if kind=='robots' else 2*1024*1024
  n=r.getheader('Content-Length')
  if n and int(n)>max_bytes:raise ValueError('Size')
  chunks=[];size=0;deadline=time.monotonic()+w.TIMEOUT
  while size<=max_bytes:
   if time.monotonic()>=deadline:raise TimeoutError('Deadline')
   piece=r.read1(min(65536,max_bytes+1-size))
   if not piece:break
   chunks.append(piece);size+=len(piece)
  if size>max_bytes:raise ValueError('Size')
  return 200,b''.join(chunks)
 finally:c.close()
def poll(db,enabled,contact,state,reg_hash,withheld=(),now=None,fetcher=fetch,publish=True):
 from .observatory import allowed_record,canonical_key
 clock_now=now
 denied={canonical_key(u) for u in withheld}
 # One page/robots consultation per provider per tick; daily RSS and structured enrichment have priority.
 for sid in enabled:
  if sid not in HTML_TARGETS:continue
  now=int(time.time() if clock_now is None else clock_now)
  db.execute('BEGIN IMMEDIATE')
  if w.provider_gate(db,sid,now)!='ready':db.commit();continue
  candidate=None;seen=set()
  for r in db.execute("SELECT * FROM proposals WHERE source_id=? ORDER BY observed DESC,rowid DESC",(sid,)):
   url=r['url'];key=canonical_key(url)
   if not key or key in seen or key in denied or r['review'] in ('withheld','source-removed'):continue
   seen.add(key)
   if not allowed_record(sid,url):continue
   try:
    v=json.loads(r['reference'])
    if w.digest(w.stable_json(v).encode())!=r['metadata_hash'] or v['url']!=url or v['feed']!=w.PILOTS[sid].channel:continue
   except (TypeError,ValueError,KeyError):continue
   old=db.execute('SELECT metadata_hash,method FROM document_contents WHERE source_id=? AND url=?',(sid,url)).fetchone()
   if old and old['metadata_hash']==r['metadata_hash'] and old['method'] in ('html-article','rss-text'):continue
   prior=db.execute("SELECT max(at) FROM document_attempts WHERE source_id=? AND url=? AND kind='article'",(sid,url)).fetchone()[0]
   if prior is not None and now-prior<RETRY:continue
   host=urllib.parse.urlsplit(url).hostname
   robot=db.execute('SELECT * FROM robots_cache WHERE host=?',(host,)).fetchone()
   if robot and now-robot['captured']<ROBOTS_TTL:
    if robot['status']!=200:continue
    rp=urllib.robotparser.RobotFileParser();rp.parse(robot['body'].splitlines())
    if not rp.can_fetch('FoxMalapinta-Documental',url):continue
    delay=rp.crawl_delay('FoxMalapinta-Documental') or 0
    group=w.provider_state(db)[w.provider_key(sid)]
    if group['last'] is not None and now-group['last']<delay:continue
    target=url;kind='article'
   else:target='https://'+host+'/robots.txt';kind='robots'
   candidate=(r,url,host,target,kind);break
  if not candidate:db.commit();continue
  r,url,host,target,kind=candidate
  aid=db.execute("INSERT INTO document_attempts(source_id,provider,url,kind,at,outcome) VALUES(?,?,?,?,?,'reserved')",(sid,w.provider_key(sid),target,kind,now)).lastrowid
  db.commit()
  status=None;outcome='error'
  try:
   status,raw=fetcher(target,contact,kind)
   if status in (403,429):
    db.execute("UPDATE sources SET suspended=1,status='suspended',detail=? WHERE id=?",(str(status),sid));outcome='suspended'
   elif kind=='robots':
    txt=raw.decode('utf-8','strict') if status==200 else ''
    if status==200 and not any(line.lower().startswith('user-agent:') for line in txt.splitlines()):status=0;txt=''
    db.execute('INSERT OR REPLACE INTO robots_cache VALUES(?,?,?,?)',(host,txt,status,now))
    outcome='ok' if status==200 else 'robots-unavailable'
   elif status==200:
    text=extract(raw.decode('utf-8','replace'),HTML_TARGETS[sid])
    outcome='ok' if save(db,sid,url,r['metadata_hash'],'html-article',raw,text,now) else 'no-article'
   else:outcome='http-error'
  except (ValueError,OSError,http.client.HTTPException):
   outcome='error'
   if kind=='robots':db.execute('INSERT OR REPLACE INTO robots_cache VALUES(?,?,?,?)',(host,'',0,now))
  db.execute('UPDATE document_attempts SET outcome=?,http=? WHERE id=?',(outcome,status,aid));db.commit()
  print('document-'+kind+'-'+outcome,sid)
 if publish:w.snapshot(db,enabled,reg_hash,state,withheld)
def main():
 import argparse,sqlite3
 p=argparse.ArgumentParser(description='Lectura privada de la ficha documental capturada (sin red).')
 p.add_argument('--source',required=True,choices=sorted(RSS_SOURCES));p.add_argument('--url',required=True);a=p.parse_args()
 with sqlite3.connect('file:'+str(w.DEFAULT_STATE/'state.sqlite')+'?mode=ro',uri=True) as db:
  db.row_factory=sqlite3.Row
  row=db.execute('SELECT * FROM document_contents WHERE source_id=? AND url=?',(a.source,a.url)).fetchone()
  if not row:raise SystemExit('Sin copia textual; consultar fuente original.')
  print(row['url'],row['method'],row['text_sha256'],sep='\n');print(row['text'])
if __name__=='__main__':main()
