#!/usr/bin/env python3
"""Bounded public-feed sampler. No link traversal, no arbitrary target or network writes."""
from __future__ import annotations
import tempfile
import argparse, datetime as dt, email.utils, hashlib, http.client, ipaddress, json, os, re, socket, sqlite3, ssl, sys, time, urllib.parse, xml.etree.ElementTree as ET
from pathlib import Path
from contextlib import contextmanager, closing
from dataclasses import dataclass
from . import nvidia

ROOT=Path(__file__).resolve().parent.parent
REGISTRY=ROOT/'data/fuentes.xml'
DEFAULT_CONFIG=Path(os.environ.get('FOX_CONFIG','/etc/fox-ask-jeeves/config.json'))
DEFAULT_STATE=Path(os.environ.get('FOX_STATE','/var/lib/fox-ask-jeeves'))
DAY=86400
PROVIDER_INTERVAL=660
MAX_BYTES=2*1024*1024
MAX_ITEMS=100
TIMEOUT=20
# Explicit documented RSS channels only; not a general-purpose crawler.
# Metadata-only queue and filtered bibliographic publication; no bodies or link-follow.
@dataclass(frozen=True)
class Pilot:
    channel:str
    publisher:str
    access_evidence:str
    rights_evidence:str
    licence:str
    lang:str
    format:str="RSS"
    path_prefix:str=""
    keyword:str=""
PILOTS={
 'fr-cert-avis':Pilot('https://cert.cyber.gouv.fr/avis/feed/','ANSSI / CERT-FR','https://cert.cyber.gouv.fr/flux-rss/','https://cert.cyber.gouv.fr/mentions-legales/','LO-2.0 (salvo excepciones)','fr'),
 'fr-cert-recommandations':Pilot('https://cert.cyber.gouv.fr/dur/feed/','ANSSI / CERT-FR','https://cert.cyber.gouv.fr/flux-rss/','https://cert.cyber.gouv.fr/mentions-legales/','LO-2.0 (salvo excepciones)','fr')
}
EU_CATEGORIES=('security-advisories','security-guidance','threat-intelligence')
for _k in EU_CATEGORIES:
    PILOTS['eu-cert-'+_k]=Pilot('https://cert.europa.eu/publications/'+_k+'-rss','CERT-EU','https://cert.europa.eu/blog/read-feed-and-lead-fresh-features-for-our-cyber-fans','https://cert.europa.eu/legal-notice','CC BY 4.0','en','RSS','/publications/'+_k+'/')
PILOTS['us-cisa']=Pilot('https://raw.githubusercontent.com/cisagov/kev-data/develop/known_exploited_vulnerabilities.json','CISA','https://github.com/cisagov/kev-data','https://github.com/cisagov/kev-data/blob/develop/LICENSE','CC0 1.0','en','JSON','')
PILOTS['eff']=Pilot('https://www.eff.org/rss/updates.xml','Electronic Frontier Foundation','https://www.eff.org/rss','https://www.eff.org/copyright','CC BY 4.0 (original EFF, salvo excepciones)','en','RSS','/eff/')
PILOTS['letsencrypt']=Pilot('https://letsencrypt.org/feed.xml','ISRG / Let’s Encrypt','https://letsencrypt.org/blog/','https://github.com/letsencrypt/website/blob/main/LICENSE.txt','Referencia bibliográfica; sin licencia general de contenidos confirmada','en','RSS','/letsencrypt/')
PILOTS['intel-security']=Pilot('https://api.github.com/repos/intel/security-center/contents/advisories','Intel Corporation','https://github.com/intel/security-center','https://github.com/intel/security-center/blob/main/LICENSE.MD','CC BY-ND 4.0 (documentos originales; referencias solamente)','en','INDEX')
NVD_VENDORS={'amd-security':('AMD','AMD'),'arm-security':('Arm','Arm'),'oracle-security-alerts':('Oracle','Oracle'),'mongodb-security-bulletins':('MongoDB','MongoDB'),'redhat-nvd':('Red Hat','Red Hat')}
for _sid,(_name,_keyword) in NVD_VENDORS.items():
    PILOTS[_sid]=Pilot('https://services.nvd.nist.gov/rest/json/cves/2.0','NVD / NIST · '+_name,'https://nvd.nist.gov/developers/vulnerabilities','https://nvd.nist.gov/developers/start-here','NVD · datos factuales de publicación (dominio público NIST)','en','NVD','',_keyword)
# Official distribution channels: no crawling of mailing-list or package websites.
DEBIAN_BASE='https://security-tracker.debian.org/tracker/'
FEDORA_BASE='https://bodhi.fedoraproject.org/updates/'
ALPINE_BASE='https://pkgs.alpinelinux.org/package/v3.25/'
ALPINE_RELEASE='v3.25'
for _sid,_path,_access,_kind in (
 ('debian-dsa','/security/dsa','https://www.debian.org/security/','DSA'),
 ('debian-dla','/lts/security/dla','https://www.debian.org/lts/security/','DLA')):
    PILOTS[_sid]=Pilot('https://www.debian.org'+_path,'Debian · '+_kind,_access,'https://www.debian.org/license','MIT o GPL-2+ (sitio Debian, referencias factuales; no mensajes de lista)','en','RDF','',_kind)
PILOTS['fedora-security']=Pilot('https://bodhi.fedoraproject.org/updates/','Fedora · Bodhi','https://bodhi.readthedocs.io/en/26.4.0/python_bindings.html','https://communityblog.fedoraproject.org/fedoras-default-license-for-content-is-now-cc-by-sa-4-0/','Referencia factual; CC BY-SA 4.0 para contenidos Fedora salvo excepciones','en','BODHI')
for _repo in ('main','community'):
    PILOTS['alpine-'+_repo]=Pilot('https://secdb.alpinelinux.org/v3.25/'+_repo+'.json','Alpine Linux · v3.25 '+_repo,'https://secdb.alpinelinux.org/','https://secdb.alpinelinux.org/license.txt','CC BY-SA 4.0 · proyección factual de Alpine SecDB','en','ALPINE','',_repo)
NVD_GENERAL_ID='nvd-cve'
NVD_PAGE_SIZE=100
NVD_FETCH_PAGE_SIZE=50
PILOTS[NVD_GENERAL_ID]=Pilot('https://services.nvd.nist.gov/rest/json/cves/2.0','FOX · referencias CVE vía NVD/NIST','https://nvd.nist.gov/developers/vulnerabilities','https://nvd.nist.gov/developers/terms-of-use','Campos factuales de NVD; consultar atribución y condiciones; no aval','en','NVD_GENERAL')
EULER='openeuler-osv'
EULER_BASE='https://repo.openeuler.org/security/data/osv/'
ALT='altlinux-advisory'
ALT_API='https://rdb.altlinux.org/api/errata/advisory'
PILOTS[EULER]=Pilot(EULER_BASE+'all.json','openEuler · OSV','https://repo.openeuler.org/security/data/osv/','https://repo.openeuler.org/security/data/osv/License.txt','CC BY 4.0 · openEuler; excepciones de terceros','en','OESA_INDEX')
PILOTS[ALT]=Pilot(ALT_API,'ALT Linux · errata','https://rdb.altlinux.org/api/docs','https://errata.altlinux.org/','Metadatos factuales; AGPLv3 del software, licencia de textos no confirmada','ru','ALT_ADVISORY')
OESA_RE=re.compile(r'OESA-[0-9]{4}-[0-9]{1,9}\Z')
ALT_RE=re.compile(r'ALT-SA-[0-9]{4}-[0-9]{1,9}-[0-9]{1,4}\Z')
ALT_PAGE=20
for _year in nvidia.YEARS:
    PILOTS[f'nvidia-psirt-{_year}']=Pilot(nvidia.csv_url(_year),'NVIDIA Product Security',nvidia.ACCESS,nvidia.RIGHTS,nvidia.NOTICE,'en','NVIDIA_CSV','',str(_year))
