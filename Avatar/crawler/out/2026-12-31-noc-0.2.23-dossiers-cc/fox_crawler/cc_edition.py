"""Opt-in CC source edition of already validated, public Git projections.
No login, raw documents or changes to source licences. No inferences from license text.
"""
from __future__ import annotations
from collections import Counter
from pathlib import Path
import argparse, hashlib, json, re, shutil
from . import git_feed as g, observatory as obs
from fox_archive import archive, exporter

# Exact editor policy IDs and evidence checked in FOX's documentary register.
# Source-level CC scope only; permissions of third-party embedded text are not inferred.
CC={
 'us-cisa':('CC0 1.0','https://github.com/cisagov/kev-data/blob/develop/LICENSE','CC0-1.0'),
 'eu-cert':('CC BY 4.0','https://www.cert.europa.eu/legal-notice','CC-BY-4.0'),
 'eu-cert-security-advisories':('CC BY 4.0','https://cert.europa.eu/legal-notice','CC-BY-4.0'),
 'eu-cert-security-guidance':('CC BY 4.0','https://cert.europa.eu/legal-notice','CC-BY-4.0'),
 'eu-cert-threat-intelligence':('CC BY 4.0','https://cert.europa.eu/legal-notice','CC-BY-4.0'),
 'redhat-security-data':('CC BY 4.0','https://access.redhat.com/security/data','CC-BY-4.0'),
 'alpine-main':('CC BY-SA 4.0 · proyección factual de Alpine SecDB','https://secdb.alpinelinux.org/license.txt','CC-BY-SA-4.0'),
 'alpine-community':('CC BY-SA 4.0 · proyección factual de Alpine SecDB','https://secdb.alpinelinux.org/license.txt','CC-BY-SA-4.0'),
 'openeuler-osv':('CC BY 4.0 · openEuler; excepciones de terceros','https://repo.openeuler.org/security/data/osv/License.txt','CC-BY-4.0'),
}
SCHEMA='fox.cc-edition.v1'
LICENSE="""# FOX · edición documental CC
Selección de fuentes con licencia CC abierta documentada (CC0, CC BY o CC BY-SA).
Los registros conservan sus avisos y enlaces de derechos originales, incluida la
atribución y las excepciones de terceros. No se afirma una licencia única para
la base ni para los textos de los documentos. Las aportaciones originales FOX
son CC BY 4.0. La proyección de Alpine conserva CC BY-SA 4.0.
No se incluyen cuerpos de informes ni material de acceso registrado.
"""
def permitted(sid,license_notice,evidence):
    return sid in CC and (license_notice,evidence)==CC[sid][:2]
def allowed_current(r):
    return (g.public_access(r) and r.get('classification')=='documentary_reference_not_local_incident'
            and r.get('reuseScope')=='bibliographic_metadata_and_factual_identifiers_only'
            and permitted(r.get('sourceId'),r.get('licenseNotice'),r.get('rightsEvidence'))
            and obs.allowed_record(r['sourceId'],r.get('canonicalUrl','')))
def allowed_archive(r):
    return (g.public_access(r) and r.get('scope')=='documentary_reference_not_local_incident'
        and r.get('source')=='alpine' and r.get('license')=='CC BY-SA 4.0'
        and r.get('rightsEvidence')=='https://secdb.alpinelinux.org/license.txt')
def hashfile(p):return exporter.filehash(p)
def validate_row(r,kind):
    sha=r.get('rowSha256');row={k:v for k,v in r.items() if k!='rowSha256'}
    if g.digest(g.stable(row).encode('utf-8'))!=sha:raise ValueError('row hash')
    if kind=='observatorio':
        if not allowed_current(r):raise ValueError('non-CC or non-public record')
        # Only projected public bibliographic / factual fields, not raw document bodies.
        if set(r)-{'recordId','sourceId','title','canonicalUrl','publisher','published','observed','language','licenseNotice','rightsEvidence','accessEvidence','metadataSha256','tags','classification','reuseScope','cves','facts','enrichments','rowSha256'}:raise ValueError('unexpected record fields')
    elif not allowed_archive(r) or archive.project(row,'alpine',row['partition'])!=r:raise ValueError('archive rights or projection')
def safe_rel(path):
    return re.fullmatch(r'(?:observatorio/records/[a-z0-9-]+\.jsonl|archivo/records/alpine/[a-z0-9.-]+/[0-9]{6}\.jsonl)',path) is not None
