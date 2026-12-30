import json, tempfile, unittest, time
from pathlib import Path
from unittest.mock import patch
from fox_archive import archive as a, exporter as x, scheduler as s
from fox_crawler import worker as w, api
def record(source,n):
    return {'id':f'ID-{n:05d}','source':source,'year':'2026','title':f'Ref {n}','url':{'nvd':'https://nvd.nist.gov/vuln/detail/CVE-2026-1234','alpine':'https://secdb.alpinelinux.org/v3.25/main.json','debian':'https://security-tracker.debian.org/tracker/CVE-2026-1234'}[source],'date':None,'fields':{'test':'factual','refs':['CVE-2026-1111']}}
class TestArchive(unittest.TestCase):
    def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
    def tearDown(self):self.tmp.cleanup()
    def test_atomic_pagination_and_local_only(self):
        st=self.root/'archive'
        with a.db(st) as c:
            a.ingest(c,'nvd','2026',(record('nvd',i) for i in range(135)),'a'*64)
            a.ingest(c,'debian','tracker',[record('debian',1)],'b'*64)
            a.ingest(c,'alpine','v3.25.main',[record('alpine',1)],'c'*64)
            def bad():
                yield record('nvd',999)
                raise ValueError('malformed')
            with self.assertRaises(ValueError):a.ingest(c,'nvd','2026',bad(),'d'*64)
            self.assertEqual(a.query(c)['totalDistinct'],136)
            self.assertEqual(a.query(c)['localOnlyCount'],1)
            self.assertEqual(len(a.query(c,source='nvd',page=3)['entries']),35)
            self.assertEqual(a.query(c,source='alpine',q='CVE-2026-1111')['filteredCount'],1)
            self.assertEqual(a.query(c,source='debian')['entries'],[])
            self.assertEqual(a.query(c,source='debian',public=False)['entries'][0]['id'],'ID-00001')
            self.assertIn('Archivo histórico',a.render(a.query(c)))
            self.assertTrue('Debian' in a.render(a.query(c)))
            with patch.object(api,'STATE',self.root):
                self.assertEqual(json.loads(api.history_json('', '', '',1).body)['totalDistinct'],136)
                self.assertEqual(json.loads(api.history_json('debian','','',1).body)['entries'],[])
            with patch.object(x,'ROWS',50):
                # verify uses same shard page-size limit, no bound on total entries.
                folder=Path(x.export(c,st/'git'));d=x.verify(folder)
                self.assertEqual(d['sourceCounts'],{'nvd':135,'alpine':1})
                self.assertEqual(len(d['shards']),4)
                self.assertFalse((folder/'records'/'debian').exists())
                self.assertEqual(d['privateDebianCount'],1)
                p=folder/d['shards'][0]['file'];p.write_text('corrupt')
                with self.assertRaises(ValueError):x.verify(folder)
    def test_gate_and_failure_recovery(self):
        st=self.root/'live'
        with w.database(st) as c:
            s.live_schema(c)
            c.execute("UPDATE sources SET last_attempt=100000,status='ok' WHERE id='nvd-cve'");c.commit()
        self.assertFalse(s.reserve('nvd',100100,st));self.assertTrue(s.reserve('nvd',100660,st))
        with w.database(st) as c:
            self.assertIsNone(w.next_source(c,['nvd-cve'],100661))
            c.execute("UPDATE archive_provider SET status='paused' WHERE provider=?",(s.P['nvd'],));c.commit()
        self.assertFalse(s.reserve('nvd',200000,st))
        with w.database(st) as c:
            self.assertTrue(w.provider_state(c)[s.P['nvd']]['paused'])
    def test_job_progress_no_global_cap(self):
        with a.db(self.root/'archive') as c:
            opts=['2026','2025','2024']
            self.assertEqual(s.choose(c,'nvd',opts,100000),'2026')
            with c:c.execute("INSERT INTO job VALUES('nvd','2026',100000,'ok','test',NULL,NULL)")
            self.assertEqual(s.choose(c,'nvd',opts,100001),'2025')
            with c:c.execute("INSERT INTO job VALUES('nvd','2025',100000,'error','test',NULL,NULL)")
            self.assertEqual(s.choose(c,'nvd',opts,100001),'2024')
    def test_empty_old_alpine_safe(self):
        with a.db(self.root) as c:
            self.assertEqual(a.ingest(c,'alpine','v3.2.main',[],'b'*64),0)
            a.ingest(c,'alpine','v3.2.main',[record('alpine',1)],'a'*64)
            with self.assertRaises(ValueError):a.ingest(c,'alpine','v3.2.main',[],'b'*64)
            self.assertEqual(a.query(c)['totalDistinct'],1)
