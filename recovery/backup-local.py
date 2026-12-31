#!/usr/bin/env python3
"""Private backup of the two FOX services on Camelot. No network, no Git writes.
Run as root. Restore into a staging directory, never blindly over production.
"""
from pathlib import Path
import datetime as dt, hashlib, json, os, pwd, re, shutil, sqlite3, subprocess, tarfile, tempfile, time
if os.geteuid()!=0:raise SystemExit('Ejecutar como root')
os.umask(0o077)
work_volume=Path('/srv')
if not work_volume.is_dir() or work_volume.stat().st_dev==Path('/').stat().st_dev:
    raise SystemExit('/srv no está en un sistema de archivos separado de root; copia abortada')
base=work_volume/'fox-recovery'
if base.is_symlink():raise SystemExit('Destino de copia inesperado: enlace simbólico')
base.mkdir(parents=True,exist_ok=True);base.chmod(0o700)
stamp=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
inventory=[]
EXPECTED_DBS=tuple(map(Path,('/var/lib/fox-ask-jeeves/state.sqlite','/var/lib/fox-ask-jeeves/archive/records.sqlite','/var/lib/fox-guild/guild.sqlite')))
OPTIONAL_CACHE=Path('/var/lib/fox-ask-jeeves/reference-cache.sqlite')
def effective_path(unit,key,default=None):
    pid=subprocess.check_output(['systemctl','show',unit,'-p','MainPID','--value'],text=True).strip()
    if not pid.isdigit() or int(pid)==0:raise ValueError(f'{unit}: no proceso activo; no se puede confirmar la ruta')
    raw=Path(f'/proc/{pid}/environ').read_bytes().split(b'\0')
    values=[x.split(b'=',1)[1].decode() for x in raw if x.startswith(key.encode()+b'=')]
    if len(values)>1:raise ValueError(f'{unit}: configuración ambigua')
    value=values[0] if values else default
    if not value or not Path(value).is_absolute():raise ValueError(f'{unit}: ruta no comprobada')
    return Path(value)
def require_db_paths():
    state=effective_path('fox-ask-jeeves-api','FOX_STATE','/var/lib/fox-ask-jeeves')
    guild=effective_path('fox-guild','GUILD_DB')
    actual=(state/'state.sqlite',state/'archive/records.sqlite',guild)
    if actual!=EXPECTED_DBS:raise ValueError('Rutas efectivas diferentes: revisar configuración antes de certificar la copia')
    if any(not p.is_file() or p.is_symlink() for p in actual):raise ValueError('Falta una base obligatoria o es un enlace simbólico')
    return actual
def publisher_units():
    operator=os.environ.get('SUDO_USER','')
    if not operator or operator=='root':raise ValueError('Ejecutar con sudo desde la cuenta del publicador Git')
    root=Path(pwd.getpwnam(operator).pw_dir)/'.config/systemd/user'
    units=tuple(root/name for name in ('fox-git-publish.service','fox-git-publish.timer'))
    units+=tuple(root/'fox-git-publish.service.d'/n for n in ('95-storage.conf','96-edition.conf') if (root/'fox-git-publish.service.d'/n).exists())
    if any(not p.is_file() or p.is_symlink() or p.resolve()!=p for p in units):raise ValueError('Faltan unidades regulares del publicador de usuario; revisar ubicación')
    return units
def storage_mount_units():
    operator=os.environ.get('SUDO_USER','')
    home=Path(pwd.getpwnam(operator).pw_dir)
    paths=(Path('/var/lib/fox-ask-jeeves'),home/'fox-observatorio-data')
    units=[]
    for path in paths:
        if subprocess.run(['mountpoint','-q',str(path)],check=False).returncode==0:
            unit=subprocess.check_output(['systemd-escape','-p','--suffix=mount',str(path)],text=True).strip()
            f=Path('/etc/systemd/system')/unit
            if not f.is_file():raise ValueError('Falta unidad de montaje persistente: '+unit)
            units.append(f)
    return tuple(units)
