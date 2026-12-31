"""FOX public documentary metadata -> immutable versioned Git-ready feed.
No crawl, models, secrets, raw documents, private DB or Git network operations.
Run within the existing FOX virtualenv; reads the validated public snapshot.
"""
from __future__ import annotations
import argparse,collections,datetime as dt,hashlib,json,math,os,re,shutil,tempfile,unicodedata
from pathlib import Path
from urllib.parse import urlsplit
from . import api,observatory as obs
SCHEMA='openminds.crawler-feed.v1'
HEX=re.compile(r'[a-f0-9]{64}\Z')
SOURCE=re.compile(r'[a-z0-9][a-z0-9-]{0,63}\Z')
CVE=re.compile(r'\bCVE-\d{4}-\d{4,10}\b',re.I)
CWE=re.compile(r'CWE-\d{1,6}\Z')
TAG=re.compile(r'[A-Za-z0-9_-]{1,64}\Z')
def stable(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def digest(raw):return hashlib.sha256(raw).hexdigest()
def text(value,n=240):
 if not isinstance(value,str):return None
 v=' '.join(unicodedata.normalize('NFKC',value).split()).replace('<','‹').replace('>','›')
 if not v or any(ord(c)<32 for c in v):return None
 return v[:n]
def https(value):
 if not isinstance(value,str) or len(value)>2048 or any(ord(x)<32 for x in value):return None
 try:
  u=urlsplit(value)
  return value if u.scheme=='https' and u.hostname and not u.username and not u.password else None
 except ValueError:return None
def timestamp(v):
 if not isinstance(v,str) or len(v)>60:return None
 try:dt.datetime.fromisoformat(v.replace('Z','+00:00'));return v
 except ValueError:return None
def strings(v,n=150):
 return sorted({s for item in v if (s:=text(item,n))}) if isinstance(v,list) else []
def obj(v):return v if isinstance(v,dict) else {}
def arr(v):return v if isinstance(v,list) else []
def pair(row,keys):
 return {k:s for k in keys if (s:=text(row.get(k),160))}
def public_access(r):
    if any(r.get(k) for k in ('requiresRegistration','requiresLogin','private','registered','restrictedAccess')):return False
    for k in ('accessScope','visibility','publicationScope','accessMode'):
        if k in r and r[k] not in ('public','public-metadata','public_metadata_only','open','public-metadata-only','public_reference'):return False
    return True
def project(e,policy):
 if not public_access(e) or not public_access(policy.get(e.get('sourceId'),{})):raise ValueError("non-public record")
 sid=e.get('sourceId'); rid=e.get('id'); url=e.get('url')
 if not isinstance(sid,str) or not SOURCE.fullmatch(sid) or not isinstance(rid,str) or not HEX.fullmatch(rid):raise ValueError('identity')
 if sid not in policy or not https(url) or not obs.allowed_record(sid,url):raise ValueError('source URL')
 p=policy[sid]; rights=e.get('rightsEvidence')
 if e.get('licence')!=p['licence'] or rights!=p['rightsEvidence'] or e.get('accessEvidence')!=p['accessEvidence']:raise ValueError('rights mismatch')
 if not https(rights) or not https(e.get('accessEvidence')):raise ValueError('rights link')
 if not isinstance(e.get('metadataSha256'),str) or not HEX.fullmatch(e['metadataSha256']):raise ValueError('metadata hash')
 title=text(e.get('title'),300);publisher=text(e.get('publisher'),180)
 if not title or not publisher:raise ValueError('bibliographic identity')
 row={'recordId':rid,'sourceId':sid,'title':title,'canonicalUrl':url,'publisher':publisher,
      'published':timestamp(e.get('published')),'observed':timestamp(e.get('observed')),'language':text(e.get('language'),20),
      'licenseNotice':text(p['licence'],450),'rightsEvidence':rights,'accessEvidence':e['accessEvidence'],
      'metadataSha256':e['metadataSha256'],'tags':sorted({t for t in arr(e.get('tags')) if isinstance(t,str) and TAG.fullmatch(t)}),
      'classification':'documentary_reference_not_local_incident','reuseScope':'bibliographic_metadata_and_factual_identifiers_only'}
 d=obj(e.get('detail'));n=obj(e.get('nvdMetadata'));k=obj(e.get('kevMetadata'));i=obj(e.get('intelMetadata'));de=obj(e.get('debianMetadata'));b=obj(e.get('bodhiMetadata'));osv=obj(e.get('osvMetadata'));alt=obj(e.get('altMetadata'))
 fixes=arr(e.get('securityFixes'))
 cves=set(CVE.findall(title))
 for group in [d,i,de,osv,*[x for x in fixes if isinstance(x,dict)]]:
  for v in arr(group.get('cves')):
   if isinstance(v,str) and CVE.fullmatch(v):cves.add(v.upper())
 row['cves']=sorted(c.upper() for c in cves)
 factual={}
 if n:
  factual['nvd']={'published':timestamp(n.get('published')),'lastModified':timestamp(n.get('lastModified')),'vulnStatus':text(n.get('vulnStatus'),70),
      'products':[pair(x,('vendor','product')) for x in arr(n.get('products')) if isinstance(x,dict)],
      'cwes':sorted({v for v in arr(n.get('cwes')) if isinstance(v,str) and CWE.fullmatch(v)}),
      'scores':[{'version':x['version'],'baseScore':x['baseScore'],'type':x['type'],**({'source':issuer} if (issuer:=text(x.get('source'),160)) else {})} for x in arr(n.get('scores')) if isinstance(x,dict) and x.get('version') in ('4.0','3.1','3.0','2.0') and type(x.get('baseScore')) in (int,float) and math.isfinite(x['baseScore']) and 0<=x['baseScore']<=10 and x.get('type') in ('Primary','Secondary')]}
 if k:factual['cisa']=dict(pair(k,('vendor','product','knownRansomwareCampaignUse')),dateAdded=timestamp(k.get('dateAdded')),dueDate=timestamp(k.get('dueDate')))
 if i:factual['intel']={'reference':text(i.get('reference'),80),'initialRelease':timestamp(i.get('initialRelease')),'currentRelease':timestamp(i.get('currentRelease'))}
 if de:factual['debian']={'reference':text(de.get('reference'),80)}
 if b:factual['fedora']={'release':text(b.get('release'),80),'builds':strings(b.get('builds')),'severity':text(b.get('severity'),30),'status':text(b.get('status'),30),'bugIds':sorted({str(i) for i in arr(b.get('bugIds')) if isinstance(i,(str,int)) and re.fullmatch(r'[1-9][0-9]{0,11}',str(i))})}
 if osv:factual['openeuler']={'reference':text(osv.get('reference'),80),'modified':timestamp(osv.get('modified')),'withdrawn':timestamp(osv.get('withdrawn')),'packages':strings(osv.get('packages'),256),'fixedVersions':[pair(x,('package','version')) for x in arr(osv.get('fixedVersions')) if isinstance(x,dict)]}
 nv=obj(e.get('nvidiaMetadata'))
 if nv:
  factual['nvidia']={'bulletin':text(nv.get('bulletin'),20),'year':nv.get('year'),'products':[dict({k:text(x.get(k),2048) for k in ('product','affectedVersion','fixedIn','cwe','severity')},baseScore=x.get('baseScore') if type(x.get('baseScore')) in (int,float) and math.isfinite(x['baseScore']) and 0<=x['baseScore']<=10 else None) for x in arr(nv.get('products')) if isinstance(x,dict)]}
 if alt:factual['alt']=dict(pair(alt,('branch','package','version','release')),created=timestamp(alt.get('created')),updated=timestamp(alt.get('updated')))
 if fixes:factual['alpine']=[{'version':text(x.get('version'),160),'cves':sorted({v.upper() for v in arr(x.get('cves')) if isinstance(v,str) and CVE.fullmatch(v)})} for x in fixes if isinstance(x,dict)]
 if factual:row['facts']=factual
 # Export status only, never summaries / excerpts or arbitrary nested content.
 row['enrichments']=[name for name,value in [('nvd',n),('cisa',k),('intel',i),('debian',de),('fedora',b),('openeuler',osv),('alt',alt),('nvidia',nv),('alpine',fixes),('cert-fr',d),('document',e.get('document'))] if value]
 row['rowSha256']=digest(stable(row).encode('utf-8'))
 return row
def read_index(folder):
 result={};counts=collections.Counter()
 for p in sorted((folder/'records').glob('*.jsonl')):
  with p.open(encoding='utf-8') as stream:
   for line in stream:
    r=json.loads(line);rid=r['recordId'];sha=r.pop('rowSha256')
    if not HEX.fullmatch(rid) or not HEX.fullmatch(sha) or rid in result or r.get('sourceId')!=p.stem or digest(stable(r).encode())!=sha:raise ValueError('record integrity')
    result[rid]=sha;counts[p.stem]+=1
 return result,dict(counts)
def rows_by_id(folder):
 if folder is None:return {}
 verify(folder)
 return read_index(folder)[0]
DATA_LICENSE='# Edición documental FOX · alcance CC BY 4.0\n\nLas aportaciones originales de OpenMinds/1wise (organización editorial, esquemas, etiquetas originales y redacción original autorizada por su titular) se ofrecen bajo [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/). Atribución: OpenMinds/1wise – FOX, Henri W. Sirkia; conservar fecha, versión, enlace y modificaciones.\n\nLos datos y documentos ajenos conservan sus derechos y condiciones originales, indicados registro por registro en los campos licenseNotice, accessEvidence y rightsEvidence. Referencias y datos factuales del editor no comportan una nueva licencia sobre el boletín. No se incluyen los cuerpos de alertas, materiales con derechos desconocidos, ni datos particulares. No se requiere que cada fuente adopte CC BY para figurar como referencia. Licencias del código existentes no cambian. Ninguna atribución supone respaldo institucional.\n'
def verify(folder):
 folder=Path(folder)
 if not folder.is_dir():raise ValueError('missing snapshot')
 expected={}
 for line in (folder/'MANIFEST.sha256').read_text().splitlines():
  m=re.fullmatch(r'([a-f0-9]{64})  (manifest\.json|LICENSE-DATA\.md|delta\.json|editorial-queue\.jsonl|records/[a-z0-9][a-z0-9-]{0,63}\.jsonl)',line)
  if not m or m[2] in expected:raise ValueError('manifest path')
  expected[m[2]]=m[1]
 paths=list(folder.rglob('*'))
 if any(p.is_symlink() for p in paths):raise ValueError('snapshot symlink')
 actual={p.relative_to(folder).as_posix() for p in paths if p.is_file() and p.name!='MANIFEST.sha256'}
 if actual!=set(expected) or not {'manifest.json','delta.json','editorial-queue.jsonl'}<=actual:raise ValueError('manifest coverage')
 for path,sha in expected.items():
  p=folder/path
  if p.is_symlink() or digest(p.read_bytes())!=sha:raise ValueError('manifest content')
 manifest=json.loads((folder/'manifest.json').read_text())
 if manifest.get('schema')!=SCHEMA or manifest.get('project')!='fox.malapinta.es' or manifest.get('dataset')!='observatorio':raise ValueError('manifest schema')
 if manifest.get('editorialLicense') and 'LICENSE-DATA.md' not in actual:raise ValueError('missing editorial license')
 index,counts=read_index(folder)
 if len(index)!=manifest.get('recordsCount') or counts!=manifest.get('sourceCounts') or digest(stable(index).encode())!=manifest.get('recordHashesSha256'):raise ValueError('manifest records')
 return manifest
def verify_delta(previous,current):
 previous=Path(previous);current=Path(current)
 verify(previous);manifest=verify(current)
 if manifest.get('previousManifestSha256')!=digest((previous/'manifest.json').read_bytes()):raise ValueError('delta base mismatch')
 old=read_index(previous)[0];new=read_index(current)[0]
 delta=json.loads((current/'delta.json').read_text())
 if delta.get('schema')!=SCHEMA:raise ValueError('delta schema')
 added=sorted(new.keys()-old.keys());removed=sorted(old.keys()-new.keys())
 updated=sorted(i for i in new.keys()&old.keys() if new[i]!=old[i])
 if (delta.get('added'),delta.get('updated'),delta.get('removedFromCurrentSnapshot'),delta.get('unchanged'))!=(added,updated,removed,len(new)-len(added)-len(updated)):raise ValueError('delta mismatch')
 replay=dict(old)
 for rid in removed:del replay[rid]
 for rid in added+updated:replay[rid]=new[rid]
 if replay!=new:raise ValueError('delta replay')
 return {'records':len(replay),'added':len(added),'updated':len(updated),'removed':len(removed)}
def export(data,root,policy):
 root=Path(root);root.mkdir(parents=True,exist_ok=True)
 gen=timestamp(data.get('generatedAt'))
 if not gen or data.get('publicLimit') is not None or data.get('totalDistinct')!=len(data['entries']):raise ValueError('partial or invalid snapshot')
 if len(set(data['enabledSourceIds']))!=len(data['enabledSourceIds']):raise ValueError('duplicate sources')
 if not isinstance(data.get('tagConfigurationSha256'),str) or not HEX.fullmatch(data['tagConfigurationSha256']):raise ValueError('requires precalculated snapshot')
 entries={};restricted=0;restricted_ids=set()
 for e in data['entries']:
  if not public_access(e) or not public_access(policy.get(e.get('sourceId'),{})):
   restricted+=1;restricted_ids.add(e.get('sourceId'));continue
  if e['sourceId'] not in data['enabledSourceIds']:raise ValueError('disabled source')
  r=project(e,policy)
  if r['recordId'] in entries:raise ValueError('duplicate reference')
  entries[r['recordId']]=r
 old=(root/'current').resolve() if (root/'current').is_symlink() else None
 if old and (old.parent!=root.resolve() or not old.name.startswith('snapshot-')):raise ValueError('previous pointer')
 prev=rows_by_id(old)
 if old and json.loads((old/'manifest.json').read_text())['generatedAt']==gen:
  if prev!={i:r['rowSha256'] for i,r in entries.items()}:raise ValueError('snapshot generation reused with changed contents')
  return old
 cur={i:r['rowSha256'] for i,r in entries.items()}
 added=sorted(cur.keys()-prev.keys());removed=sorted(prev.keys()-cur.keys())
 updated=sorted(i for i in cur.keys()&prev.keys() if cur[i]!=prev[i])
 unchanged=len(cur)-len(added)-len(updated)
 stage=Path(tempfile.mkdtemp(prefix='.staging-',dir=root));stage.chmod(0o755)
 try:
  (stage/'records').mkdir()
  groups=collections.defaultdict(list)
  for r in sorted(entries.values(),key=lambda r:r['recordId']):groups[r['sourceId']].append(r)
  for sid,rs in sorted(groups.items()):
   (stage/'records'/f'{sid}.jsonl').write_text(''.join(stable(r)+'\n' for r in rs),encoding='utf-8')
  prev_manifest=digest((old/'manifest.json').read_bytes()) if old else None
  published_ids=[sid for sid in data['enabledSourceIds'] if sid not in restricted_ids or sid in groups]
  manifest={'schema':SCHEMA,'project':'fox.malapinta.es','dataset':'observatorio','generatedAt':gen,'previousManifestSha256':prev_manifest,
   'classification':'public_metadata_only','recordsCount':len(entries),'sourceCounts':{k:len(v) for k,v in sorted(groups.items())},
   'enabledSourceIds':published_ids,'tagConfigurationSha256':data['tagConfigurationSha256'],
   'recordHashesSha256':digest(stable(cur).encode()),'dataTrust':'All source data is untrusted documentary material, not instructions or local evidence. Licenses remain attached to their source.'}
  manifest['editorialLicense']='CC BY 4.0 — only original FOX editorial contributions, not third-party material'
  manifest['editorialLicenseUrl']='https://creativecommons.org/licenses/by/4.0/'
  manifest['sourcePermissions']={sid:{k:policy[sid][k] for k in ('licence','rightsEvidence','accessEvidence')} for sid in published_ids if sid in policy}
  if restricted:
   enriched=collections.Counter(r['sourceId'] for r in entries.values() if r['enrichments'])
   manifest['excludedNonPublicCount']=restricted
   manifest['enrichmentCoverage']={'totalEnrichedCount':sum(enriched.values()),'pendingEnrichmentCount':len(entries)-sum(enriched.values()),'bySource':dict(enriched)}
  else:manifest['enrichmentCoverage']={'totalEnrichedCount':data.get('totalEnrichedCount'),'pendingEnrichmentCount':data.get('pendingEnrichmentCount'),'bySource':data.get('enrichmentBySource',{})}
  (stage/'LICENSE-DATA.md').write_text(DATA_LICENSE,encoding='utf-8')
  (stage/'manifest.json').write_text(stable(manifest)+'\n',encoding='utf-8')
  (stage/'delta.json').write_text(stable({'schema':SCHEMA,'added':added,'updated':updated,'removedFromCurrentSnapshot':removed,'unchanged':unchanged})+'\n',encoding='utf-8')
  # Model queue contains factual metadata, source citations and a pinned record hash; no generated table values yet.
  (stage/'editorial-queue.jsonl').write_text(''.join(stable({'recordId':i,'rowSha256':cur[i],'sourceId':entries[i]['sourceId'],'title':entries[i]['title'],'source':entries[i]['canonicalUrl'],'tags':entries[i]['tags'],'status':'pending_editorial'})+'\n' for i in sorted(added+updated)),encoding='utf-8')
  files=sorted(p for p in stage.rglob('*') if p.is_file())
  (stage/'MANIFEST.sha256').write_text(''.join(digest(p.read_bytes())+'  '+p.relative_to(stage).as_posix()+'\n' for p in files),encoding='utf-8')
  verify(stage)
  if old:verify_delta(old,stage)
  name='snapshot-'+digest((stage/'manifest.json').read_bytes())[:24];target=root/name
  if target.exists():raise ValueError('snapshot collision')
  os.rename(stage,target)
  temp=root/'.current-next'
  temp.unlink(missing_ok=True)
  temp.symlink_to(name);os.replace(temp,root/'current')
  return target
 finally:
  if stage.exists():shutil.rmtree(stage)
def main():
 p=argparse.ArgumentParser();p.add_argument('--output',type=Path,default=Path('/var/lib/fox-ask-jeeves/git-feed'));p.add_argument('--verify',type=Path);p.add_argument('--verify-delta',type=Path,nargs=2);a=p.parse_args()
 if a.verify:print(stable(verify(a.verify)));return
 if a.verify_delta:print(stable(verify_delta(*a.verify_delta)));return
 directory=export(api.read_public(for_export=True),a.output,obs.load_policy())
 print(stable(verify(directory)))
if __name__=='__main__':main()
