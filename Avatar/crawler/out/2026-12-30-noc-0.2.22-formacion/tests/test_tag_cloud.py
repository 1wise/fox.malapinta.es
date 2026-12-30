import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from fastapi import HTTPException
import json
from fox_crawler import api,tag_cloud,tag_engine,formative_trees,rag
from fox_archive import archive
class TestTagCloud(unittest.TestCase):
    def test_tree_tags_in_atlas(self):
        labels=tag_engine.registry()[0]['labels']
        lookup=formative_trees.atlas_tags()
        self.assertEqual(len(lookup),288)
        self.assertTrue(all(k in labels for v in lookup.values() for k in v))
        rows=[x for x in tag_cloud.study_rows() if x['collection']=='atlas']
        self.assertEqual(len(rows),288)
        self.assertTrue(all(set(lookup[x['id']])<=set(x['tags']) for x in rows))
        self.assertTrue(all(x['status']=='fictional_training_concept' for x in rows))
    def test_independent_counts_and_routes(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            with archive.db(root/'archive') as c:
                def row(source):
                    return {'id':'CVE-2026-1234','source':source,'year':'2026','title':'OpenSSL ' + source,'url':{'nvd':'https://nvd.nist.gov/vuln/detail/CVE-2026-1234','debian':'https://security-tracker.debian.org/tracker/CVE-2026-1234'}[source],'date':None,'fields':{'products':[{'vendor':'openssl','product':'openssl'}],'cvss':[{'score':9.8,'severity':'CRITICAL'}]}}
                archive.ingest(c,'nvd','2026',[row('nvd')],'a'*64)
                archive.ingest(c,'debian','tracker',[row('debian')],'b'*64)
            live={'entries':[{'tags':['openssl','sistemas']}],'generatedAt':'now'}
            d=tag_cloud.snapshot(live,root,'openssl')
            self.assertEqual(d['tags']['openssl']['historico'],1)
            self.assertEqual(d['tags']['openssl']['sindicado'],1)
            self.assertTrue(d['countsIndependent'])
            self.assertEqual(d['coverage']['archivePublic'],1)
            with patch.object(api,'STATE',root),patch.object(api,'current_or_none',return_value=live):
                routes={r.path for r in api.app.routes}
                routes_expected={'/noc-formacion.json','/noc-formacion.html','/noc-etiquetas.json','/noc-etiquetas.html','/noc-archivo.json','/noc-archivo.html'}
                self.assertTrue(routes_expected<=routes)
                for response in (api.formative_json('',''),api.formative_html('',''),api.cloud_json(''),api.cloud_html(''),api.history_json('','','',1,'openssl'),api.history_html('','','',1,'openssl')):
                    self.assertEqual(response.status_code,200)
                self.assertEqual(json.loads(api.history_json('','','',1,'openssl').body)['filteredCount'],1)
                with self.assertRaises(HTTPException) as err:api.cloud_json('not-valid')
                self.assertEqual(err.exception.status_code,400)
                with self.assertRaises(HTTPException) as err:api.formative_json('not-valid','')
                self.assertEqual(err.exception.status_code,400)
    def test_unknown_coverage_not_fake_zero(self):
        with tempfile.TemporaryDirectory() as t:
            d=tag_cloud.snapshot(None,Path(t))
            self.assertIsNone(d['tags']['datos']['historico'])
            self.assertIsNone(d['tags']['datos']['sindicado'])
