import json, tempfile, unittest, hashlib
from pathlib import Path
from fox_crawler import worker as w, observatory as o, details as d
SID='fr-cert-avis'
def feed(*refs):
 return ('<rss><channel>'+''.join(f'<item><title>Fictitious notice</title><link>https://www.cert.cyber.gouv.fr/avis/{r}/</link></item>' for r in refs)+'</channel></rss>').encode()
def body(ref):
 return json.dumps({'reference':ref,'title':'Fictitious advisory','content':'Original private Markdown <script>do not render</script>','summary':'Test summary <b>literal</b>','affected_systems':[{'description':'Before the fictional update','product':{'name':'PostgreSQL','vendor':{'name':'Fictitious vendor'}}}], 'cves':[{'name':'CVE-2026-99999','url':'https://example.invalid'}],'risks':[{'description':'Fictitious risk'}],'vendor_advisories':[{'title':'Test vendor advisory','url':'https://example.invalid/patch'}]}).encode()
class Details(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.state=Path(self.t.name);self.ids=[SID];self.contact='https://fox.malapinta.es/';self.reg=w.verify_registry()[1];self.calls=[]
  self.ref1='CERTFR-2026-AVI-9001';self.ref2='CERTFR-2026-AVI-9002'
 def tearDown(self):self.t.cleanup()
 def seed(self,db):
  self.assertEqual(w.tick(db,self.ids,self.contact,self.state,self.reg,100000,lambda *a:(200,{},feed(self.ref1,self.ref2))),'ok')
 def fetcher(self,ref,*args):
  self.calls.append(ref);return 200,{},body(ref)
 def pub(self):return json.loads((self.state/'public/observatorio.json').read_text())
 def test_enrich_existing_with_bounded_cadence(self):
  with w.database(self.state) as db:
   self.seed(db)
   self.assertEqual(d.tick(db,self.ids,self.contact,self.state,self.reg,now=100000+w.PROVIDER_INTERVAL-1,fetcher=self.fetcher),'detail-wait')
   self.assertEqual(d.tick(db,self.ids,self.contact,self.state,self.reg,now=100000+w.PROVIDER_INTERVAL,fetcher=self.fetcher),'detail-ok')
   self.assertEqual(d.tick(db,self.ids,self.contact,self.state,self.reg,now=100000+w.PROVIDER_INTERVAL+max(d.INTERVAL,w.PROVIDER_INTERVAL)-1,fetcher=self.fetcher),'detail-wait')
   self.assertEqual(d.tick(db,self.ids,self.contact,self.state,self.reg,now=100000+w.PROVIDER_INTERVAL+max(d.INTERVAL,w.PROVIDER_INTERVAL),fetcher=self.fetcher),'detail-ok')
   self.assertEqual(len(self.calls),2)
   self.assertEqual(self.pub()['enrichedCount'],2)
   self.assertEqual(o.query(self.pub())['tagCounts']['bases-de-datos'],2)
   self.assertNotIn('Original private Markdown',json.dumps(self.pub()))
   row=db.execute('SELECT * FROM advisory_details WHERE reference=?',(self.ref1,)).fetchone()
   self.assertEqual(row['raw'],body(self.ref1))
   self.assertEqual(row['raw_sha256'],hashlib.sha256(row['raw']).hexdigest())
   item=self.pub()['entries'][0]
   rendered=o.render(self.pub(),ficha=item['id'])
   self.assertIn('CVE-2026-99999',rendered);self.assertIn('&lt;b&gt;literal&lt;/b&gt;',rendered);self.assertNotIn('<script>',rendered)
 def test_403_suspends_and_disabled(self):
  with w.database(self.state) as db:
   self.seed(db)
   self.assertEqual(d.tick(db,[],self.contact,self.state,self.reg,now=100000+w.PROVIDER_INTERVAL,fetcher=self.fetcher),'detail-disabled')
   self.assertEqual(d.tick(db,self.ids,self.contact,self.state,self.reg,now=100000+w.PROVIDER_INTERVAL,fetcher=lambda *a:(429,{},b'')),'detail-suspended')
   self.assertEqual(d.tick(db,self.ids,self.contact,self.state,self.reg,now=200000,fetcher=self.fetcher),'detail-suspended')
   self.assertEqual(db.execute('SELECT suspended FROM sources WHERE id=?',(SID,)).fetchone()[0],1)
   self.assertEqual(len(self.calls),0)
 def test_bad_ref_and_mismatched_payload(self):
  self.assertIsNone(d.reference('https://cert.cyber.gouv.fr/avis/TEST-ABC/'))
  self.assertIsNone(d.reference('https://evil.invalid/avis/'+self.ref1+'/'))
  with w.database(self.state) as db:
   self.seed(db)
   self.assertEqual(d.tick(db,self.ids,self.contact,self.state,self.reg,now=100000+w.PROVIDER_INTERVAL,fetcher=lambda *a:(200,{},body('CERTFR-2026-AVI-9999'))),'detail-error')
   self.assertEqual(self.pub()['enrichedCount'],0)
 def test_withholding(self):
  with w.database(self.state) as db:
   self.seed(db)
   skip='https://cert.cyber.gouv.fr/avis/'+self.ref2+'/'
   self.assertEqual(d.tick(db,self.ids,self.contact,self.state,self.reg,withheld=[skip],now=100000+w.PROVIDER_INTERVAL,fetcher=self.fetcher),'detail-ok')
   self.assertEqual(self.calls,[self.ref1])
   self.assertEqual(self.pub()['totalDistinct'],1)
