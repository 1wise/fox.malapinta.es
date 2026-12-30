import tempfile,unittest,json
from pathlib import Path
from fox_crawler import worker as w,details as d
class Round(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.state=Path(self.t.name);self.reg=w.verify_registry()[1];self.calls=[]
 def tearDown(self):self.t.cleanup()
 def fetch(self,p,*args):
  self.calls.append(p.channel);return 304,{},b''
 def batch(self,db,ids=[sid for sid in w.PILOTS if not sid.startswith("nvidia-psirt-")],now=100000,fetch=None):
  return w.batch(db,ids,'https://t42.pro/contacto/',self.state,self.reg,now,fetch or self.fetch)
 def test_parallel_groups_sequential_requests(self):
  with w.database(self.state) as db:
   self.assertEqual(self.batch(db),['not-modified']*11)
   self.assertEqual(len(self.calls),11);self.assertEqual(len({w.provider_key(r['source_id']) for r in db.execute('SELECT source_id FROM attempts')}),11)
   self.assertEqual(self.batch(db,now=100659),['idle'])
   self.assertEqual(len(self.calls),11)
   self.batch(db,now=100660);self.batch(db,now=101320);self.batch(db,now=101980);self.batch(db,now=102640);self.batch(db,now=103300)
   self.assertEqual(len(self.calls),22)
   self.assertEqual(db.execute('SELECT count(DISTINCT source_id) FROM attempts').fetchone()[0],22)
   self.assertEqual(self.batch(db,now=103960),['idle'])
 def test_provider_suspend_no_sibling(self):
  with w.database(self.state) as db:
   ids=['amd-security','arm-security','eff']
   def f(p,*a):
    self.calls.append(p.channel)
    return (429,{},b'') if p.format=='NVD' else (304,{},b'')
   self.assertEqual(self.batch(db,ids,fetch=f),['suspended','not-modified'])
   self.assertEqual(self.batch(db,ids,now=100660,fetch=f),['idle'])
   self.assertEqual(self.batch(db,ids,now=186400,fetch=f),['not-modified'])
   self.assertTrue(w.provider_state(db)['services.nvd.nist.gov']['paused'])
 def test_persistent_detail_budget(self):
  with w.database(self.state) as db:
   d.schema(db)
   db.execute("INSERT INTO detail_attempts(reference,at,outcome) VALUES('TEST',100000,'reserved')");db.commit()
   self.assertIsNone(w.next_source(db,['fr-cert-avis','fr-cert-recommandations'],100659))
   self.assertIsNotNone(w.next_source(db,['fr-cert-avis','fr-cert-recommandations'],100660))
   self.assertEqual(w.next_source(db,['eff'],100001),'eff')
 def test_other_provider_does_not_block_details(self):
  with w.database(self.state) as db:
   d.schema(db)
   db.execute("UPDATE sources SET last_attempt=?,status='ok' WHERE id='eff'",(100000,));db.commit()
   self.assertEqual(w.provider_gate(db,'fr-cert-avis',100001),'ready')
 def test_grouped_github(self):
  self.assertEqual(w.provider_key('us-cisa'),w.provider_key('intel-security'))
if __name__=='__main__':unittest.main()
