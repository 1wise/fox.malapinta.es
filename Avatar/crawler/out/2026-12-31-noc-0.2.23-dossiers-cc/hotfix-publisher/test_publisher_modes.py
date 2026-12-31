"""Local Git fixture: both must not lose valid ordinary cut if CC fails."""
import os,sys,tempfile,subprocess,unittest
from pathlib import Path
from fox_crawler import git_feed as g,observatory as o
from fox_archive import archive,exporter
ROOT=Path(__file__).resolve().parent.parent
class PublisherModes(unittest.TestCase):
 def test_modes_and_fallback(self):
  with tempfile.TemporaryDirectory() as d:
   t=Path(d);repo=t/'remote.git';co=t/'checkout';state=t/'state';base=t/'base'
   def run(*args,env=None):return subprocess.run(args,check=True,capture_output=True,text=True,env=env)
   run('git','init','--bare',str(repo));run('git','clone',str(repo),str(co))
   run('git','-C',str(co),'switch','-c','datos/fox-observatorio')
   run('git','-C',str(co),'config','user.email','test@example.invalid');run('git','-C',str(co),'config','user.name','test')
   run('git','-C',str(co),'commit','--allow-empty','-m','initial');run('git','-C',str(co),'push','origin','HEAD')
   base.mkdir()
   for a in ['fox_crawler','fox_archive','data','dist']:(base/a).symlink_to(ROOT/a,target_is_directory=True)
   (base/'.venv/bin').mkdir(parents=True)
   py=base/'.venv/bin/python';py.write_text(f'#!/bin/bash\nif [[ "${{FAIL_CC:-0}}" == 1 && "$*" == *fox_crawler.cc_edition* ]];then exit 17;fi\nexec {sys.executable!r} "$@"\n');py.chmod(0o755)
   # Local rsync emulation solely for this temporary fixture; no network.
   binpath=t/'bin';binpath.mkdir();rsync=binpath/'rsync';rsync.write_text(f'#!{sys.executable}\nimport sys,shutil,pathlib\nsrc,dst=map(pathlib.Path,sys.argv[-2:]);assert str(dst).startswith({str(t)!r});shutil.rmtree(dst,ignore_errors=True);shutil.copytree(src,dst)\n');rsync.chmod(0o755)
   s=(ROOT/'bin/fox-publish-feed').read_text().replace('/var/lib/fox-ask-jeeves',str(state)).replace('/opt/fox-ask-jeeves/0.2.0',str(base)).replace('git@github.com:1wise/fox.malapinta.es.git|',str(repo)+'|',1)
   script=t/'publish';script.write_text(s);script.chmod(0o755)
   sid='eu-cert-security-guidance';p=o.load_policy()[sid]
   def cut(i):
    row={'sourceId':sid,'id':f'{i:064x}','url':'https://cert.europa.eu/publications/security-guidance/2026-001/','title':f'fixture {i}','publisher':'fixture','published':'2026-12-30','observed':'2026-12-30T13:00:00+00:00','language':'en','licence':p['licence'],'rightsEvidence':p['rightsEvidence'],'accessEvidence':p['accessEvidence'],'metadataSha256':'a'*64,'tags':['sistemas']}
    data={'entries':[row],'generatedAt':f'2026-12-31T08:00:0{i}+00:00','totalDistinct':1,'publicLimit':None,'enabledSourceIds':[sid],'tagConfigurationSha256':'b'*64}
    g.export(data,state/'git-feed',o.load_policy())
   with archive.db(state/'archive') as c:
    row={'id':'test','source':'alpine','year':'2026','title':'fixture','url':'https://secdb.alpinelinux.org/v3.25/main.json','date':None,'fields':{}}
    archive.ingest(c,'alpine','v3.25.main',[row],'a'*64)
    exporter.export(c,state/'archive/git')
   env=dict(os.environ,PATH=str(binpath)+':'+os.environ['PATH'],FOX_GIT_EDITION='both')
   cut(1);first=run(str(script),str(co),'--publish',env=env);self.assertIn('EDICIÓN CC VERIFICADA',first.stdout)
   cc=co/'feeds/fox-cc/current/manifest.json';previous=cc.read_bytes()
   archive_link=state/'archive/git/current';target=archive_link.readlink();archive_link.unlink()
   cut(2);out=run(str(script),str(co),'--publish',env=env)
   self.assertIn('CC_OMITIDA',out.stderr);self.assertEqual(cc.read_bytes(),previous)
   obs=co/'feeds/fox-observatorio/current/manifest.json'
   self.assertIn('08:00:02',obs.read_text())
   archive_link.symlink_to(target)
   cut(3);out=run(str(script),str(co),'--publish',env=dict(env,FAIL_CC='1'))
   self.assertIn('CC_OMITIDA',out.stderr);self.assertEqual(cc.read_bytes(),previous);self.assertIn('08:00:03',obs.read_text())
   # CC-only creates only its separate new cut, does not stage the ordinary folder.
   cut(4);out=run(str(script),str(co),'--publish',env=dict(env,FOX_GIT_EDITION='cc-only'))
   self.assertIn('EDICIÓN CC VERIFICADA',out.stdout);self.assertIn('08:00:03',obs.read_text());self.assertIn(b'08:00:04',cc.read_bytes())
   self.assertEqual(run('git','-C',str(co),'status','--porcelain').stdout,'')
