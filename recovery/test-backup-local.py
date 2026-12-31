import pathlib, tempfile, sqlite3, subprocess, sys, tarfile, json, hashlib
source=pathlib.Path(__file__).with_name('backup-local.py').read_text()
with tempfile.TemporaryDirectory() as d:
    base=pathlib.Path(d)
    fs=base/'host'; fs.mkdir()
    paths=['/var/lib/fox-ask-jeeves/state.sqlite','/var/lib/fox-ask-jeeves/archive/records.sqlite','/var/lib/fox-guild/guild.sqlite']
    units=['fox-ask-jeeves-api.service','fox-guild.service','fox-history-tick.service','fox-history-tick.timer','fox-history-export.timer','fox-history-tags.timer','fox-git-export.timer','fox-reference-index.service','fox-reference-index.timer','fox-reference-cache.service','fox-reference-cache.timer','fox-bugzilla-cache.service','fox-bugzilla-cache.timer']
    for pos,name in enumerate(paths):
        p=fs/name.lstrip('/');p.parent.mkdir(parents=True,exist_ok=True)
        with sqlite3.connect(p) as c:c.execute('create table example(n int)');c.execute('insert into example values(?)',(pos,))
    for name in units:
        p=fs/'etc/systemd/system'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text('[Unit]\nDescription=fixture\n')
    pub=fs/'home/operator/.config/systemd/user';pub.mkdir(parents=True)
    for name in ['fox-git-publish.service','fox-git-publish.timer']:(pub/name).write_text('[Unit]\nDescription=fixture\n')
    for name in ['/etc/nginx/conf.d','/opt/fox-ask-jeeves/0.2.0','/opt/fox-guild/production','/srv/www/fox.malapinta.es/guild-native-current']:
        (fs/name.lstrip('/')).mkdir(parents=True,exist_ok=True)
    s=source.replace("if os.geteuid()!=0:raise SystemExit('Ejecutar como root')","")
    s=s.replace("if not work_volume.is_dir() or work_volume.stat().st_dev==Path('/').stat().st_dev:\n    raise SystemExit('/srv no está en un sistema de archivos separado de root; copia abortada')","# mount check simulated in fixture")
    s=s.replace("Path('/srv')",f"Path({str(fs/'srv')!r})")
    for prefix in ['/var/lib/fox-ask-jeeves','/var/lib/fox-guild','/etc/fox-ask-jeeves','/etc/systemd/system','/etc/nginx/conf.d','/opt/fox-ask-jeeves','/opt/fox-guild','/srv/www/fox.malapinta.es','/usr/local/sbin/fox-noc']:
        s=s.replace(prefix,str(fs)+prefix)
    mounts=tuple(fs/'etc/systemd/system'/n for n in ('var-lib-fox.mount','home-enki-fox.mount'))
    for m in mounts:m.write_text('[Mount]\nWhat=fixture\n')
    s=s.replace('mount_units=storage_mount_units()',f'mount_units=tuple(Path(p) for p in {list(map(str,mounts))!r})')
    s=s.replace('databases=require_db_paths()', 'databases=EXPECTED_DBS\nif any(not p.is_file() for p in databases):raise ValueError("missing")').replace('publisher=publisher_units()',f"publisher=tuple(Path({str(pub)!r})/name for name in ('fox-git-publish.service','fox-git-publish.timer'))")
    f=base/'test.py';f.write_text(s)
    p=subprocess.run([sys.executable,str(f)],capture_output=True,text=True);print(p.stdout,p.stderr);assert p.returncode==0
    backup=next((fs/'srv/fox-recovery').glob('*.tar.gz'))
    with tarfile.open(backup) as t:
        inv=json.load(t.extractfile('INVENTORY.json'));assert len(inv['requiredSqlite'])==3;assert len(inv['requiredMembers'])==20;assert inv['referenceCache']=='not-initialized'
        for path in inv['requiredMembers']:assert t.getmember(path.lstrip('/')).isfile()
    assert hashlib.sha256(backup.read_bytes()).hexdigest()==backup.with_suffix('.gz.sha256').read_text().split()[0]
    backup.with_suffix('.gz.sha256').unlink();backup.unlink()
    cache=fs/'var/lib/fox-ask-jeeves/reference-cache.sqlite'
    with sqlite3.connect(cache) as c:c.execute('create table cwe(ref text)');c.execute("insert into cwe values('CWE-252')")
    p=subprocess.run([sys.executable,str(f)],capture_output=True,text=True);assert p.returncode==0,p.stderr
    backup=next((fs/'srv/fox-recovery').glob('*.tar.gz'))
    with tarfile.open(backup) as t:
        inv=json.load(t.extractfile('INVENTORY.json'));assert inv['referenceCache']=='verified';assert len(inv['requiredMembers'])==21
        assert t.getmember(str(cache).lstrip('/')).isfile()
    (fs/paths[0].lstrip('/')).unlink()
    p=subprocess.run([sys.executable,str(f)],capture_output=True,text=True);assert p.returncode!=0;assert 'COPIA PRIVADA VERIFICADA' not in p.stdout
    print('Fixture: 3 core DB, optional cache absent/present, 2 user units, 13 system units, hash; missing DB fails.')