def verify(root):
    root=Path(root);m=json.loads((root/'manifest.json').read_text())
    if m.get('schema')!=SCHEMA:raise ValueError('CC edition schema')
    files={}
    for line in (root/'MANIFEST.sha256').read_text().splitlines():
        match=re.fullmatch(r'([0-9a-f]{64})  (.+)',line)
        if not match:raise ValueError('manifest line')
        h,p=match.groups()
        if (p not in ('manifest.json','LICENSE-DATA.md') and not safe_rel(p)) or p in files:raise ValueError('manifest path')
        files[p]=h
    paths=list(root.rglob('*'))
    if any(p.is_symlink() for p in paths) or {p.relative_to(root).as_posix() for p in paths if p.is_file() and p.name!='MANIFEST.sha256'}!=set(files):raise ValueError('manifest coverage')
    if not {'manifest.json','LICENSE-DATA.md'}<=set(files):raise ValueError('manifest missing')
    counts={'observatorio':Counter(),'archivo':Counter()};seen=set()
    for rel,h in files.items():
        path=root/rel
        if hashfile(path)!=h:raise ValueError('file hash')
        if not safe_rel(rel):continue
        corpus=rel.split('/')[0]
        with path.open(encoding='utf-8') as stream:
            for line in stream:
                row=json.loads(line);validate_row(row,corpus)
                source=row['sourceId'] if corpus=='observatorio' else row['source']
                rid=(corpus,row['recordId']) if corpus=='observatorio' else (corpus,source,row['partition'],row['id'])
                if rid in seen:raise ValueError('duplicate')
                seen.add(rid)
                if corpus=='observatorio' and path.stem!=source or corpus=='archivo' and rel.split('/')[3]!=row['partition']:raise ValueError('file identity')
                counts[corpus][source]+=1
    if {k:dict(v) for k,v in counts.items()}!=m['sourceCounts'] or {k:sum(v.values()) for k,v in counts.items()}!=m['recordsCount']:raise ValueError('count mismatch')
    if m.get('sourceLicenses')!={sid:CC[sid][2] for sid in counts['observatorio']} or m.get('archiveLicense')!=('CC-BY-SA-4.0' if counts['archivo'] else None):raise ValueError('licence manifest mismatch')
    return m
def build(current,historical,out):
    current=Path(current);out=Path(out)
    if out.exists():raise ValueError('output exists; use an empty new directory')
    live=g.verify(current);hist=exporter.verify(historical) if historical else None
    counts={'observatorio':Counter(),'archivo':Counter()}
    out.mkdir(parents=True)
    try:
        for path in sorted((current/'records').glob('*.jsonl')):
            sid=path.stem;pol=live.get('sourcePermissions',{}).get(sid,{})
            if not permitted(sid,pol.get('licence'),pol.get('rightsEvidence')):continue
            dst=out/'observatorio'/'records'/path.name;written=0
            dst.parent.mkdir(parents=True,exist_ok=True)
            with path.open(encoding='utf-8') as src,dst.open('x',encoding='utf-8') as target:
                for line in src:
                    row=json.loads(line)
                    if not allowed_current(row):continue
                    validate_row(row,'observatorio')
                    target.write(g.stable(row)+'\n');written+=1
            if not written:dst.unlink()
            if written:counts['observatorio'][sid]+=written
        if hist:
            for shard in hist['shards']:
                rel=shard['file']
                if not rel.startswith('records/alpine/'):continue
                src=Path(historical)/rel;dst=out/'archivo'/rel
                with src.open(encoding='utf-8') as stream:
                    for line in stream:validate_row(json.loads(line),'archivo')
                dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dst)
                counts['archivo']['alpine']+=shard['count']
        m={'schema':SCHEMA,'scope':'strict-listed-CC-source-public-metadata-only','sourceCounts':{k:dict(v) for k,v in counts.items()},
           'recordsCount':{k:sum(v.values()) for k,v in counts.items()},
           'upstream':{'observatorio':{'generatedAt':live['generatedAt'],'manifestSha256':hashfile(current/'manifest.json')},
                       'archivo':{'generatedAt':hist['generatedAt'],'manifestSha256':hashfile(Path(historical)/'manifest.json')} if hist else None},
           'sourceLicenses':{k:CC[k][2] for k in counts['observatorio']},'archiveLicense':'CC-BY-SA-4.0' if counts['archivo'] else None,
           'note':'No sumar corpus; pueden solaparse. No se incluyen informes originales ni registros privados. CC de fuente, no relicencia.'}
        (out/'manifest.json').write_text(g.stable(m)+'\n');(out/'LICENSE-DATA.md').write_text(LICENSE)
        paths=sorted(p for p in out.rglob('*') if p.is_file())
        (out/'MANIFEST.sha256').write_text(''.join(hashfile(p)+'  '+p.relative_to(out).as_posix()+'\n' for p in paths))
        return verify(out)
    except BaseException:shutil.rmtree(out,ignore_errors=True);raise
def main():
    p=argparse.ArgumentParser();p.add_argument('--observatory',type=Path);p.add_argument('--archive',type=Path);p.add_argument('--output',type=Path);p.add_argument('--verify',type=Path);a=p.parse_args()
    if a.verify:print(g.stable(verify(a.verify)));return
    if not a.observatory or not a.output:p.error('--observatory and --output required')
    print(g.stable(build(a.observatory,a.archive,a.output)))
if __name__=='__main__':main()
