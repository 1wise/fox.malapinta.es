import unittest,tempfile,json,hashlib
from pathlib import Path
from unittest.mock import patch
from fox_crawler import mechanical_map as mm, rag, tag_cloud as tc, api
from test_catedra_rag import asgi_get
class MechanicalMap(unittest.TestCase):
 def test_navigation(self):
  m,tree=mm.load();g=mm.active_groups(m);self.assertEqual(len(g),12);self.assertEqual(sum(map(len,g.values())),140);self.assertEqual(len(m['branches']),48);self.assertEqual(len(m['connections']),67);self.assertEqual(len(m['candidateTags']),40)
  self.assertTrue(any(x['layer']=='hardware' for x in mm.links('firmware')))
  self.assertTrue(all(x['navigationOnly'] for x in mm.links('firmware')))
  with self.assertRaises(ValueError):mm.links('nvme')
  self.assertEqual(mm.links('riesgos'),[])
 def test_cloud_compatible(self):
  with tempfile.TemporaryDirectory() as td:
   d=tc.snapshot(None,Path(td),'firmware')
   self.assertEqual(len(d['tags']),140);self.assertFalse(d['mechanicalNavigation']['candidateTagsActive'])
   self.assertNotIn('nvme',d['tags']);self.assertIn('nvme',d['mechanicalNavigation']['pendingTags'])
   self.assertIn('Mechanical Intelligence',tc.render(d));self.assertIn('#rama-hw-arranque',tc.render(d))
   all=tc.snapshot(None,Path(td));self.assertIn('mechanicalMap',all);self.assertEqual(all['mechanicalMap']['schema'],'fox.catedra-mechanical-map.v1')
 def test_v2_opt_in(self):
  d=rag.pick('','datos','catedra-v2','','gemma',theme='hw-memoria-volatil');self.assertEqual(d['matches'],1)
  e=d['entries'][0];self.assertEqual(e['curriculum']['atlasBindings'],[]);self.assertEqual(e['curriculum']['anchor'],'capacidad-datos');self.assertEqual(e['curriculum']['steps'],[])
  self.assertNotIn('vram',e['tags']);self.assertIn('vram',e['curriculum']['mechanicalTags']['inactiveCandidates'])
  self.assertEqual(rag.pick('','riesgos','catedra-v2','','gemma')['matches'],12)
  self.assertEqual(rag.pick('','riesgos','catedra','','gemma')['matches'],6)
  self.assertEqual(rag.pick('','all','catedra-v2','vram','gemma')['matches'],0)
  self.assertNotIn('catedra-v2',{x['collection'] for x in rag.records(snapshot=None)})
 def test_endpoint(self):
  with patch.object(api,'current_or_none',side_effect=AssertionError('no live snapshot required')):
   status,headers,body=asgi_get('/rag-export.html',params={'collection':'catedra-v2','theme':'hw-io-datos'})
   self.assertEqual(status,200);self.assertEqual(json.loads(body)['curriculum']['branches'],48)
  with patch.object(api,'current_or_none',return_value=None):
   status,headers,body=asgi_get('/noc-etiquetas.json');self.assertEqual(status,200);self.assertIn('mechanicalMap',json.loads(body))
if __name__=='__main__':unittest.main()
