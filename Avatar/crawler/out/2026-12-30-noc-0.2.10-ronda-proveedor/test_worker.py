import json, tempfile, unittest, xml.etree.ElementTree as E
from pathlib import Path
from fox_crawler import worker as w
RSS=b'''<?xml version="1.0"?><rss version="2.0"><channel><title>TEST</title>
<item><title>Test documentaire fictif</title><link>https://cert.cyber.gouv.fr/avis/CERTFR-TEST-AVI-001/</link><pubDate>Mon, 28 Dec 2026 12:00:00 GMT</pubDate><description>Do not ingest this body</description></item>
<item><title>Ignored</title><link>https://example.invalid/not-a-source</link></item>
</channel></rss>'''
class Worker(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.state=Path(self.t.name);self.ids=['fr-cert-avis','fr-cert-recommandations'];self.contact='https://fox.malapinta.es/';self.reg=w.verify_registry()[1];self.calls=[]
 def tearDown(self):self.t.cleanup()
 def ok(self,p,c,e,l):
  self.calls.append((p.channel,e,l));return 200,{'etag':'"one"','last_modified':None},RSS
 def step(self,db,ts,fn=None,ids=None):return w.tick(db,self.ids if ids is None else ids,self.contact,self.state,self.reg,ts,fn or self.ok)
 def test_disabled_no_fetch(self):
  with w.database(self.state) as db:
   self.assertEqual(self.step(db,100000,ids=[]),'idle');self.assertEqual(self.calls,[])
   self.assertEqual(json.loads((self.state/'public/status.json').read_text())['enabledSources'],0)
 def test_schedule_daily_and_conditional(self):
  with w.database(self.state) as db:
   ts=100000
   self.assertEqual(self.step(db,ts),'ok')
   self.assertEqual(self.step(db,ts+w.PROVIDER_INTERVAL-1),'idle')
   self.assertEqual(self.step(db,ts+w.PROVIDER_INTERVAL),'ok')
   self.assertEqual(self.step(db,ts+86399),'idle')
   self.assertEqual(self.step(db,ts+86400),'ok')
   self.assertEqual(len(self.calls),3);self.assertIsNone(self.calls[0][1]);self.assertEqual(self.calls[2][1],'"one"')
   rows=db.execute('SELECT * FROM proposals').fetchall();self.assertEqual(len(rows),2)
   self.assertTrue(all('description' not in x['reference'] and x['review']=='pending_review' for x in rows))
   self.assertEqual((self.state/'state.sqlite').stat().st_mode&0o777,0o600)
 def test_suspend_403_429(self):
  for code in (403,429):
   with tempfile.TemporaryDirectory() as t:
    st=Path(t)
    with w.database(st) as db:
     fn=lambda *a:(code,{},b'')
     self.assertEqual(w.tick(db,[self.ids[0]],self.contact,st,self.reg,100000,fn),'suspended')
     self.assertEqual(w.tick(db,[self.ids[0]],self.contact,st,self.reg,200000,fn),'idle')
 def test_304_preserves_queue(self):
  with w.database(self.state) as db:
   self.assertEqual(self.step(db,100000,ids=[self.ids[0]]),'ok')
   self.assertEqual(self.step(db,186400,lambda *a:(304,{},b''),[self.ids[0]]),'not-modified')
   self.assertEqual(db.execute('SELECT count(*) FROM proposals').fetchone()[0],1)
 def test_malformed_and_dtd(self):
  with self.assertRaises(ValueError):w.parse_rss(b'<!DOCTYPE rss [<!ENTITY x "hello">]><rss><channel/></rss>',w.PILOTS[self.ids[0]])
  with self.assertRaises(ValueError):w.parse_rss(b'<html/>',w.PILOTS[self.ids[0]])
 def test_config_rejects_unapproved(self):
  c=self.state/'c.json';c.write_text(json.dumps({'schemaVersion':1,'contactUrl':self.contact,'enabledSources':['es-ccn-cert']}))
  with self.assertRaises(ValueError):w.config(c)
 def test_hardware_registry_has_only_documented_adapters(self):
  rows,_=w.verify_registry()
  self.assertEqual(len(rows),31)
  for sid in ('amd-security','arm-security','oracle-security-alerts','mongodb-security-bulletins'):
   self.assertIn(sid,rows);self.assertEqual(w.PILOTS[sid].format,'NVD')
   self.assertEqual(w.PILOTS[sid].channel,'https://services.nvd.nist.gov/rest/json/cves/2.0')
  self.assertEqual(w.PILOTS['intel-security'].format,'INDEX')
  self.assertNotIn('redhat-security-data',w.PILOTS)
 def test_no_external_urls_or_body(self):
  rows=w.parse_rss(RSS,w.PILOTS[self.ids[0]]);self.assertEqual(len(rows),1)
  self.assertNotIn('description',rows[0]);self.assertEqual(rows[0]['lang'],'fr')
  self.assertIsNone(w.valid_link('http://cert.cyber.gouv.fr/avis/X/'))
  self.assertIsNone(w.valid_link('https://cert.cyber.gouv.fr/avis/X/?redirect=bad'))
 def test_no_duplicate_after_failure(self):
  with w.database(self.state) as db:
   self.assertEqual(self.step(db,100000,lambda *a:(_ for _ in ()).throw(OSError()),[self.ids[0]]),'error')
   self.assertEqual(self.step(db,100001,ids=[self.ids[0]]),'idle')
if __name__=='__main__':unittest.main()
