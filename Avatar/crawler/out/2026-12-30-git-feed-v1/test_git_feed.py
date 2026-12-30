import json,tempfile,unittest
from pathlib import Path
from fox_crawler import git_feed as g,observatory as o
class GitFeedTests(unittest.TestCase):
 def setUp(self):
  self.policy=o.load_policy()
 def item(self,i=1,**kw):
  p=self.policy['fr-cert-avis']
  return {'sourceId':'fr-cert-avis','id':f'{i:064x}','url':f'https://cert.cyber.gouv.fr/avis/CERTFR-2026-AVI-{1000+i}/','title':f'Référence {i}','publisher':'CERT-FR','published':'2026-12-30','observed':'2026-12-30T13:00:00+00:00','language':'fr','licence':p['licence'],'rightsEvidence':p['rightsEvidence'],'accessEvidence':p['accessEvidence'],'metadataSha256':'a'*64,'tags':['sistemas'],'detail':{'summary':'PRIVATE ORIGINAL TEST','cves':['CVE-2026-12345']},'document':{'excerpt':'DO NOT EXPORT'},'apiKey':'BAD_SECRET','raw':'RAW PRIVATE',**kw}
 def data(self,rows,date='2026-12-30T15:00:00+00:00'):
  return {'entries':rows,'generatedAt':date,'totalDistinct':len(rows),'publicLimit':None,'enabledSourceIds':['fr-cert-avis'],'tagConfigurationSha256':'b'*64}
 def test_metadata_only(self):
  row=g.project(self.item(),self.policy)
  self.assertEqual(row['cves'],['CVE-2026-12345'])
  self.assertIn('cert-fr',row['enrichments'])
  for bad in ['PRIVATE ORIGINAL TEST','DO NOT EXPORT','BAD_SECRET','RAW PRIVATE','summary','excerpt','apiKey']:
   self.assertNotIn(bad,json.dumps(row))
 def test_atomic_snapshot_delta_and_no_dup(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);first=g.export(self.data([self.item(1),self.item(2)]),root,self.policy)
   self.assertEqual(g.verify(first)['recordsCount'],2)
   self.assertEqual(g.export(self.data([self.item(1),self.item(2)]),root,self.policy),first)
   second=g.export(self.data([self.item(1,title='Mise à jour'),self.item(3)],'2026-12-31T15:00:00+00:00'),root,self.policy)
   d=json.loads((second/'delta.json').read_text())
   self.assertEqual(d['added'],[f'{3:064x}']);self.assertEqual(d['updated'],[f'{1:064x}']);self.assertEqual(d['removedFromCurrentSnapshot'],[f'{2:064x}'])
   self.assertEqual((root/'current').resolve(),second);self.assertTrue(first.is_dir())
   self.assertEqual(g.verify_delta(first,second),g.verify_delta(first,second))
   self.assertEqual(g.verify_delta(first,second),{'records':2,'added':1,'updated':1,'removed':1})
   with self.assertRaises(ValueError):g.verify_delta(second,first)
   self.assertEqual(len((second/'editorial-queue.jsonl').read_text().splitlines()),2)
 def test_fail_closed_and_tamper(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);first=g.export(self.data([self.item()]),root,self.policy)
   for bad in [self.item(2,licence='FALSE'),self.item(2,url='https://example.org/evil'),self.item(2,metadataSha256='bad')]:
    with self.assertRaises(ValueError):g.export(self.data([bad],'2026-12-31T15:00:00+00:00'),root,self.policy)
   self.assertEqual((root/'current').resolve(),first)
   (first/'delta.json').write_text('{}')
   with self.assertRaises(ValueError):g.verify(first)
 def test_all_records_no_limit(self):
  with tempfile.TemporaryDirectory() as td:
   rows=[self.item(i) for i in range(1,15001)]
   p=g.export(self.data(rows),Path(td),self.policy)
   self.assertEqual(g.verify(p)['recordsCount'],15000)
   self.assertEqual(len((p/'records/fr-cert-avis.jsonl').read_text().splitlines()),15000)
if __name__=='__main__':unittest.main()
