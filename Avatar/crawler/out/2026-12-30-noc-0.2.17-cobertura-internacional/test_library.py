import unittest,tempfile,json
from pathlib import Path
from unittest.mock import patch
from fox_crawler import library,live_views,api,observatory
from library_import import add
class LibraryTests(unittest.TestCase):
    def test_counts(self):
        raw=json.loads(library.DATA.read_text());d=library.data();a,b,c=library.counts(raw);new=not any(p['id']=='nvd' for p in raw['publishers']);new_int=[p for p in json.loads((library.ROOT/'data/international.json').read_text())['editors'] if not any(x['id']==p['id'] for x in raw['publishers'])];self.assertEqual(library.counts(d),(a+int(new)+len(new_int),b+2*int(new)+len(new_int),c));self.assertTrue(any(p['id']=='nvd' for p in d['publishers']))
        self.assertTrue(all(x['mode']=='reference-only' for _,x in library.docs(d)))
    def test_editor(self):
        self.assertIn('CCN-TEC 009 BP/37',library.render('biblioteca-editor-ccn-cert'))
        self.assertIn('autorización escrita',library.render('biblioteca-editor-ccn-cert'))
        self.assertIn('Copyright',library.render('biblioteca-editor-un-ai-panel'))
        self.assertIn('Pact for the Future newsletter',library.render('biblioteca-editor-un-pact'))
    def test_postquantum(self):
        q=library.render('biblioteca-postquantum')
        self.assertIn('Harvest Now, Decrypt Later',q);self.assertIn('NIST IR 8547',q);self.assertNotIn('UN DESA Voice · diciembre',q)
    def test_subscriptions(self):
        r=live_views.render_doc('suscripciones',None)
        for v in ['PostgreSQL','OpenSSH','SELinux','Pacto para el Futuro','SUSE','Capítulo IV','Sin canal de suscripción verificado']:self.assertIn(v,r)
        self.assertIn('Alta oficial',r)
    def test_nav(self):
        self.assertIn('/biblioteca.html',live_views.render_doc('index',None))
        self.assertIn('PostQuantum',live_views.render_doc('tags',None))
        self.assertIn('/biblioteca.html',observatory.render(observatory.empty(),preview=True))
        self.assertIn('/biblioteca.html',live_views.render_doc('terminal',None))
        with patch.object(api,'current_or_none',return_value=None):
            self.assertEqual(api.live_document('biblioteca-postquantum').status_code,200)
            self.assertIn('frame-src https://t42.pro',api.live_document('contacto').headers['content-security-policy'])
    def test_import(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'biblioteca.json';p.write_text(json.dumps(library.data()))
            d={'id':'local-test','title':'Prueba editorial','date':'2026-12-30','kind':'referencia','url':'https://example.org/document','tags':['PostQuantum'],'rights':'Sólo referencia','rightsEvidence':None,'note':'Prueba de importación','mode':'reference-only'}
            m={'approved_public':True,'publisherId':'ccn-cert','document':d}
            before=library.counts(json.loads(p.read_text()))[-1];add(p,m);self.assertEqual(library.counts(json.loads(p.read_text()))[-1],before+1)
            with self.assertRaises(ValueError):add(p,m)
            with self.assertRaises(ValueError):add(p,dict(m,approved_public=False))
            with self.assertRaises(ValueError):library.validate_new(dict(d,url='javascript:alert(1)'))
    def test_unknown(self):
        with self.assertRaises(FileNotFoundError):library.render('biblioteca-editor-unknown')
if __name__=='__main__':unittest.main()