def verify_members(tar,paths):
    for path in paths:
        if not tar.getmember(str(path).lstrip('/')).isfile():raise ValueError('Miembro obligatorio no regular: '+str(path))
    manifest=tar.extractfile('INVENTORY.json')
    if manifest is None:raise ValueError('missing inventory')
    data=json.load(manifest)
    if set(data['requiredSqlite'])!=set(map(str,EXPECTED_DBS)):raise ValueError('Inventario SQLite incompleto')
    if not all(str(path)+' (SQLite online backup verified)' in data['paths'] for path in EXPECTED_DBS):raise ValueError('No se acreditaron las tres SQLite')
    if OPTIONAL_CACHE in paths:
        if data.get('referenceCache')!='verified' or str(OPTIONAL_CACHE)+' (SQLite online backup verified)' not in data['paths']:raise ValueError('Caché de referencias no acreditada')
    elif data.get('referenceCache')!='not-initialized':raise ValueError('Estado de caché indeterminado')
    if not set(map(str,paths)).issubset(set(data['requiredMembers'])):raise ValueError('Inventario de miembros incompleto')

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
    if not src.is_file():raise FileNotFoundError(str(src))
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
databases=require_db_paths()
publisher=publisher_units()
required_units=tuple(Path('/etc/systemd/system')/name for name in ('fox-ask-jeeves-api.service','fox-guild.service','fox-history-tick.service','fox-history-tick.timer','fox-history-export.timer','fox-history-tags.timer','fox-git-export.timer','fox-reference-index.service','fox-reference-index.timer','fox-reference-cache.service','fox-reference-cache.timer','fox-bugzilla-cache.service','fox-bugzilla-cache.timer'))
for unit in required_units:
    if not unit.is_file():raise FileNotFoundError(str(unit))
mount_units=storage_mount_units()
# Cache is authoritative queued state; derived graph index can be rebuilt.
if OPTIONAL_CACHE.is_symlink():raise ValueError('Caché de referencias: enlace inesperado')
cache_exists=OPTIONAL_CACHE.exists()
if cache_exists and not OPTIONAL_CACHE.is_file():raise ValueError('Caché de referencias no regular')
cached=(OPTIONAL_CACHE,) if cache_exists else ()
required_members=(*databases,*cached,*publisher,*required_units,*mount_units)
with tempfile.TemporaryDirectory(prefix='.fox-private-',dir=base) as tmp:
    stage=Path(tmp)/'tree';stage.mkdir()
    for path in ('/etc/fox-ask-jeeves','/opt/fox-ask-jeeves/0.2.0','/opt/fox-guild/production','/srv/www/fox.malapinta.es/guild-native-current','/usr/local/sbin/fox-noc'):
        copy_path(path,stage)
    # Explicit service scope; excludes unrelated servers and the user's home/private SSH keys.
    units=Path('/etc/systemd/system')
    for p in sorted(units.iterdir()):
        if re.fullmatch(r'fox-(?:ask-jeeves-(?:api|tick)|history-(?:tick|export|tags)|reference-(?:index|cache)|bugzilla-cache|git-export|noc-models|guild)(?:\.service(?:\.d)?|\.timer)',p.name):
            if p.is_symlink():
                # Include the unit file contents, not a dangling package link.
                d=stage/p.relative_to('/');d.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,d,follow_symlinks=True);inventory.append(str(p))
            else:copy_path(p,stage)
    for p in Path('/etc/nginx/conf.d').glob('*.conf'):
        if re.search(r'(?m)^\s*server_name\s+[^;\n]*(?:fox\.ask-jeeves\.pro|fox\.malapinta\.es)(?=\s|;)',p.read_text(errors='replace')):
            copy_path(p,stage)
    for path in mount_units:copy_path(path,stage)
    for path in publisher:copy_path(path,stage)
    for name in (*databases,*cached):sqlite_copy(name,stage)
    if not cache_exists and OPTIONAL_CACHE.exists():raise ValueError('Caché inicializada durante copia; repetir')
    for path in required_members:
        if not (stage/path.relative_to('/')).is_file():raise ValueError('Falta miembro obligatorio: '+str(path))
    # No raw temporary downloads; Git public snapshots are regenerated from the data branch.
    (stage/'INVENTORY.json').write_text(json.dumps({'generatedAt':stamp,'paths':inventory,'requiredSqlite':list(map(str,databases)),'referenceCache':'verified' if cache_exists else 'not-initialized','requiredMembers':list(map(str,required_members)),'note':'PRIVATE; TLS certificates, SSH keys, operator Git checkout and unrelated services excluded. Restore TLS and host-specific prerequisites separately.'},ensure_ascii=False,indent=2)+'\n')
    out=base/f'FOX-private-{stamp}.tar.gz'
    fd=os.open(out,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600);os.close(fd)
    try:
        with tarfile.open(out,'w:gz') as tar:
            for x in sorted(stage.iterdir()):tar.add(x,arcname=x.name,recursive=True)
        with tarfile.open(out,'r:gz') as tar:
            verify_members(tar,required_members)
        with out.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
        h=out.with_suffix(out.suffix+'.sha256')
        h.write_text(f'{sha}  {out.name}\n')
        print('COPIA PRIVADA VERIFICADA:',out)
        print('Tres SQLite y unidades del publicador incluidas; restauración integral aún no ensayada.')
        print('Caché solicitudes CWE/Bugzilla:', 'SQLite verificada' if cache_exists else 'aún no inicializada; no se acredita')
        print('Índice derivado de referencias: regenerable, no incluido.')
        print('Conservar cifrada fuera de Camelot; no subir a Git.')
    except BaseException:
        out.unlink(missing_ok=True);raise