CATALOG_FORMATS=('JSON','ALPINE','OESA_INDEX','NVIDIA_CSV')
JSON_FORMATS=('JSON','NVD','INDEX','BODHI','ALPINE','NVD_GENERAL','OESA_INDEX','ALT_ADVISORY')
PACKAGE_RE=re.compile(r'[A-Za-z0-9][A-Za-z0-9_.+-]{0,127}\Z')
DEB_RE=re.compile(r'D(?:S|L)A-[0-9]{1,7}-[0-9]{1,3}\Z')
FEDORA_RE=re.compile(r'FEDORA-[0-9]{4}-[0-9a-f]{8,16}\Z')
INTEL_BASE='https://github.com/intel/security-center/blob/main/advisories/'
NVD_BASE='https://nvd.nist.gov/vuln/detail/'
CISA_BASE='https://www.cisa.gov/known-exploited-vulnerabilities-catalog?search_api_fulltext='
CVE_RE=re.compile(r'CVE-[0-9]{4}-[0-9]{4,10}\Z')
def utc(ts=None):return dt.datetime.fromtimestamp(time.time() if ts is None else ts,dt.timezone.utc).isoformat(timespec='seconds')
def stable_json(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def digest(b):return hashlib.sha256(b).hexdigest()
def config(path):
    d=json.loads(path.read_text(encoding='utf-8'))
    if d.get('schemaVersion')!=1 or not isinstance(d.get('enabledSources'),list):raise ValueError('Configuración inválida')
    ids=d['enabledSources']
    if any(not isinstance(x,str) or x not in PILOTS for x in ids) or len(set(ids))!=len(ids):raise ValueError('Fuente no autorizada para este adaptador')
    contact=d.get('contactUrl')
    if not isinstance(contact,str):raise ValueError('Contacto HTTPS operativo requerido')
    u=urllib.parse.urlsplit(contact)
    if u.scheme!='https' or not u.hostname or u.username or u.password or any(ord(c)<32 or ord(c)>126 for c in contact) or len(contact)>256:raise ValueError('Contacto HTTPS inválido')
    withheld=d.get('withheldUrls',[])
    if not isinstance(withheld,list) or any(not isinstance(u,str) or valid_link(u)!=u for u in withheld):raise ValueError('Lista de retirada inválida')
    return ids,contact
def verify_registry():
    raw=REGISTRY.read_bytes()
    root=ET.fromstring(raw)
    rows={x.get('id'):x for x in root.findall('source')}
    if root.get('productionEnabled')!='false' or root.get('registryVersion')!='0.4' or len(rows)!=31:raise ValueError('Registro inesperado')
    policy={x['sourceId']:x for x in json.loads((ROOT/'data/permisos-canales.json').read_text())['channels']}
    for k,p in PILOTS.items():
        if k not in ('fr-cert-avis','fr-cert-recommandations'):
            a=policy[k]
            if (a['channelUrl'],a['accessEvidence'],a['rightsEvidence'],a['licence'])!=(p.channel,p.access_evidence,p.rights_evidence,p.licence):raise ValueError('Evidencia ampliada no coincide')
            continue
        e=rows[k];a=e.find('access');r=e.find('rights')
        if a is None or r is None or a.get('status')!='documented-feed' or a.get('evidence')!=p.access_evidence or r.get('licence')!='LO-2.0' or r.get('evidence')!=p.rights_evidence or p.channel not in [c.text for c in e.findall('channel')]:raise ValueError('Evidencia de permiso no coincide')
    return rows,digest(raw)
@contextmanager
def database(state):
    state.mkdir(parents=True,exist_ok=True)
    with closing(sqlite3.connect(state/'state.sqlite',timeout=10)) as db:
        os.chmod(state/'state.sqlite',0o600)
        db.row_factory=sqlite3.Row
        db.executescript('''
        CREATE TABLE IF NOT EXISTS sources(id TEXT PRIMARY KEY,last_attempt INTEGER, status TEXT NOT NULL DEFAULT 'never',etag TEXT,last_modified TEXT, suspended INTEGER NOT NULL DEFAULT 0, detail TEXT);
        CREATE TABLE IF NOT EXISTS attempts(id INTEGER PRIMARY KEY, source_id TEXT NOT NULL, at INTEGER NOT NULL, outcome TEXT NOT NULL, http INTEGER, discovered INTEGER NOT NULL DEFAULT 0);
        CREATE TABLE IF NOT EXISTS alt_cursor(id INTEGER PRIMARY KEY CHECK(id=1),next_page INTEGER NOT NULL DEFAULT 1,complete INTEGER NOT NULL DEFAULT 0);
        INSERT OR IGNORE INTO alt_cursor(id) VALUES(1);
        CREATE TABLE IF NOT EXISTS bodhi_cursor(id INTEGER PRIMARY KEY CHECK(id=1), next_page INTEGER NOT NULL DEFAULT 2, pages INTEGER NOT NULL DEFAULT 1, last_head INTEGER);
        INSERT OR IGNORE INTO bodhi_cursor(id) VALUES(1);
        CREATE TABLE IF NOT EXISTS nvd_cursor(id INTEGER PRIMARY KEY CHECK(id=1),start_at INTEGER NOT NULL,end_at INTEGER NOT NULL,next_index INTEGER NOT NULL,complete INTEGER NOT NULL DEFAULT 0);
        CREATE TABLE IF NOT EXISTS catalog_current(source_id TEXT NOT NULL, proposal_id TEXT NOT NULL, PRIMARY KEY(source_id,proposal_id));
        CREATE TABLE IF NOT EXISTS proposals(id TEXT PRIMARY KEY, source_id TEXT NOT NULL, url TEXT NOT NULL, title TEXT NOT NULL, published TEXT, observed TEXT NOT NULL, reference TEXT NOT NULL, metadata_hash TEXT NOT NULL, review TEXT NOT NULL DEFAULT 'pending_review', UNIQUE(source_id,url,metadata_hash));
        ''')
        for sid in PILOTS:db.execute('INSERT OR IGNORE INTO sources(id) VALUES(?)',(sid,))
        db.commit()
        from .documents import schema as document_schema
        document_schema(db)
        from .enrichment import schema as enrichment_schema
        enrichment_schema(db)
        yield db
def read_status(db,enabled,reg_hash):
    rows={r['id']:r for r in db.execute('SELECT * FROM sources')}
    groups=provider_state(db)
    data={'schemaVersion':1,'generatedAt':utc(),'registryVersion':'0.4','registrySha256':reg_hash,'totalSources':31,'enabledSources':len(enabled),'suspendedSources':sum(rows[s]['suspended'] for s in enabled),'activeEligibleSources':sum(not rows[s]['suspended'] for s in enabled),
          'proposalsPending':db.execute("SELECT count(*) FROM proposals WHERE review='pending_review'").fetchone()[0], 'successfulFetches':db.execute("SELECT count(*) FROM attempts WHERE outcome IN ('ok','not-modified')").fetchone()[0],
          'lastAttempt':None,'channels':[{'id':sid,'provider':provider_key(sid),'providerPaused':bool(groups[provider_key(sid)]['paused']),'enabled':sid in enabled,'status':rows[sid]['status'],'detail':rows[sid]['detail'],'suspended':bool(rows[sid]['suspended']),'lastAttempt':utc(rows[sid]['last_attempt']) if rows[sid]['last_attempt'] else None} for sid in PILOTS]}
    last=db.execute('SELECT source_id,at,outcome,http,discovered FROM attempts ORDER BY id DESC LIMIT 1').fetchone()
    if last:data['lastAttempt']={**dict(last),'at':utc(last['at'])}
    return data
def snapshot(db,enabled,reg_hash,state,withheld=()):
    target=state/'public'; target.mkdir(mode=0o755,exist_ok=True)
    target.chmod(0o755)
    final=target/'status.json'
    with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',dir=target,prefix='.status-',delete=False) as out:
        out.write(json.dumps(read_status(db,enabled,reg_hash),ensure_ascii=False,indent=2)+'\n'); tmp=Path(out.name)
    try: os.chmod(tmp,0o644);os.replace(tmp,final)
    finally: tmp.unlink(missing_ok=True)
    from .observatory import write_snapshot
    write_snapshot(db,enabled,state,withheld)
def provider_key(sid):
    host=urllib.parse.urlsplit(PILOTS[sid].channel).hostname
    if host in ('api.github.com','raw.githubusercontent.com'):return 'github.com'
    if host in ('cert.cyber.gouv.fr','www.cert.cyber.gouv.fr'):return 'cert.cyber.gouv.fr'
    return host
def provider_state(db):
    groups={}
    for r in db.execute('SELECT id,last_attempt,suspended FROM sources'):
        if r['id'] not in PILOTS:continue
        g=groups.setdefault(provider_key(r['id']),{'last':None,'paused':[]})
        if r['last_attempt'] is not None:g['last']=max(g['last'] or 0,r['last_attempt'])
        if r['suspended']:g['paused'].append(r['id'])
    # Detail enrichment shares CERT-FR's provider budget.
    if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='detail_attempts'").fetchone():
        at=db.execute('SELECT max(at) FROM detail_attempts').fetchone()[0]
        if at is not None:
            g=groups.setdefault('cert.cyber.gouv.fr',{'last':None,'paused':[]})
            g['last']=max(g['last'] or 0,at)
    if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='document_attempts'").fetchone():
        for r in db.execute('SELECT provider,max(at) AS last FROM document_attempts GROUP BY provider'):
            g=groups.setdefault(r['provider'],{'last':None,'paused':[]})
            g['last']=max(g['last'] or 0,r['last'])
    if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='structured_attempts'").fetchone():
        for r in db.execute('SELECT provider,max(at) AS last FROM structured_attempts GROUP BY provider'):
            g=groups.setdefault(r['provider'],{'last':None,'paused':[]})
            g['last']=max(g['last'] or 0,r['last'])
    # Historical bulk jobs reserve the same provider budget in the live state DB.
    if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='archive_provider'").fetchone():
        for r in db.execute('SELECT provider,last,status,until FROM archive_provider'):
            g=groups.setdefault(r['provider'],{'last':None,'paused':[]})
            g['last']=max(g['last'] or 0,r['last'],r['until'] if r['status']=='running' else 0)
            if r['status']=='paused':g['paused'].append('archive')
    return groups
def provider_gate(db,sid,now):
    g=provider_state(db).get(provider_key(sid),{'last':None,'paused':[]})
    if g['paused']:return 'paused'
    if g['last'] is not None and now-g['last']<PROVIDER_INTERVAL:return 'wait'
    return 'ready'
def next_source(db,enabled,now):
    # Each channel's 24h window persists. Distinct providers need not wait for one another.
    groups=provider_state(db);eligible=[]
    cursor=db.execute('SELECT * FROM nvd_cursor WHERE id=1').fetchone()
    bodhi=db.execute('SELECT * FROM bodhi_cursor WHERE id=1').fetchone()
    alt=db.execute('SELECT * FROM alt_cursor WHERE id=1').fetchone()
    for sid in enabled:
        row=db.execute('SELECT * FROM sources WHERE id=?',(sid,)).fetchone()
        g=groups.get(provider_key(sid),{'last':None,'paused':[]})
        if g['paused'] or (g['last'] is not None and now-g['last']<PROVIDER_INTERVAL):continue
        continuing=sid==NVD_GENERAL_ID and cursor and not cursor['complete'] and cursor['next_index']>0 and row['status']=='ok'
        due_window=sid==NVD_GENERAL_ID and cursor and cursor['complete'] and now>=cursor['end_at']+DAY
        # Upgrade from the legacy first-page sampler: initialize the cursor
        # when its last_head is missing, without waiting an additional day.
        # For transient errors back off before retrying the same page; provider
        # pauses (403/429) and the shared provider interval remain authoritative.
        bodhi_pending=sid=='fedora-security' and bodhi and (bodhi['last_head'] is None or bodhi['next_page']<=bodhi['pages'])
        bodhi_more=bodhi_pending and row['status']=='ok'
        bodhi_retry=bodhi_pending and (row['status'] in ('error','reserved') or (row['status']=='http-error' and str(row['detail']) in ('408','500','502','503','504'))) and row['last_attempt'] is not None and now-row['last_attempt']>=1800
        transient_nvd=sid==NVD_GENERAL_ID and cursor and not cursor['complete'] and row['status']=='error' and str(row['detail'] or '').startswith('TimeoutError') and row['last_attempt'] is not None and now-row['last_attempt']>=1800
        legacy_alpine=sid.startswith('alpine-') and row['status']=='error' and row['detail']=='200'
        alt_more=sid==ALT and alt and not alt['complete'] and alt['next_page']>1 and row['status']=='ok'
        if row['suspended'] or (row['last_attempt'] is not None and now-row['last_attempt']<DAY and not continuing and not due_window and not bodhi_more and not bodhi_retry and not transient_nvd and not legacy_alpine and not alt_more):continue
        eligible.append((row['last_attempt'] is not None,row['last_attempt'] or 0,sid))
    return min(eligible)[2] if eligible else None
def valid_link(value):
    if not isinstance(value,str) or len(value)>2048 or any(ord(c)<32 for c in value):return None
    try:
        u=urllib.parse.urlsplit(value)
        if u.scheme!='https' or u.username or u.password or u.port not in (None,443) or u.fragment:return None
    except ValueError:return None
    if u.hostname in ('cert.cyber.gouv.fr','www.cert.cyber.gouv.fr'):
        if not u.query and re.fullmatch(r'/(avis|dur)/[A-Za-z0-9-]+/?',u.path):return value
    if u.hostname=='cert.europa.eu':
        if not u.query and re.fullmatch(r'/publications/(security-advisories|security-guidance|threat-intelligence)/(?:[A-Za-z0-9_-]|%20)+/?',u.path):return value
    if u.hostname=='www.eff.org' and not u.query and re.fullmatch(r'/(deeplinks/[0-9]{4}/[0-9]{2}|press/releases)/[A-Za-z0-9_-]+/?',u.path):return value
    if u.hostname=='letsencrypt.org' and not u.query and re.fullmatch(r'/[0-9]{4}/[0-9]{2}/[0-9]{2}/[A-Za-z0-9_-]+\.html',u.path):return value
    if nvidia.record_path(value):return value
    if value.startswith(INTEL_BASE) and re.fullmatch(r'INTEL-SA-[0-9]{5}\.JSON',value[len(INTEL_BASE):],re.I):return value
    if value.startswith(EULER_BASE) and value.endswith('.json') and OESA_RE.fullmatch(value[len(EULER_BASE):-5]):return value
    if value.startswith(ALT_API+'?input=') and ALT_RE.fullmatch(value[len(ALT_API+'?input='):]):return value
    if value.startswith(DEBIAN_BASE) and DEB_RE.fullmatch(value[len(DEBIAN_BASE):]):return value
    if value.startswith(FEDORA_BASE) and FEDORA_RE.fullmatch(value[len(FEDORA_BASE):]):return value
    if value.startswith(ALPINE_BASE) and re.fullmatch(r'(main|community)/x86_64/[A-Za-z0-9][A-Za-z0-9_.+-]{0,127}',value[len(ALPINE_BASE):]):return value
    if value.startswith(NVD_BASE) and CVE_RE.fullmatch(value[len(NVD_BASE):]):return value
    if value.startswith(CISA_BASE) and CVE_RE.fullmatch(value[len(CISA_BASE):]):return value
    return None
def link_for(value,pilot):
    if valid_link(value)!=value:return None
    if pilot.format=='NVIDIA_CSV':
        path=nvidia.record_path(value);return value if path and path[1]==pilot.keyword else None
    if pilot.format=='OESA_INDEX':return value if value.startswith(EULER_BASE) else None
    if pilot.format=='ALT_ADVISORY':return value if value.startswith(ALT_API+'?input=') else None
    if pilot.format=='RDF':return value if value.startswith(DEBIAN_BASE+pilot.keyword+'-') else None
    if pilot.format=='BODHI':return value if value.startswith(FEDORA_BASE) else None
    if pilot.format=='ALPINE':return value if value.startswith(ALPINE_BASE+pilot.keyword+'/x86_64/') else None
    if pilot.format=='JSON':return value if value.startswith(CISA_BASE) else None
    if pilot.format in ('NVD','NVD_GENERAL'):return value if value.startswith(NVD_BASE) else None
    if pilot.format=='INDEX':return value if value.startswith(INTEL_BASE) else None
    u=urllib.parse.urlsplit(value)
    if pilot.path_prefix=='/eff/':return value if u.hostname=='www.eff.org' else None
    if pilot.path_prefix=='/letsencrypt/':return value if u.hostname=='letsencrypt.org' else None
    if pilot.path_prefix:return value if u.hostname=='cert.europa.eu' and u.path.startswith(pilot.path_prefix) else None
    # Legacy pilot paths remain compatible with existing fixtures and records.
    return value if u.hostname in ('cert.cyber.gouv.fr','www.cert.cyber.gouv.fr') else None
def descriptor(url,title,published,pilot):
    return {'url':url,'title':title,'published':published,'lang':pilot.lang,'publisher':pilot.publisher,'feed':pilot.channel,'accessEvidence':pilot.access_evidence,'rightsEvidence':pilot.rights_evidence,'licence':pilot.licence,'scope':'metadata-only; document rights not verified; public reference subject to channel licence and withdrawal'}
def parse_euler_index(raw,pilot):
    data=json.loads(raw)
    if not isinstance(data,list) or not data:raise ValueError('OSV index')
    out={}
    for x in data:
        if not isinstance(x,dict):raise ValueError('OSV record')
        ref=x.get('id');modified=x.get('modified')
        if not isinstance(ref,str) or not OESA_RE.fullmatch(ref) or not isinstance(modified,str):raise ValueError('Invalid OESA')
        dt.datetime.fromisoformat(modified.replace('Z','+00:00'))
        if ref in out and dt.datetime.fromisoformat(out[ref]['oesaModified'].replace('Z','+00:00'))>=dt.datetime.fromisoformat(modified.replace('Z','+00:00')):continue
        v=descriptor(EULER_BASE+ref+'.json',ref+' · openEuler OSV',None,pilot);v['oesaModified']=modified;out[ref]=v
    return list(out.values())
def parse_alt(raw,pilot,expected_page):
    d=json.loads(raw)
    if not isinstance(d,dict) or not isinstance(d.get('erratas'),list) or len(d['erratas'])>ALT_PAGE or d.get('length')!=len(d['erratas']):raise ValueError('ALT response')
    args=d.get('request_args')
    if not isinstance(args,dict) or args.get('page')!=expected_page or args.get('public_only') is not True:raise ValueError('ALT public page')
    result={}
    for x in d['erratas']:
        if not isinstance(x,dict):raise ValueError('ALT item')
        ref=x.get('id')
        if not isinstance(ref,str) or not ALT_RE.fullmatch(ref) or ref in result:raise ValueError('ALT-SA identifier')
        def field(k):
            v=x.get(k)
            return v if isinstance(v,str) and 0<len(v)<=160 and all(c.isprintable() for c in v) else None
        created=field('created');updated=field('updated')
        try:date=dt.datetime.fromisoformat(created).date().isoformat()
        except (ValueError,TypeError):date=None
        meta={'created':created,'updated':updated,'branch':field('pkgset_name'),'package':field('pkg_name'),'version':field('pkg_version'),'release':field('pkg_release')}
        title=ref+' · '+(meta['package'] or 'ALT Linux')
        v=descriptor(ALT_API+'?input='+ref,title,date,pilot);v['altMetadata']=meta;result[ref]=v
    return list(result.values()),len(d['erratas'])<ALT_PAGE
def parse_catalog(raw,pilot):
    if len(raw)>4*1024*1024:raise ValueError('Catálogo demasiado grande')
    d=json.loads(raw)
    if not isinstance(d,dict):raise ValueError('Catálogo inválido')
    rows=d.get('vulnerabilities')
    if not isinstance(rows,list) or not len(rows)>0 or d.get('count')!=len(rows):raise ValueError('Catálogo incompleto o inválido')
    out={}
    for x in rows:
        if not isinstance(x,dict):raise ValueError('Fila KEV inválida')
        ref=x.get('cveID')
        if not isinstance(ref,str) or not CVE_RE.fullmatch(ref) or ref in out:raise ValueError('Identificador KEV inválido')
        date=x.get('dateAdded')
        if not isinstance(date,str):raise ValueError('Fecha KEV inválida')
        published=dt.date.fromisoformat(date).isoformat()
        vendor=x.get('vendorProject');product=x.get('product')
        if not all(isinstance(v,str) and 0<len(v)<=200 for v in (vendor,product)):raise ValueError('Producto KEV inválido')
        title=' '.join((ref+' · '+vendor+' '+product).split())[:240]
        out[ref]=descriptor(CISA_BASE+ref,title,published,pilot)
        bounded=lambda k,n:x[k] if isinstance(x.get(k),str) and len(x[k])<=n and all(ch.isprintable() or ch in '\n\t' for ch in x[k]) else None
        out[ref]['kevMetadata']={'vendor':vendor,'product':product,'dateAdded':published,'dueDate':bounded('dueDate',20),'requiredAction':bounded('requiredAction',2000),'shortDescription':bounded('shortDescription',2000),'knownRansomwareCampaignUse':bounded('knownRansomwareCampaignUse',100)}
    return sorted(out.values(),key=lambda x:(x['published'],x['url']))
def parse_intel_index(raw,pilot):
    d=json.loads(raw)
    if not isinstance(d,list) or not 0<len(d)<=1000:raise ValueError('Índice Intel inesperado')
    out={}
    for x in d:
        if not isinstance(x,dict) or x.get('type')!='file':continue
        name=x.get('name','')
        if not isinstance(name,str) or not re.fullmatch(r'INTEL-SA-[0-9]{5}\.JSON',name,re.I):continue
        url=INTEL_BASE+name
        if x.get('html_url')!=url:continue
        out[name.upper()]=descriptor(url,name[:-5].upper()+' · Intel CSAF',None,pilot)
    if not out:raise ValueError('Índice Intel sin identificadores válidos')
    return list(out.values())
VENDOR_REF={
 'AMD':(('www.amd.com','amd.com'),('/en/resources/product-security/bulletin/','/en/corporate/product-security/')),
 'Arm':(('developer.arm.com','support.arm.com','www.arm.com','documentation-service.arm.com'),('/','/')),
 'Oracle':(('www.oracle.com','oracle.com'),('/security-alerts/','/technetwork/topics/security/')),
 'MongoDB':(('www.mongodb.com','mongodb.com','jira.mongodb.org'),('/resources/products/alerts/','/browse/','/docs/')),
 'Red Hat':(('access.redhat.com','www.redhat.com'),('/security/','/errata/')),
}
def vendor_link(value,name):
    if not isinstance(value,str) or len(value)>1200 or any(c.isspace() or ord(c)<32 for c in value):return None
    try:
        u=urllib.parse.urlsplit(value)
        hosts,paths=VENDOR_REF[name]
        if u.scheme!='https' or u.hostname not in hosts or u.username or u.password or u.port not in (None,443):return None
        if not any(u.path.startswith(x) for x in paths):return None
        return value
    except ValueError:return None
def parse_nvd(raw,pilot):
    d=json.loads(raw)
    if not isinstance(d,dict) or not isinstance(d.get('vulnerabilities'),list) or len(d['vulnerabilities'])>200:raise ValueError('Respuesta NVD inválida')
    result={}
    for wrapper in d['vulnerabilities']:
        c=wrapper.get('cve') if isinstance(wrapper,dict) else None
        if not isinstance(c,dict) or c.get('vulnStatus')=='Rejected':continue
        ref=c.get('id','')
        if not isinstance(ref,str) or not CVE_RE.fullmatch(ref):continue
        links=sorted({url for x in (c.get('references') or []) if isinstance(x,dict) and (url:=vendor_link(x.get('url'),pilot.keyword))})
        if not links:continue
        pub=c.get('published')
        try:date=dt.datetime.fromisoformat(pub).date().isoformat()
        except (TypeError,ValueError):continue
        v=descriptor(NVD_BASE+ref,ref+' · '+pilot.keyword+' (referencia NVD)',date,pilot)
        v['manufacturerReference']=links[0]
        result[ref]=v
    return list(result.values())
def nvd_window(db,now):
    row=db.execute('SELECT * FROM nvd_cursor WHERE id=1').fetchone()
    if row and not row['complete']:return (row['start_at'],row['end_at'],row['next_index'])
    # One contiguous UTC window each day. Start with the preceding 24h; no unrequested mass backfill.
    start=max(0,now-DAY) if row is None else row['end_at']
    end=min(now,start+DAY)
    db.execute('INSERT INTO nvd_cursor(id,start_at,end_at,next_index,complete) VALUES(1,?,?,0,0) ON CONFLICT(id) DO UPDATE SET start_at=excluded.start_at,end_at=excluded.end_at,next_index=0,complete=0',(start,end))
    return start,end,0
def nvd_catalog_fields(c):
    """Factual product names and CWE IDs. No free-text parsing or exploit content."""
    products={}
    def add(vendor,product,origin):
        if not all(isinstance(x,str) and 0<len(x)<=100 and all(ch.isprintable() for ch in x) and x not in ('*','-') for x in (vendor,product)):return
        key=(vendor,product)
        if key in products:products[key].add(origin)
        elif len(products)<32:products[key]={origin}
    affected=c.get('affected',[])
    if isinstance(affected,list):
        for party in affected[:32]:
            if not isinstance(party,dict):continue
            for product in party.get('products',[])[:32] if isinstance(party.get('products'),list) else []:
                if isinstance(product,dict):add(product.get('vendor'),product.get('product'),'affected')
            if party.get('vendor') and party.get('product'):add(party['vendor'],party['product'],'affected')
    cfg=c.get('configurations',[])
    if isinstance(cfg,list):
        # CPE criteria may represent conditional combinations; offer names only, never infer local applicability.
        for configuration in cfg[:100]:
            if not isinstance(configuration,dict):continue
            nodes=configuration.get('nodes',[])
            if not isinstance(nodes,list):continue
            for node in nodes[:100]:
                if not isinstance(node,dict):continue
                matches=node.get('cpeMatch',[])
                if not isinstance(matches,list):continue
                for match in matches[:100]:
                    if not isinstance(match,dict) or match.get('vulnerable') is not True:continue
                    val=match.get('criteria')
                    if not isinstance(val,str) or len(val)>1500:continue
                    # Extract just the unescaped, straightforward CPE 2.3 vendor/product fields.
                    m=re.match(r'^cpe:2\.3:[aho]:([A-Za-z0-9_.+~-]{1,100}):([A-Za-z0-9_.+~-]{1,100}):',val)
                    if m:add(*m.groups(),'CPE')
    weaknesses=set()
    values=c.get('weaknesses',[])
    if isinstance(values,list):
        for item in values[:100]:
            if not isinstance(item,dict):continue
            ds=item.get('description',[])
            if isinstance(ds,list):
                for d in ds[:50]:
                    v=d.get('value') if isinstance(d,dict) else None
                    if isinstance(v,str) and re.fullmatch(r'CWE-[0-9]{1,6}',v):weaknesses.add(v)
    return {'products':[{'vendor':v,'product':k,'origins':sorted(src)} for (v,k),src in sorted(products.items())],
            'cwes':sorted(weaknesses)[:32]}
def nvd_page(raw,pilot,expected_index):
    data=json.loads(raw)
    if not isinstance(data,dict):raise ValueError('NVD formato general inválido')
    rows=data.get('vulnerabilities')
    index=data.get('startIndex');total=data.get('totalResults');size=data.get('resultsPerPage')
    if not isinstance(rows,list) or not 0<=len(rows)<=NVD_PAGE_SIZE or type(index)!=int or index!=expected_index or type(total)!=int or total<0 or type(size)!=int or size<0 or size>NVD_PAGE_SIZE or size!=len(rows):raise ValueError('NVD paginación inválida')
    if index<total and not rows:raise ValueError('NVD página vacía inesperada')
    result={}
    for wrapper in rows:
        c=wrapper.get('cve') if isinstance(wrapper,dict) else None
        if not isinstance(c,dict):raise ValueError('NVD registro inválido')
        ref=c.get('id','')
        if not isinstance(ref,str) or not CVE_RE.fullmatch(ref) or ref in result:raise ValueError('NVD identificador inválido')
        published=c.get('published');modified=c.get('lastModified');status=c.get('vulnStatus')
        if not all(isinstance(x,str) and len(x)<=70 for x in (published,modified,status)):raise ValueError('NVD metadatos inválidos')
        date=dt.datetime.fromisoformat(published).date().isoformat()
        dt.datetime.fromisoformat(modified)
        # Preserve selected factual fields exactly as returned. Do not redistribute authored descriptions, references, payloads or vectors.
        meta={'published':published,'lastModified':modified,'vulnStatus':status,'scores':[]}
        metrics=c.get('metrics',{})
        if isinstance(metrics,dict):
            for key in ('cvssMetricV40','cvssMetricV31','cvssMetricV30','cvssMetricV2'):
                values=metrics.get(key,[])
                for metric in (values[:20] if isinstance(values,list) else []):
                    if not isinstance(metric,dict):continue
                    cv=metric.get('cvssData',{});src=metric.get('source');kind=metric.get('type')
                    if not isinstance(cv,dict):continue
                    score=cv.get('baseScore');version=cv.get('version')
                    if type(score) not in (int,float) or not 0<=score<=10 or version not in ('4.0','3.1','3.0','2.0') or not isinstance(src,str) or not 0<len(src)<=160 or kind not in ('Primary','Secondary'):continue
                    meta['scores'].append({'version':version,'baseScore':score,'source':src,'type':kind})
        meta.update(nvd_catalog_fields(c))
        # Exact official ticket IDs cited by NVD only; no raw URLs, prose or inferred alias.
        from .tracker_ids import from_url
        refs=c.get('references')
        meta['trackerRefs']=sorted({r for x in refs if isinstance(x,dict) and (r:=from_url(x.get('url')))}) if isinstance(refs,list) else []
        title=ref+' · '+(' / '.join(x['vendor']+' '+x['product'] for x in meta['products'][:2]) if meta['products'] else 'ficha FOX')
        v=descriptor(NVD_BASE+ref,title[:240],date,pilot)
        v['nvdMetadata']=meta
        result[ref]=v
    next_index=index+len(rows)
    return list(result.values()),next_index,next_index>=total,total
def parse_debian(raw,pilot):
    if len(raw)>MAX_BYTES:raise ValueError('RDF demasiado grande')
    text=raw.decode('utf-8-sig','strict')
    if '<!DOCTYPE' in text.upper() or '<!ENTITY' in text.upper():raise ValueError('DTD/entidades no permitidas')
    root=ET.fromstring(text)
    ns='{http://purl.org/rss/1.0/}'
    if root.tag!='{http://www.w3.org/1999/02/22-rdf-syntax-ns#}RDF':raise ValueError('RDF inválido')
    out={}
    for item in root.findall(ns+'item'):
        title=(item.findtext(ns+'title') or '').strip()
        m=re.match(r'('+pilot.keyword+r'-[0-9]{1,7}-[0-9]{1,3})\s+([A-Za-z0-9][A-Za-z0-9_.+-]{0,127})(?:\s|$)',title)
        if not m:continue
        ref,pkg=m.groups();date=item.findtext('{http://purl.org/dc/elements/1.1/}date')
        try:date=dt.date.fromisoformat(date[:10]).isoformat()
        except (TypeError,ValueError):date=None
        url=DEBIAN_BASE+ref
        out[ref]=descriptor(url,ref+' · '+pkg,date,pilot)
    if not out:raise ValueError('RDF Debian sin referencias verificables')
    return list(out.values())
def parse_bodhi(raw,pilot):
    d=json.loads(raw)
    if not isinstance(d,dict) or not isinstance(d.get('updates'),list) or len(d['updates'])>20:raise ValueError('Respuesta Bodhi inválida')
    out={}
    for x in d['updates']:
        if not isinstance(x,dict) or x.get('type')!='security' or x.get('status')!='stable':continue
        ref=x.get('alias')
        if not isinstance(ref,str) or not FEDORA_RE.fullmatch(ref):continue
        rel=x.get('release')
        rel=rel.get('name') if isinstance(rel,dict) else None
        if not isinstance(rel,str) or not re.fullmatch(r'F[0-9]{1,3}',rel):continue
        builds=x.get('builds',[])
        packages=[]
        for b in builds if isinstance(builds,list) else ():
            nvr=b.get('nvr') if isinstance(b,dict) else None
            if isinstance(nvr,str) and PACKAGE_RE.fullmatch(nvr):packages.append(nvr)
        date=x.get('date_stable')
        try:date=dt.date.fromisoformat(date[:10]).isoformat()
        except (TypeError,ValueError):date=None
        title=(' · '.join([ref,rel,', '.join(packages[:4])]) if packages else ref+' · '+rel)[:240]
        out[ref]=descriptor(FEDORA_BASE+ref,title,date,pilot)
        bugs=x.get('bugs',[])
        bugids=sorted({str(b['bug_id']) for b in bugs if isinstance(b,dict) and isinstance(b.get('bug_id'),(str,int)) and str(b['bug_id']).isdigit()}) if isinstance(bugs,list) else []
        out[ref]['bodhiMetadata']={'release':rel,'builds':packages,'bugIds':bugids,'severity':x.get('severity') if x.get('severity') in ('critical','important','moderate','low','unspecified') else None,'status':'stable'}
    return list(out.values())
def parse_alpine(raw,pilot,report=False):
    d=json.loads(raw)
    if not isinstance(d,dict) or d.get('distroversion') not in (ALPINE_RELEASE,ALPINE_RELEASE[1:]) or d.get('reponame')!=pilot.keyword or not isinstance(d.get('packages'),list) or not 0<len(d['packages'])<=5000:raise ValueError('SecDB formato o rama inesperados')
    out={};bad=0;no_cve=0
    for x in d['packages']:
        pkg=x.get('pkg') if isinstance(x,dict) else None
        if not isinstance(pkg,dict):bad+=1;continue
        name=pkg.get('name');fixes=pkg.get('secfixes')
        if not isinstance(name,str) or not PACKAGE_RE.fullmatch(name) or not isinstance(fixes,dict) or len(fixes)>1000 or name in out:bad+=1;continue
        rows=[];valid=True
        for version,refs in fixes.items():
            # Exact editor version as inert data: allow punctuation such as epoch ':' instead of assuming a single packaging syntax.
            if not isinstance(version,str) or not 0<len(version)<=128 or any(ord(c)<33 or ord(c)>126 for c in version) or not isinstance(refs,list) or len(refs)>2000:valid=False;break
            cves=sorted({c for c in refs if isinstance(c,str) and CVE_RE.fullmatch(c)})
            if cves:rows.append({'version':version,'cves':cves})
        if not valid:bad+=1;continue
        if not rows:no_cve+=1;continue
        v=descriptor(ALPINE_BASE+pilot.keyword+'/x86_64/'+name,'Alpine '+ALPINE_RELEASE+' · '+pilot.keyword+' · '+name,None,pilot)
        v['securityFixes']=sorted(rows,key=lambda x:x['version'])
        out[name]=v
    if not out:raise ValueError('SecDB sin referencias CVE válidas')
    return (list(out.values()),len(d['packages']),bad,no_cve) if report else list(out.values())
def parse_rss(raw,pilot):
    if len(raw)>MAX_BYTES:raise ValueError('RSS demasiado grande')
    text=raw.decode('utf-8-sig','strict')
    if '<!DOCTYPE' in text.upper() or '<!ENTITY' in text.upper():raise ValueError('DTD/entidades no permitidas')
    root=ET.fromstring(text)
    if root.tag!='rss':raise ValueError('Formato RSS no reconocido')
    channel=root.find('channel')
    if channel is None:raise ValueError('RSS sin canal')
    output={}
    for item in channel.findall('item'):
        raw_link=(item.findtext('link') or '').strip()
        if pilot.path_prefix:raw_link=raw_link.replace(' ','%20')
        url=link_for(raw_link,pilot)
        if not url:continue
        title=' '.join((item.findtext('title') or '').split())[:240]
        if not title:continue
        published=None
        if item.findtext('pubDate'):
            try:
                date=re.sub(r' CET$',' +0100',item.findtext('pubDate').strip());date=re.sub(r' CEST$',' +0200',date)
                when=email.utils.parsedate_to_datetime(date)
                if when.tzinfo:published=when.astimezone(dt.timezone.utc).isoformat(timespec='seconds')
            except (ValueError,TypeError,OverflowError):pass
        v=descriptor(url,title,published,pilot)
        output[url]=v
    return [output[k] for k in sorted(output)]
class PinnedHTTPS(http.client.HTTPSConnection):
    def __init__(self,host,addr):
        super().__init__(host,443,timeout=TIMEOUT,context=ssl.create_default_context())
        self.addr=addr
    def connect(self):
        sock=socket.create_connection((self.addr,443),timeout=TIMEOUT)
        try:self.sock=self._context.wrap_socket(sock,server_hostname=self.host)
        except BaseException:sock.close();raise
def fetch(pilot,contact,etag,last_modified,window=None):
    u=urllib.parse.urlsplit(pilot.channel)
    if pilot not in PILOTS.values() or u.scheme!='https' or u.port is not None or u.query or u.fragment:raise ValueError('Canal no permitido')
    limit=4*1024*1024 if pilot.format in (*JSON_FORMATS,'NVIDIA_CSV') else MAX_BYTES
    request_path=u.path
    if pilot.format=='NVD_GENERAL':
        if not isinstance(window,tuple) or len(window)!=3 or any(type(x)!=int for x in window):raise ValueError('Ventana NVD no válida')
        start,end,offset=window
        if start<0 or end<=start or end-start>DAY or offset<0:raise ValueError('Ventana NVD no válida')
        iso=lambda ts:dt.datetime.fromtimestamp(ts,dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.000')
        request_path+='?'+urllib.parse.urlencode({'lastModStartDate':iso(start),'lastModEndDate':iso(end),'resultsPerPage':NVD_FETCH_PAGE_SIZE,'startIndex':offset})
        etag=last_modified=None
    if pilot.format=='ALT_ADVISORY':
        if type(window)!=int or window<1:raise ValueError('ALT page')
        request_path+='?'+urllib.parse.urlencode({'page':window,'limit':ALT_PAGE})
        etag=last_modified=None
    if pilot.format=='BODHI':
        if type(window)!=int or window<1:raise ValueError('Bodhi page')
        request_path+='?'+urllib.parse.urlencode({'type':'security','status':'stable','rows_per_page':20,'page':window})
        etag=last_modified=None
    if pilot.format=='NVD':
        end=dt.datetime.now(dt.timezone.utc);start=end-dt.timedelta(days=14)
        request_path+='?'+urllib.parse.urlencode({'keywordSearch':pilot.keyword,'resultsPerPage':200,'pubStartDate':start.strftime('%Y-%m-%dT%H:%M:%S.000'),'pubEndDate':end.strftime('%Y-%m-%dT%H:%M:%S.000')})
        etag=last_modified=None
    addresses=sorted({x[4][0] for x in socket.getaddrinfo(u.hostname,443,type=socket.SOCK_STREAM)})
    if not addresses or any(not ipaddress.ip_address(x).is_global for x in addresses):raise ValueError('Resolución no pública')
    conn=PinnedHTTPS(u.hostname,addresses[0])
    headers={'User-Agent':f'FoxMalapinta-Documental/0.1 (+{contact})','Accept':'application/json, text/plain' if pilot.format in JSON_FORMATS else 'application/rss+xml, application/rdf+xml, application/xml, text/xml','Accept-Encoding':'identity'}
    if pilot.format=='NVIDIA_CSV':headers['Accept']='text/csv, text/plain, application/octet-stream'
    for name,val in [('If-None-Match',etag),('If-Modified-Since',last_modified)]:
        if isinstance(val,str) and 0<len(val)<=512 and not any(ord(c)<32 for c in val):headers[name]=val
    try:
        conn.request('GET',request_path,headers=headers)
        r=conn.getresponse()
        if r.status!=200:return r.status,{},b''
        if r.getheader('Content-Encoding','identity').lower()!='identity':raise ValueError('Codificación no admitida')
        ct=r.getheader('Content-Type','').split(';')[0].lower().strip()
        if ct not in (('text/csv','text/plain','application/octet-stream') if pilot.format=='NVIDIA_CSV' else ('application/json','text/plain') if pilot.format in JSON_FORMATS else ('application/rss+xml','application/rdf+xml','application/xml','text/xml')):raise ValueError('Tipo de respuesta no admitido')
        length=r.getheader('Content-Length')
        if length is not None and int(length)>limit:raise ValueError('Respuesta demasiado grande')
        # Enforce absolute body deadline as well as socket timeout.
        chunks=[];size=0;deadline=time.monotonic()+TIMEOUT
        while size<=limit:
            if time.monotonic()>=deadline:raise TimeoutError('Tiempo máximo agotado')
            piece=r.read1(min(65536,limit+1-size))
            if not piece:break
            chunks.append(piece);size+=len(piece)
        if size>limit:raise ValueError('Respuesta demasiado grande')
        safe=lambda v:v if v and len(v)<=512 and not any(ord(c)<32 for c in v) else None
        return r.status,{'etag':safe(r.getheader('ETag')),'last_modified':safe(r.getheader('Last-Modified'))},b''.join(chunks)
    finally:conn.close()
def tick(db,enabled,contact,state,reg_hash,now=None,fetcher=fetch,withheld=()):
    now=int(time.time() if now is None else now)
    # Transactional reservation avoids duplicate ticks, even if later connection fails.
    db.execute('BEGIN IMMEDIATE')
    sid=next_source(db,enabled,now)
    if not sid:
        db.commit();snapshot(db,enabled,reg_hash,state,withheld);return 'idle'
    row=db.execute('SELECT * FROM sources WHERE id=?',(sid,)).fetchone()
    window=nvd_window(db,now) if sid==NVD_GENERAL_ID else None
    if sid==ALT:
        a=db.execute('SELECT * FROM alt_cursor WHERE id=1').fetchone()
        window=1 if a['complete'] else a['next_page']
    if sid=='fedora-security':
        b=db.execute('SELECT * FROM bodhi_cursor WHERE id=1').fetchone()
        window=1 if b['last_head'] is None or now-b['last_head']>=DAY or b['next_page']>b['pages'] else b['next_page']
    cur=db.execute("INSERT INTO attempts(source_id,at,outcome) VALUES(?,?,'reserved')",(sid,now))
    aid=cur.lastrowid
    db.execute("UPDATE sources SET last_attempt=?,status='reserved',detail=NULL WHERE id=?",(now,sid))
    db.commit()
    status=None;outcome='error';n=0;suspend=False;coverage=None
    try:
        p=PILOTS[sid]
        etag,modified=row['etag'],row['last_modified']
        if sid=='us-cisa' and db.execute("SELECT 1 FROM proposals p JOIN catalog_current c ON c.proposal_id=p.id WHERE p.source_id='us-cisa' AND json_extract(p.reference,'$.kevMetadata') IS NULL LIMIT 1").fetchone():
            etag=modified=None
        status,headers,body=fetcher(p,contact,etag,modified,window) if window is not None else fetcher(p,contact,etag,modified)
        if status in (403,429):outcome='suspended';suspend=True
        elif status==304:outcome='not-modified'
        elif status==200:
            if p.format=='NVD_GENERAL':
                items,next_index,complete,total=nvd_page(body,p,window[2])
                coverage=f'NVD general: {next_index}/{total} resultados de ventana '+utc(window[0])+' → '+utc(window[1])+(' · ronda completada' if complete else ' · páginas pendientes según turno de proveedor')
            elif p.format=='ALT_ADVISORY':
                items,alt_complete=parse_alt(body,p,window)
                coverage=f'ALT-SA: página {window}, {len(items)} referencias públicas'+(' · recorrido completado' if alt_complete else ' · continúa según proveedor')
            elif p.format=='NVIDIA_CSV':
                records=nvidia.parse(body,int(p.keyword))
                items=[dict(descriptor(v['cveUrl'],v['cve']+' · NVIDIA '+v['bulletin'],None,p),nvidiaMetadata=v) for v in records]
                coverage=f'NVIDIA PSIRT {p.keyword}: {len(items)} fichas CVE/boletín; {sum(len(v["products"]) for v in records)} variantes de producto'
            elif p.format=='ALPINE':
                items,found,bad,no_cve=parse_alpine(body,p,report=True)
                coverage=f'SecDB: {len(items)} fichas CVE de {found} paquetes; {no_cve} sin CVE reconocidos; {bad} filas no interpretables'
                if bad:coverage+='; cobertura parcial, se conserva la instantánea anterior'
            else:items={'JSON':parse_catalog,'INDEX':parse_intel_index,'NVD':parse_nvd,'RSS':parse_rss,'RDF':parse_debian,'ALPINE':parse_alpine,'BODHI':parse_bodhi,'OESA_INDEX':parse_euler_index}[p.format](body,p)
            if p.format=='NVD':
                meta=json.loads(body);total=meta.get('totalResults');found=len(meta['vulnerabilities'])
                coverage=f'NVD: {found} de {total} coincidencias de búsqueda; {len(items)} enlaces al fabricante verificados por patrón'
                if isinstance(total,int) and total>found:coverage+='; ventana parcial, sin paginación automática'
            if p.format=='OESA_INDEX':coverage=f'openEuler OSV: {len(items)} referencias únicas de {len(json.loads(body))} filas de índice'
            if p.format=='BODHI':
                meta=json.loads(body);page=meta.get('page');pages=meta.get('pages')
                # Official paginated API. Keep a daily head page and advance history independently between head refreshes.
                if type(page)!=int or page!=window or type(pages)!=int or pages<0:raise ValueError('Bodhi paginación inválida')
                pages=max(1,pages)
                if page==1:db.execute('UPDATE bodhi_cursor SET pages=?,last_head=? WHERE id=1',(pages,now))
                else:db.execute('UPDATE bodhi_cursor SET pages=?,next_page=? WHERE id=1',(pages,page+1))
                coverage=f'Bodhi: {len(items)} referencias Fedora válidas de {len(meta["updates"])} recibidas · página {page}/{pages}; total informado: {meta.get("total","no indicado")}; histórico progresivo, no techo global'
            if p.format in CATALOG_FORMATS and (p.format!='ALPINE' or bad==0):
                # Full valid catalog, removals retained privately, no stale public listing.
                db.execute('DELETE FROM catalog_current WHERE source_id=?',(sid,))
            for v in items:
                h=digest(stable_json(v).encode('utf-8'));uid=digest((sid+'\0'+v['url']+'\0'+h).encode('utf-8'))
                c=db.execute('INSERT OR IGNORE INTO proposals(id,source_id,url,title,published,observed,reference,metadata_hash) VALUES(?,?,?,?,?,?,?,?)',(uid,sid,v['url'],v['title'],v['published'],utc(now),stable_json(v),h));n+=c.rowcount
                if p.format in CATALOG_FORMATS:db.execute('INSERT INTO catalog_current(source_id,proposal_id) VALUES(?,?)',(sid,uid))
            if p.format=='ALT_ADVISORY':db.execute('UPDATE alt_cursor SET next_page=?,complete=? WHERE id=1',(window+1,int(alt_complete)))
            if p.format in ('NVD_GENERAL','NVD'):
                from .enrichment import ingest_nvd
                ingest_nvd(db,body,now)
            if p.format=='NVD_GENERAL':
                db.execute('UPDATE nvd_cursor SET next_index=?,complete=? WHERE id=1',(next_index,int(complete)))
            if p.format=='RSS':
                from . import documents
                documents.ingest_rss(db,sid,body,items,now)
            db.execute('UPDATE sources SET etag=?,last_modified=? WHERE id=?',(headers.get('etag'),headers.get('last_modified'),sid))
            outcome='ok'
        else:outcome='http-error'
    except (OSError,ValueError,ET.ParseError,http.client.HTTPException) as exc:
        db.rollback();n=0;outcome='error';coverage=f'{type(exc).__name__} durante lectura/validación (HTTP {status or 0})'
    db.execute('UPDATE sources SET status=?,suspended=?,detail=? WHERE id=?',(outcome,int(suspend),coverage or (str(status) if status is not None else None),sid))
    db.execute('UPDATE attempts SET outcome=?,http=?,discovered=? WHERE id=?',(outcome,status,n,aid))
    db.commit();snapshot(db,enabled,reg_hash,state,withheld);return outcome
def batch(db,enabled,contact,state,reg_hash,now=None,fetcher=fetch,withheld=()):
    results=[]
    # At most one slot per provider for this round. Transactional reservations and
    # provider intervals also protect against concurrent invocation.
    count=len({provider_key(s) for s in enabled})
    if not count:
        snapshot(db,enabled,reg_hash,state,withheld);return ['idle']
    for _ in range(count):
        result=tick(db,enabled,contact,state,reg_hash,now,fetcher,withheld)
        if result=='idle':
            if not results:results.append(result)
            break
        results.append(result)
    return results
def main(argv=None):
    ap=argparse.ArgumentParser();ap.add_argument('--config',type=Path,default=DEFAULT_CONFIG);ap.add_argument('--state',type=Path,default=DEFAULT_STATE)
    sub=ap.add_subparsers(dest='cmd',required=True)
    for c in ('init','tick','status','proposals'):sub.add_parser(c)
    rp=sub.add_parser('resume');rp.add_argument('id',choices=PILOTS)
    args=ap.parse_args(argv);enabled,contact=config(args.config);_,reg_hash=verify_registry()
    with database(args.state) as db:
        if args.cmd=='tick':
            withheld=json.loads(args.config.read_text()).get('withheldUrls',[])
            from .enrichment import run as enrich_run
            for result in enrich_run(db,enabled,contact,args.state,reg_hash,withheld,prefer=True):print('enrichment',result)
            for result in batch(db,enabled,contact,args.state,reg_hash,withheld=withheld):print(result)
            for result in enrich_run(db,enabled,contact,args.state,reg_hash,withheld):print('enrichment',result)
        elif args.cmd=='proposals':
            for x in db.execute('SELECT id,source_id,reference,review FROM proposals ORDER BY observed DESC LIMIT 100'):
                print(stable_json({'id':x['id'],'sourceId':x['source_id'],'reference':json.loads(x['reference']),'review':x['review']}))
        else:
            if args.cmd=='resume':
                db.execute("UPDATE sources SET suspended=0,status='pending' WHERE id=?",(args.id,));db.commit()
            snapshot(db,enabled,reg_hash,args.state,json.loads(args.config.read_text()).get('withheldUrls',[]))
            print(json.dumps(read_status(db,enabled,reg_hash),ensure_ascii=False,indent=2))
if __name__=='__main__':main()
