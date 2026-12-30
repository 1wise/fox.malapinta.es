import unittest,tempfile
from pathlib import Path
from fox_crawler import worker as w,observatory as o,enrichment as e
class CounterTests(unittest.TestCase):
 def test_unique(self):
  d=[{'sourceId':'us-cisa','nvdMetadata':{'vulnStatus':'Analyzed'},'kevMetadata':{'vendor':'Sample'}},{'sourceId':'fr-cert-avis','detail':{'x':1}},{'sourceId':'eff','document':{'x':1}},{'sourceId':'intel-security'}]
  c=o.enrichment_counts(d)
  self.assertEqual(c['totalEnrichedCount'],3)
  self.assertEqual(c['pendingEnrichmentCount'],1)
  self.assertEqual(c['enrichmentBySource'],{'us-cisa':1,'fr-cert-avis':1,'eff':1})
  self.assertIn('fichas únicas',o.enrichment_panel(c))
 def test_406_retry_provider_paced(self):
  with tempfile.TemporaryDirectory() as tmp,w.database(Path(tmp)) as db:
   ref='DLA-1234-1'
   aid=db.execute("INSERT INTO structured_attempts(provider,kind,target,at,outcome,http) VALUES('www.debian.org','debian','https://www.debian.org/lts/security/dla-long',100000,'http-error',406)").lastrowid
   db.execute('INSERT INTO structured_members VALUES(?,?,?)',(aid,'debian',ref));db.commit()
   self.assertTrue(e.recently(db,'debian',ref,100659))
   self.assertFalse(e.recently(db,'debian',ref,100660))
   aid=db.execute("INSERT INTO structured_attempts(provider,kind,target,at,outcome,http) VALUES('www.debian.org','debian-rss-v2','https://www.debian.org/lts/security/dla-long',100660,'http-error',406)").lastrowid
   db.execute('INSERT INTO structured_members VALUES(?,?,?)',(aid,'debian',ref));db.commit()
   self.assertTrue(e.recently(db,'debian',ref,101320))
