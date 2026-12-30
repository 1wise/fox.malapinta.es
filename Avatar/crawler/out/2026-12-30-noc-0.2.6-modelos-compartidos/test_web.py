import unittest,urllib.parse,os,json
from unittest.mock import patch
from fox_crawler import api,guild_bridge,observatory,rag
import model_web as w
class TestWeb(unittest.TestCase):
    def fixture(self,**kw):
        return dict(w.DEFAULT,token=w.nonce(),action='preview',q='HNDL',**kw)
    def test_form_credentials(self):
        f=dict(w.DEFAULT,api_key='SECRET_KEY_SHALL_NOT_APPEAR')
        h=w.form(f)
        self.assertIn('type="password"',h);self.assertIn('Contar tokens',h);self.assertIn('Usuario / alias',h)
        self.assertNotIn('SECRET_KEY_SHALL_NOT_APPEAR',h)
    def test_external_consent(self):
        f=dict(w.DEFAULT,model='openai',model_id='test',api_key='')
        with self.assertRaises(ValueError):w.call_model(f,'{}','pregunta',False)
    def test_preview_nonce(self):
        f=self.fixture();p=w.parse(urllib.parse.urlencode(f).encode(),w.ORIGIN)
        self.assertEqual(p['action'],'preview')
        with self.assertRaises(ValueError):w.parse(urllib.parse.urlencode(f).encode(),'https://evil.example')
    def test_local_acl(self):
        with patch.dict(os.environ,{'FOX_LOCAL_CLIENTS':'10.42.0.52/32,127.0.0.1/32'}):
            self.assertTrue(w.local_allowed('10.42.0.52'));self.assertFalse(w.local_allowed('203.0.113.4'))
        with self.assertRaises(PermissionError):w.call_model(dict(w.DEFAULT),'{}','consulta',False)
    def test_counts(self):
        c=w.count(dict(w.DEFAULT,model='openai'),'{"text":"hola"}','pregunta',False)
        self.assertGreater(c['base'],0);self.assertGreater(c['prompt'],0);self.assertGreater(c['totalEstimate'],c['base']+c['prompt'])
        self.assertIn('Estimación',c['method'])
        with patch.object(w,'tokenizer',side_effect=[11,22]):
            c=w.count(dict(w.DEFAULT),'{}','p',True)
            self.assertEqual((c['base'],c['prompt']),(11,22))
    def test_one_external_inference(self):
        f=dict(w.DEFAULT,model='openai',model_id='test',api_key='SECRET',consent='1')
        resp={'choices':[{'message':{'content':'respuesta'}}],'usage':{'prompt_tokens':101,'completion_tokens':21,'total_tokens':122}}
        with patch.object(w.fox_rag,'request',return_value=resp) as r:
            ans,u,mid=w.call_model(f,'{}','consulta',False)
            self.assertEqual(r.call_count,1);self.assertEqual(ans,'respuesta');self.assertEqual(u['total'],122)
    def test_local_library(self):
        r=api.guild_library_home();self.assertEqual(r.status_code,200);self.assertIn(b'/noc-biblioteca-editor-ccn-cert.html',r.body)
        self.assertIn(b'/noc-guild.css',r.body);self.assertIn(b'CCN-TEC 009 BP/37',api.guild_library_page('editor-ccn-cert').body)
    def test_full_detail(self):
        d=observatory.empty();d.update({'generatedAt':'2026-12-30','totalDistinct':1,'enabledSourceIds':['fr-cert-avis'],'entries':[{'id':'a'*64,'title':'Annonce','publisher':'CERT-FR','published':'2026-12-30','licence':'Licence Ouverte 2.0','url':'https://cert.cyber.gouv.fr/avis/CERTFR-2026-AVI-1234/','rightsEvidence':'https://cert.cyber.gouv.fr/mentions-legales/','tags':['sistemas'],'metadataSha256':'b'*64,'detail':{'reference':'CERTFR-2026-AVI-1234','retrievedAt':'2026-12-30','originalSha256':'c'*64,'apiEvidence':'https://cert.cyber.gouv.fr/openapi','summary':'Résumé','affectedGeneral':'Systèmes','affected':[{'vendor':'Éditeur','product':'Produit','description':'Version'}],'cves':['CVE-2026-1234'],'risks':['Risque'],'revisions':[],'vendorAdvisories':[],'references':[]}}]})
        h=guild_bridge.render(d,'es',ficha='a'*64)
        for t in ['CVE-2026-1234','Résumé','Systèmes','Produit','c'*64,'b'*64,'/noc-biblioteca.html']:self.assertIn(t,h)
        self.assertNotIn('fox.ask-jeeves.pro/observatorio.html?ficha=',h)
    def test_rag_link(self):self.assertIn('/consultar-rag.html',rag.page())
if __name__=='__main__':unittest.main()
