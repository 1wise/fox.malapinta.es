import unittest
from unittest.mock import patch,MagicMock
from types import SimpleNamespace
from fox_crawler import rag,api,live_views
import fox_rag
class TestRag(unittest.TestCase):
    def test_postquantum(self):
        d=rag.pick('HNDL','all','biblioteca','PostQuantum','gemma')
        self.assertTrue(d['entries']);self.assertTrue(all('PostQuantum' in e['tags'] for e in d['entries']))
        self.assertTrue(all(e['status']=='reference_only' for e in d['entries']))
    def test_atlas(self):
        d=rag.pick('copia integridad','datos','atlas','','deepseek')
        self.assertTrue(d['entries']);self.assertTrue(all(e['status']=='fictional_training_concept' for e in d['entries']))
        self.assertEqual(d['contextSha256'],rag.pick('copia integridad','datos','atlas','','gpt-oss')['contextSha256'])
    def test_invalid(self):
        with self.assertRaises(ValueError):rag.pick('x','all','all','','unknown')
        with self.assertRaises(ValueError):rag.pick('x','all','observatorio','','gemma')
    def test_public_form(self):
        s=rag.page()
        for m in rag.MODELS:self.assertIn('value="'+m+'"',s)
        self.assertIn('https://fox.t42.pro/',s);self.assertNotIn('type="password"',s)
        self.assertIn('https://fox.t42.pro/',live_views.render_doc('index',None))
    def test_api_export(self):
        with patch.object(api,'current_or_none',return_value=None):
            r=api.rag_export('HNDL','all','biblioteca','PostQuantum','openai')
        self.assertEqual(r.status_code,200);self.assertIn('attachment',r.headers['content-disposition'])
    def test_single_model_remote_requires_explicit(self):
        a=SimpleNamespace(model='openai',allow_external=False,model_id='test')
        with self.assertRaises(ValueError):fox_rag.choose_model(a)
    def test_single_call(self):
        a=SimpleNamespace(model='gemma',query='HNDL')
        with patch.object(fox_rag,'choose_model',return_value=('127.0.0.1',17001,'/v1/chat/completions','gemma',None,False)),patch.object(fox_rag,'request',return_value={'choices':[{'message':{'content':'Respuesta final'}}]}) as req:
            self.assertEqual(fox_rag.invoke(a,{'entries':[]}), 'Respuesta final')
            self.assertEqual(req.call_count,1)
            self.assertEqual(req.call_args.args[1],'POST')
    def test_no_fallback(self):
        a=SimpleNamespace(model='deepseek',query='HNDL')
        with patch.object(fox_rag,'choose_model',return_value=('127.0.0.1',17003,'/v1/chat/completions','deepseek',None,False)),patch.object(fox_rag,'request',return_value={'choices':[{'message':{'content':'','reasoning_content':'private'}}]}) as req:
            with self.assertRaises(RuntimeError):fox_rag.invoke(a,{'entries':[]})
            self.assertEqual(req.call_count,1)
if __name__=='__main__':unittest.main()
