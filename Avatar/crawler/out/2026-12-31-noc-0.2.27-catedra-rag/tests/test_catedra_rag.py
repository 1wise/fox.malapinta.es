import asyncio,hashlib,json,tempfile,unittest
from urllib.parse import urlsplit,urlencode
from pathlib import Path
from unittest.mock import patch
from fox_crawler import rag,catedra_rag,api
import model_web

def asgi_get(path,params=None):
    """Exercise the real ASGI route without httpx/httpx2 or external I/O."""
    async def request():
        u=urlsplit(path)
        query=u.query
        if params:query=('&'.join(x for x in (query,urlencode(params)) if x))
        messages=[]
        sent_request=False
        async def receive():
            nonlocal sent_request
            if not sent_request:
                sent_request=True
                return {'type':'http.request','body':b'','more_body':False}
            return {'type':'http.disconnect'}
        async def send(message):
            messages.append(message)
        scope={'type':'http','asgi':{'version':'3.0','spec_version':'2.4'},
               'http_version':'1.1','method':'GET','scheme':'http','path':u.path,
               'raw_path':u.path.encode('ascii'),'query_string':query.encode('ascii'),
               'root_path':'','headers':[(b'host',b'localhost')],
               'client':('127.0.0.1',12345),'server':('localhost',80)}
        await api.app(scope,receive,send)
        starts=[m for m in messages if m['type']=='http.response.start']
        assert len(starts)==1, messages
        bodies=[m for m in messages if m['type']=='http.response.body']
        assert bodies and not bodies[-1].get('more_body',False), messages
        return starts[0]['status'],dict(starts[0]['headers']),b''.join(m.get('body',b'') for m in bodies)
    return asyncio.run(request())

class TestCatedra(unittest.TestCase):
    def test_parity(self):
        # Reproduce 0.2.26 ranking using an isolated fixture, not mutable
        # production bibliography or historical snapshots.
        lib={'publishers':[]}
        atlas={'classification':'conceptual_not_observed','cards':[
            {'codigo':'CRIT-001','title':'Copia integridad','tags':['datos','integridad'],'disciplina':'datos','scenario':'Copia local','evidence':'Registro'},
            {'codigo':'LINUX-001','title':'Kernel y copia','tags':['sistemas','linux'],'disciplina':'sistemas','scenario':'Kernel local','focus':'respaldo'},
            {'codigo':'CRIT-037','title':'HNDL','tags':['riesgos','PostQuantum'],'disciplina':'analisis_riesgos','scenario':'Hipótesis HNDL','closure':'Contrastar'}]}
        for q,p,h,n in [('copia integridad','datos','f0d56f01cc1451cbf0c5b351b28964e0290e4e2304a0668e0c05c3429f967d7f',2),
                        ('HNDL','all','b862899609a154ab607f0e55f2bd66c520f6b8ec305e9c07ca19e2e244b66325',1),
                        ('kernel','sistemas','e08b23b4c1f2473edc1c54bb57e088ff04f5c0c3e0e66f911604a9e5c98c526f',1),
                        ('','all','aa19f92dc2dd4e2da6c893ae3a17289d89ebd9f4eace0acb17592ee1f889bcf0',3)]:
            with patch.object(catedra_rag,'load',side_effect=AssertionError('default did not opt in')):
                res=rag.pick(q,p,'all','','gemma',lib=lib,atlas=atlas)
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
                    self.assertEqual(asgi_get('/rag-export.html?collection=catedra')[0],400)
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
            status,headers,body=asgi_get('/rag-export.html',params={'collection':'catedra','theme':'integridad-copia'})
            self.assertEqual(status,200)
            self.assertEqual(json.loads(body)['entries'][0]['id'],'integridad-copia')
            self.assertEqual(headers[b'cache-control'],b'no-store')
        self.assertIn('value="catedra"',rag.page())
        self.assertIs(model_web.rag.COLLECTIONS,rag.COLLECTIONS)
if __name__=='__main__':unittest.main()
