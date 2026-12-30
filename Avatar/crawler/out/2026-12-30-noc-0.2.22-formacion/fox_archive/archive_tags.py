"""Derived, generation-scoped archive tags. No change to source facts or export hashes."""
from collections import Counter
import hashlib, json, re
from fox_crawler import tag_engine
VERSION='archive-tags-1'
BATCH=3000
def fingerprint():
    return hashlib.sha256((VERSION+':'+tag_engine.registry()[2]).encode()).hexdigest()
def schema(c):
    c.executescript("""
    CREATE TABLE IF NOT EXISTS archive_tag_progress(source TEXT NOT NULL,partition TEXT NOT NULL,fingerprint TEXT NOT NULL,last_id TEXT,done INTEGER NOT NULL,indexed INTEGER NOT NULL,PRIMARY KEY(source,partition));
    CREATE TABLE IF NOT EXISTS archive_record_tags(source TEXT NOT NULL,partition TEXT NOT NULL,id TEXT NOT NULL,tag TEXT NOT NULL,PRIMARY KEY(source,partition,id,tag));
    CREATE INDEX IF NOT EXISTS archive_tag_lookup ON archive_record_tags(tag,source,partition,id);
    CREATE TABLE IF NOT EXISTS archive_tag_counts(source TEXT NOT NULL,partition TEXT NOT NULL,year TEXT NOT NULL,tag TEXT NOT NULL,n INTEGER NOT NULL,PRIMARY KEY(source,partition,year,tag));
    """)
def available(c):
    return c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='archive_tag_progress'").fetchone() is not None
def labels():return tag_engine.registry()[0]['labels']
def classify(r):
    source=r['source'];f=r['fields'];title=r['title']
    sid={'nvd':'nvd-cve','alpine':'alpine-community' if r['partition'].endswith('.community') else 'alpine-main','debian':'debian-dsa'}[source]
    existing={'conjunto-datos','procedencia','derechos','observado','archivo-historico'}
    if source=='nvd':existing.update(('nvd','cve','datos','riesgos','monitorizacion'))
    elif source=='alpine':existing.update(('alpine','linux','sistemas','mantenimiento','gestion-parches'))
    else:existing.update(('debian','linux','sistemas','mantenimiento','gestion-parches'))
    if f.get('cwe'):existing.add('cwe')
    if f.get('cvss'):existing.add('cvss')
    for cvss in f.get('cvss') or () :
        if isinstance(cvss,dict):
            t={'CRITICAL':'severidad-critica','HIGH':'severidad-alta','MEDIUM':'severidad-media','LOW':'severidad-baja','NONE':'severidad-ninguna'}.get(cvss.get('severity'))
            if t:existing.add(t)
    if f.get('fixedVersions') or f.get('releases'):existing.add('paquetes')
    has_cve=source=='nvd' or bool(f.get('cve') or f.get('cves'))
    affected=' '.join([str(f.get('package',''))]+[str(p.get(k,'')) for p in f.get('products',[]) if isinstance(p,dict) for k in ('vendor','product')])
    fields={'title':title,'affected':affected,'hasCve':has_cve}
    return sorted(set(tag_engine.classify('observatorio',existing,fields,[sid],True,channel='JSON')['tags']) & labels().keys())
def clear(c,s,p):
    c.execute('DELETE FROM archive_record_tags WHERE source=? AND partition=?',(s,p))
    c.execute('DELETE FROM archive_tag_counts WHERE source=? AND partition=?',(s,p))
    c.execute('DELETE FROM archive_tag_progress WHERE source=? AND partition=?',(s,p))
def add(c,r,counts):
    tags=classify(r)
    c.executemany('INSERT INTO archive_record_tags VALUES(?,?,?,?)',[(r['source'],r['partition'],r['id'],t) for t in tags])
    counts.update((r['year'],t) for t in tags)
def flush(c,s,p,counts):
    c.executemany("""INSERT INTO archive_tag_counts VALUES(?,?,?,?,?)
        ON CONFLICT(source,partition,year,tag) DO UPDATE SET n=n+excluded.n""",
        [(s,p,y,t,n) for (y,t),n in counts.items()])
def finish(c,s,p,count):
    c.execute('INSERT OR REPLACE INTO archive_tag_progress VALUES(?,?,?,NULL,1,?)',(s,p,fingerprint(),count))
def backfill(c,limit=BATCH):
    """One partition, bounded rows in a transaction; no web-side writes."""
    if type(limit)!=int or not 1<=limit<=BATCH:raise ValueError('tag backfill limit')
    fp=fingerprint()
    with c:
        c.execute('BEGIN IMMEDIATE')
        p=c.execute("""SELECT f.source,f.partition,v.last_id,v.indexed,v.fingerprint
             FROM feeds f LEFT JOIN archive_tag_progress v USING(source,partition)
             WHERE v.fingerprint IS NULL OR v.fingerprint!=? OR v.done=0
             ORDER BY CASE WHEN f.source='debian' THEN 1 ELSE 0 END,f.source,f.partition LIMIT 1""",(fp,)).fetchone()
        if p is None:return 0
        source,part,last,indexed,old=p
        if old!=fp:
            clear(c,source,part);last=None;indexed=0
        sql='SELECT id,body FROM records WHERE source=? AND partition=?'
        args=[source,part]
        if last is not None:sql+=' AND id>?';args.append(last)
        rows=c.execute(sql+' ORDER BY id LIMIT ?',(*args,limit)).fetchall()
        counts=Counter()
        for row in rows:add(c,json.loads(row['body']),counts)
        flush(c,source,part,counts)
        last=rows[-1]['id'] if rows else last
        c.execute('INSERT OR REPLACE INTO archive_tag_progress VALUES(?,?,?,?,?,?)',(source,part,fp,last,int(len(rows)<limit),indexed+len(rows)))
        return len(rows)
def scope(c,source='',year='',public=True):
    if not available(c):return {},0
    fp=fingerprint()
    wh=['v.fingerprint=?'];args=[fp]
    if public:wh.append("t.source IN ('nvd','alpine')")
    if source:wh.append('t.source=?');args.append(source)
    if year:wh.append('t.year=?');args.append(year)
    q='SELECT t.tag,SUM(t.n) AS n FROM archive_tag_counts t JOIN archive_tag_progress v USING(source,partition) WHERE '+' AND '.join(wh)+' GROUP BY t.tag ORDER BY n DESC,t.tag'
    counts={r[0]:r[1] for r in c.execute(q,args)}
    # Partition-level index coverage, independent of year/search filters.
    wh=['fingerprint=?'];args=[fp]
    if public:wh.append("source IN ('nvd','alpine')")
    if source:wh.append('source=?');args.append(source)
    indexed=c.execute('SELECT COALESCE(SUM(indexed),0) FROM archive_tag_progress WHERE '+' AND '.join(wh),args).fetchone()[0]
    return counts,indexed
def page_tags(c,entries):
    if not available(c):return entries
    fp=fingerprint()
    for r in entries:
        r['tags']=[x[0] for x in c.execute("""SELECT t.tag FROM archive_record_tags t JOIN archive_tag_progress v USING(source,partition) WHERE t.source=? AND t.partition=? AND t.id=? AND v.fingerprint=? ORDER BY t.tag""",(r['source'],r['partition'],r['id'],fp))]
    return entries

def main():
    from . import archive
    with archive.db() as c:
        print('archive-tags:',backfill(c),flush=True)

if __name__=='__main__':
    main()
