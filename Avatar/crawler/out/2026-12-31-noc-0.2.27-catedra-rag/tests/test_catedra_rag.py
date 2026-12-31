import hashlib,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from fox_crawler import rag,catedra_rag,api
from fastapi.testclient import TestClient
import model_web
class TestCatedra(unittest.TestCase):
    def test_parity(self):
        for q,p,h,n in [('copia integridad','datos','bf39a55d79c57b55665a7f5739e7d7c8201f7fad0021b83938ce5b6ca8b682cb',55),
                        ('HNDL','all','9d3bc74487cc24aa4f1051fdce1cb3c70f9ce73562ab5d6392417ef66e35e48b',3),
                        ('kernel','sistemas','27d3e2558d7025185e6da2518c965f0bbead421edd9671f5e581fa86694bef53',15),
                        ('','all','e2d6d30d4e546289aa13481e796f4888196b14e4db65d951f2634ad9fde2629d',369)]:
            with patch.object(catedra_rag,'load',side_effect=AssertionError('default did not opt in')):
                res=rag.pick(q,p,'all','','gemma')
                self.assertEqual((res['contextSha256'],res['matches']),(h,n))
                self.assertNotIn('curriculum',res)
    def test_exact_and_sources(self):
        m,rows=catedra_rag.documents()
        self.assertEqual(len(rows),24)
        codes=[]
        for r in rows:
            self.assertEqual(r['status'],catedra_rag.STATUS)
            self.assertTrue(r['source'].startswith('https://fox.ask-jeeves.pro/noc-formacion.html?discipline='))
            self.assertTrue(r['source'].endswith('#dossier'))
            self.assertIn('no psicometría',r['text'])
            sha=r['sha256'];copy=dict(r);del copy['sha256']
            self.assertEqual(sha,hashlib.sha256(rag.stable(copy).encode()).hexdigest())
            for leaf in r['curriculum']['steps']:codes+= [leaf['alert'],leaf['maintenance']]
        self.assertEqual(len(set(codes)),288)
        res=rag.pick('consulta incompatible sin coincidencias','all','catedra','','gemma',theme='integridad-copia')
        self.assertEqual(len(res['entries']),1);self.assertEqual(res['entries'][0]['id'],'integridad-copia')
        self.assertEqual(res['entries'][0]['curriculum']['crossReadings'][1]['id'],'continuidad-prueba')
        self.assertIn('no inferir diagnósticos',res['curriculum']['accessibility'])
        self.assertEqual(res['curriculum']['mapSha256'],catedra_rag.APPROVED_SHA256)
        self.assertEqual(res['curriculum']['layout']['north'],'datos')
    def test_ranking_and_filters(self):
        a=rag.pick('integridad copia','datos','catedra','','gemma')
        b=rag.pick('integridad copia','datos','catedra','','gpt-oss')
        self.assertEqual(a['contextSha256'],b['contextSha256'])
        self.assertEqual(a['entries'][0]['id'],'integridad-copia')
        self.assertEqual(rag.pick('','riesgos','catedra','','gemma')['matches'],6)
        self.assertTrue(all('integridad' in r['tags'] for r in rag.pick('','all','catedra','integridad','gemma')['entries']))
        with self.assertRaises(ValueError):rag.pick('','all','all','','gemma',theme='integridad-copia')
        with self.assertRaises(ValueError):rag.pick('','all','catedra','','gemma',theme='../../etc/passwd')
        with self.assertRaises(ValueError):rag.pick('','sistemas','catedra','','gemma',theme='integridad-copia')
    def test_tampered_map_fails_closed(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'map.json';p.write_text('{}')
            with patch.object(catedra_rag,'MAP',p):
                with self.assertRaises(ValueError):rag.pick('','all','catedra','','gemma')
                with patch.object(api,'current_or_none',return_value=None):
                    self.assertEqual(TestClient(api.app).get('/rag-export.html?collection=catedra').status_code,400)
    def test_structural_validation_even_with_updated_pin(self):
        m=catedra_rag.load();m['disciplines'][0]['branches'][0]['steps'][0]['alert']='CRIT-999'
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'map.json';p.write_text(json.dumps(m))
            with patch.object(catedra_rag,'MAP',p),patch.object(catedra_rag,'APPROVED_SHA256',hashlib.sha256(p.read_bytes()).hexdigest()):
                with self.assertRaises(ValueError):catedra_rag.load()
    def test_source_pin_fails_closed(self):
        with tempfile.TemporaryDirectory() as td:
            with patch.object(catedra_rag,'ROOT',Path(td)):
                with self.assertRaises(ValueError):catedra_rag.load()
    def test_endpoint(self):
        with patch.object(api,'current_or_none',side_effect=AssertionError('unnecessary snapshot')):
            r=TestClient(api.app).get('/rag-export.html',params={'collection':'catedra','theme':'integridad-copia'})
            self.assertEqual(r.status_code,200)
            self.assertEqual(r.json()['entries'][0]['id'],'integridad-copia')
            self.assertEqual(r.headers['cache-control'],'no-store')
        self.assertIn('value="catedra"',rag.page())
        self.assertIs(model_web.rag.COLLECTIONS,rag.COLLECTIONS)
if __name__=='__main__':unittest.main()
