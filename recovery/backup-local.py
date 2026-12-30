#!/usr/bin/env python3
"""Private backup of the two FOX services on Camelot. No network, no Git writes.
Run as root. Restore into a staging directory, never blindly over production.
"""
from pathlib import Path
import datetime as dt, hashlib, json, os, re, shutil, sqlite3, tarfile, tempfile, time
if os.geteuid()!=0:raise SystemExit('Ejecutar como root')
os.umask(0o077)
base=Path('/var/backups/fox-recovery')
base.mkdir(parents=True,exist_ok=True);base.chmod(0o700)
stamp=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
inventory=[]
def listed(src):
    return src.exists() or src.is_symlink()
def ignore(path,names):
    return {n for n in names if n in ('.git','.venv','node_modules','__pycache__') or n.endswith('.pyc')}
def copy_path(src,stage):
    src=Path(src)
    if not listed(src):return
    name=src.relative_to('/')
    dst=stage/name;dst.parent.mkdir(parents=True,exist_ok=True)
    if src.is_symlink():
        # Keep the active link and include its target only if it belongs to this project.
        actual=src.resolve(strict=True)
        if not (actual.is_relative_to('/opt/fox-guild') or actual.is_relative_to('/srv/www/fox.malapinta.es') or actual.is_relative_to('/opt/fox-ask-jeeves')):raise ValueError('unexpected active symlink')
        dst.symlink_to(os.readlink(src));copy_path(actual,stage)
    elif src.is_dir():shutil.copytree(src,dst,symlinks=True,ignore=ignore,dirs_exist_ok=True)
    elif src.is_file():shutil.copy2(src,dst,follow_symlinks=False)
    inventory.append(str(src))
def sqlite_copy(src,stage):
    src=Path(src)
    if not src.is_file():return
    if src.is_symlink():raise ValueError('unexpected SQLite symlink')
    dst=stage/src.relative_to('/');dst.parent.mkdir(parents=True,exist_ok=True)
    start=time.monotonic()
    def progress(status,remaining,total):
        if time.monotonic()-start>300:raise TimeoutError('SQLite backup deadline')
    with sqlite3.connect(src.resolve().as_uri()+'?mode=ro',uri=True,timeout=30) as old,sqlite3.connect(dst) as new:
        old.backup(new,pages=256,sleep=.05,progress=progress)
        if new.execute('PRAGMA quick_check').fetchone()[0]!='ok':raise ValueError('SQLite backup damaged')
    dst.chmod(0o600)
    inventory.append(str(src)+' (SQLite online backup verified)')
with tempfile.TemporaryDirectory(prefix='.fox-private-',dir=base) as tmp:
    stage=Path(tmp)/'tree';stage.mkdir()
    for path in ('/etc/fox-ask-jeeves','/opt/fox-ask-jeeves/0.2.0','/opt/fox-guild/production','/srv/www/fox.malapinta.es/guild-native-current','/usr/local/sbin/fox-noc'):
        copy_path(path,stage)
    # Explicit service scope; excludes unrelated servers and the user's home/private SSH keys.
    units=Path('/etc/systemd/system')
    for p in sorted(units.iterdir()):
        if re.fullmatch(r'fox-(?:ask-jeeves-(?:api|tick)|history-(?:tick|export|tags)|git-export|noc-models|guild)(?:\.service(?:\.d)?|\.timer)',p.name):
            if p.is_symlink():
                # Include the unit file contents, not a dangling package link.
                d=stage/p.relative_to('/');d.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,d,follow_symlinks=True);inventory.append(str(p))
            else:copy_path(p,stage)
    for p in Path('/etc/nginx/conf.d').glob('*.conf'):
        if re.search(r'(?m)^\s*server_name\s+[^;\n]*(?:fox\.ask-jeeves\.pro|fox\.malapinta\.es)(?=\s|;)',p.read_text(errors='replace')):
            copy_path(p,stage)
    for name in ('/var/lib/fox-ask-jeeves/state.sqlite','/var/lib/fox-ask-jeeves/archive/records.sqlite','/var/lib/fox-guild/guild.sqlite'):
        sqlite_copy(name,stage)
    # No raw temporary downloads; Git public snapshots are regenerated from the data branch.
    (stage/'INVENTORY.json').write_text(json.dumps({'generatedAt':stamp,'paths':inventory,'note':'PRIVATE; TLS certificates, SSH keys, operator Git checkout and unrelated services excluded. Restore TLS and host-specific prerequisites separately.'},ensure_ascii=False,indent=2)+'\n')
    out=base/f'FOX-private-{stamp}.tar.gz'
    fd=os.open(out,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600);os.close(fd)
    try:
        with tarfile.open(out,'w:gz') as tar:
            for x in sorted(stage.iterdir()):tar.add(x,arcname=x.name,recursive=True)
        with tarfile.open(out,'r:gz') as tar:
            if not any(m.name=='INVENTORY.json' for m in tar):raise ValueError('missing inventory')
        with out.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
        h=out.with_suffix(out.suffix+'.sha256')
        h.write_text(f'{sha}  {out.name}\n')
        print('COPIA PRIVADA VERIFICADA:',out)
        print('Conservar cifrada fuera de Camelot; no subir a Git.')
    except BaseException:
        out.unlink(missing_ok=True);raise
