import unittest,copy
from unittest.mock import patch
from fox_crawler import tag_engine as t, library, observatory, rag, api, guild_bridge
class Tags(unittest.TestCase):
    def test_languages(self):
        for title in ('cryptographie post-quantique','criptografía poscuántica','post-quantum cryptography','criptografia postquàntica'):
            self.assertIn('PostQuantum',t.classify('biblioteca',fields={'title':title})['tags'])
    def test_hndl(self):
        r=t.classify('biblioteca',fields={'title':'Harvest now, decrypt later'})
        self.assertTrue({'HNDL','PostQuantum','criptografia'}<=set(r['tags']))
    def test_boundaries(self):
        r=t.classify('biblioteca',fields={'title':'harmless intellection redhatting mysqlish GPUx'})
        self.assertFalse({'arm','intel','redhat','mysql','gpu'}&set(r['tags']))
    def test_status_not_inferred(self):
        r=t.classify('atlas',fields={'title':'observado RSS api autorización derechos'})
        self.assertIn('hipotesis',r['tags']);self.assertNotIn('observado',r['tags']);self.assertNotIn('api',r['tags'])
    def test_existing(self):
        r=t.classify('biblioteca',['editorial-nueva','HNDL'])
        self.assertIn('editorial-nueva',r['tags']);self.assertIn('editor-or-source',r['tagEvidence']['HNDL'])
    def test_detail(self):
        e={'id':'a','title':'Avis de sécurité','tags':['cert'],'sourceId':'fr-cert-avis','detail':{'affected':[{'vendor':'','product':'PostgreSQL'}],'summary':'Déni de service','cves':['CVE-2026-1234']}}
        orig=copy.deepcopy(e)
        d=t.observe(e)
        self.assertTrue({'postgresql','datos','bases-de-datos','denegacion-servicio','cve','api'}<=set(d['tags']))
        self.assertEqual(e,orig);self.assertEqual(t.observe(e),d)
        self.assertIn('lexical:affected:postgresql',d['tagEvidence']['postgresql'])
    def test_no_detail(self):
        d=t.observe({'title':'Oracle','tags':['cert'],'sourceId':'fr-cert-avis'})
        self.assertIn('laguna',d['tags']);self.assertNotIn('api',d['tags']);self.assertNotIn('bases-de-datos',d['tags'])
    def test_filter(self):
        d=observatory.empty();d['entries']=[t.observe({'id':'a','title':'Intel firmware','tags':[],'sourceId':'fr-cert-avis'})]
        self.assertEqual(observatory.query(d,'intel')['filteredCount'],1)
        self.assertEqual(observatory.query(d,'amd')['filteredCount'],0)
    def test_library_view(self):
        d=library.data(); self.assertTrue(any('tagEvidence' in x for _,x in library.docs(d)))
        self.assertIn('/biblioteca-tag-hndl.html',library.render('biblioteca'))
        self.assertIn('PostQuantum',library.render('biblioteca-tag-hndl'))
    def test_rag(self):
        rows=rag.records(snapshot={'entries':[]})
        self.assertTrue(any('HNDL' in r['tags'] for r in rows if r['collection']=='biblioteca'))
        self.assertTrue(all('hipotesis' in r['tags'] for r in rows if r['collection']=='atlas'))
    def test_source_registry(self):
        r=t.classify('biblioteca',source_ids=['oracle-security-alerts'])
        self.assertIn('source-registry:oracle-security-alerts',r['tagEvidence']['oracle'])
    def test_no_unknown_rules(self):
        tax,v,digest,r=t.registry();self.assertEqual(len(digest),64);self.assertGreater(len(r),30)
if __name__=='__main__':unittest.main()
