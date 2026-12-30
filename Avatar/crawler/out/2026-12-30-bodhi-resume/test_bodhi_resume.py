import tempfile, unittest, json
from pathlib import Path
from fox_crawler import worker as w

class BodhiResume(unittest.TestCase):
    def test_legacy_cursor_and_retry(self):
        with tempfile.TemporaryDirectory() as tmp:
            st=Path(tmp); ids=['fedora-security']; reg=w.verify_registry()[1]
            with w.database(st) as db:
                db.execute("UPDATE sources SET last_attempt=100000,status='ok',detail='primera página, máximo 20' WHERE id='fedora-security'")
                db.commit()
                self.assertIsNone(w.next_source(db,ids,100659))
                self.assertEqual(w.next_source(db,ids,100660),ids[0])
                pages=[]
                def f(p,contact,etag,modified,window):
                    pages.append(window)
                    if len(pages)==2: raise TimeoutError()
                    return 200,{},json.dumps({'page':window,'pages':3,'total':3,'updates':[{'alias':'FEDORA-2026-'+str(window)*10,'type':'security','status':'stable','release':{'name':'F45'},'builds':[{'nvr':'example-1.2-3.fc45'}]}]}).encode()
                def tick(t): return w.tick(db,ids,'https://t42.pro/contacto/',st,reg,t,f)
                self.assertEqual(tick(100660),'ok')
                self.assertEqual(tick(101320),'error')
                self.assertIsNone(w.next_source(db,ids,103119))
                self.assertEqual(tick(103120),'ok')
                self.assertEqual(tick(103780),'ok')
                self.assertEqual(pages,[1,2,2,3])
                self.assertEqual(db.execute("SELECT count(*) FROM proposals WHERE source_id='fedora-security'").fetchone()[0],3)
                self.assertIsNone(w.next_source(db,ids,104440))
    def test_pause_does_not_retry(self):
        with tempfile.TemporaryDirectory() as tmp:
            with w.database(Path(tmp)) as db:
                db.execute("UPDATE sources SET last_attempt=100000,status='suspended',suspended=1 WHERE id='fedora-security'")
                db.commit()
                self.assertIsNone(w.next_source(db,['fedora-security'],200000))
