"""Atomic public archive shards. Never exports local-only Debian records or raw data."""
import collections, hashlib, json, os, re, shutil, tempfile, time
from pathlib import Path
from . import archive as a
LIMIT=16*1024*1024
ROWS=10000
LICENSE="""# FOX · Archivo histórico
Aportaciones originales de OpenMinds/1wise: CC BY 4.0.
No se relicencian bases ni documentos de terceros.
Alpine SecDB: CC BY-SA 4.0, Alpine Linux Security Database; proyección factual modificada. https://secdb.alpinelinux.org/license.txt
NVD: Data from NIST's National Vulnerability Database; not endorsed or certified by NVD. https://nvd.nist.gov/developers/terms-of-use
Debian Security Tracker: índice exclusivamente local, no se exporta hasta aclarar derechos de la base masiva.
Los identificadores y campos estructurados son referencias documentales, no incidentes únicos; no se incluyen cuerpos originales.
"""
def filehash(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def export(c,root):
    root=Path(root);root.mkdir(parents=True,exist_ok=True)
    if root.is_symlink():raise ValueError('archive root symlink')
    temp=Path(tempfile.mkdtemp(prefix='.staging-',dir=root)); manifest={}
    try:
        c.execute('BEGIN')
        feeds=[dict(r) for r in c.execute("SELECT * FROM feeds WHERE source IN ('nvd','alpine') ORDER BY source,partition")]
        if not feeds:raise ValueError('no publicly exportable archive yet')
        counts=collections.Counter();shards=[]
        for f in feeds:
            folder=temp/'records'/f['source']/f['partition'];folder.mkdir(parents=True)
            i=0;n=0;size=0;out=None;path=None
            try:
                for (body,) in c.execute('SELECT body FROM records WHERE source=? AND partition=? ORDER BY id',(f['source'],f['partition'])):
                    raw=(body+'\n').encode()
                    if out is None or n>=ROWS or size+len(raw)>LIMIT:
                        if out:
                            out.close();shards.append({'file':path.relative_to(temp).as_posix(),'count':n,'sha256':filehash(path)})
                        i+=1;n=size=0;path=folder/f'{i:06d}.jsonl';out=path.open('xb')
                    out.write(raw);n+=1;size+=len(raw);counts[f['source']]+=1
                if out:
                    out.close();shards.append({'file':path.relative_to(temp).as_posix(),'count':n,'sha256':filehash(path)})
            finally:
                if out and not out.closed:out.close()
        local=c.execute("SELECT coalesce(sum(records),0) FROM feeds WHERE source='debian'").fetchone()[0]
        c.commit()
        manifest={'schema':'fox.archive-feed.v1','generatedAt':a.utc(),'recordCount':sum(counts.values()),'sourceCounts':dict(counts),'privateDebianCount':local,'partitions':feeds,'shards':shards,'sourceRights':a.SOURCES,'scope':'factual; separate from live observatory; not unique incidents'}
        (temp/'manifest.json').write_text(a.stable(manifest)+'\n')
        (temp/'LICENSE-DATA.md').write_text(LICENSE)
        paths=sorted(p for p in temp.rglob('*') if p.is_file())
        (temp/'MANIFEST.sha256').write_text(''.join(filehash(p)+'  '+p.relative_to(temp).as_posix()+'\n' for p in paths))
        verify(temp)
        temp.chmod(0o755)
        ready=root/('snapshot-'+str(time.time_ns()));os.rename(temp,ready)
        pointer=root/'.current-next';pointer.unlink(missing_ok=True);pointer.symlink_to(ready.name);os.replace(pointer,root/'current')
        # Retain previous snapshots for two days; a reader may still be publishing a prior cut.
        now=time.time()
        for p in root.glob('snapshot-*'):
            if p!=ready and not p.is_symlink() and p.is_dir() and now-p.stat().st_mtime>2*86400:shutil.rmtree(p)
        return str(ready)
    except BaseException:
        c.rollback();shutil.rmtree(temp,ignore_errors=True);raise
def verify(root):
    root=Path(root)
    paths={}
    for line in (root/'MANIFEST.sha256').read_text().splitlines():
        m=re.fullmatch(r'([0-9a-f]{64})  (manifest\.json|LICENSE-DATA\.md|records/(?:nvd|alpine)/[a-z0-9][a-z0-9.-]{0,63}/[0-9]{6}\.jsonl)',line)
        if not m or m[2] in paths:raise ValueError('manifest path')
        paths[m[2]]=m[1]
    allpaths=list(root.rglob('*'))
    if any(x.is_symlink() for x in allpaths) or {x.relative_to(root).as_posix() for x in allpaths if x.is_file() and x.name!='MANIFEST.sha256'}!=set(paths):raise ValueError('manifest file set')
    if not {'manifest.json','LICENSE-DATA.md'}<=set(paths):raise ValueError('missing manifest')
    for k,v in paths.items():
        if filehash(root/k)!=v:raise ValueError('file hash')
    d=json.loads((root/'manifest.json').read_text())
    if d['schema']!='fox.archive-feed.v1' or d['sourceRights']!=a.SOURCES:raise ValueError('schema/rights')
    counts=collections.Counter();seen=set();part_counts=collections.Counter();shardnames=set()
    for s in d['shards']:
        file=s['file']
        if file in shardnames or paths.get(file)!=s['sha256'] or not file.startswith('records/'):raise ValueError('shard')
        shardnames.add(file);_,source,part,_=file.split('/')
        if (root/file).stat().st_size>LIMIT:raise ValueError('shard size')
        n=0
        with (root/file).open(encoding='utf-8') as f:
            for line in f:
                row=json.loads(line);rowhash=row.pop('rowSha256')
                if a.sha(a.stable(row).encode())!=rowhash or row!= {k:v for k,v in a.project(row,source,part).items() if k!='rowSha256'}:raise ValueError('row')
                ident=(source,part,row['id'])
                if ident in seen:raise ValueError('duplicate')
                seen.add(ident);n+=1
        if n!=s['count'] or n==0 or n>ROWS:raise ValueError('shard count')
        counts[source]+=n;part_counts[(source,part)]+=n
    if shardnames!={x for x in paths if x.startswith('records/')} or dict(counts)!=d['sourceCounts'] or sum(counts.values())!=d['recordCount']:raise ValueError('counts')
    for f in d['partitions']:
        source,part=f['source'],f['partition']
        if source not in ('nvd','alpine') or f['records']!=part_counts.pop((source,part),0):raise ValueError('partition count')
    if part_counts:raise ValueError('unlisted partitions')
    return d
