import tempfile,unittest,json
from pathlib import Path
from unittest.mock import patch
from fox_crawler import formative_dossiers as fd, formative_trees as ft, api,observatory as obs
from fox_archive import archive
class DossierTest(unittest.TestCase):
 def sample(self,sid,tag,reason):
  p=obs.load_policy()[sid]
  return {'id':sid,'sourceId':sid,'publisher':'CERT fixture','title':'Informe de prueba OpenSSL','url':'https://cert.europa.eu/publications/security-guidance/2026-001/','published':'2026-12-30','licence':p['licence'],'rightsEvidence':p['rightsEvidence'],'tags':[tag],'tagEvidence':{tag:[reason]},'document':{'excerpt':'UNPUBLISHED FIXTURE CONTENT'}}
 def test_all_branches(self):
  themes={t['id'] for d in ft.load()['roots'] for t in d['themes']}
  self.assertEqual(themes,set(fd.FOCUS))
  for theme in themes:self.assertTrue(fd.theme_focus(theme)[0])
  self.assertTrue(any(x['theme']=='esquemas-datos' for x in fd.links('postgresql')))
 def test_real_metadata_and_archive_no_debian(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t)
   with archive.db(root/'archive') as c:
    for source in ('nvd','debian'):
     row={'id':'CVE-2026-1234','source':source,'year':'2026','title':'PostgreSQL test','url':('https://nvd.nist.gov/vuln/detail/CVE-2026-1234' if source=='nvd' else 'https://security-tracker.debian.org/tracker/CVE-2026-1234'),'date':None,'fields':{'products':[{'vendor':'postgresql','product':'postgresql'}]}}
     archive.ingest(c,source,'2026' if source=='nvd' else 'tracker',[row],'a'*64)
   live={'entries':[self.sample('eu-cert-security-guidance','postgresql','lexical:title:postgresql'),self.sample('eu-cert-security-advisories','postgresql','source-registry:generic')],'generatedAt':'2026-12-30'}
   d=fd.build('datos','esquemas-datos',live,root)
   self.assertEqual(len(d['guidance']),1);self.assertEqual(len(d['recent']),0)
   self.assertTrue(d['historical']);self.assertTrue(all(r['publisher']=='NIST / NVD' for r in d['historical']))
   self.assertNotIn('UNPUBLISHED FIXTURE CONTENT',json.dumps(d))
   self.assertTrue(all(r['mode']=='reference-only' and r['sectionLocator'] is None for r in d['bibliography']))
   self.assertTrue(d['archiveCoverage']['public']==1)
   with patch.object(api,'STATE',root),patch.object(api,'current_or_none',return_value=live):
    j=json.loads(api.formative_json('datos','esquemas-datos').body);self.assertEqual(j['dossier']['theme'],'esquemas-datos')
    self.assertIn('Dossier vivo',api.formative_html('datos','esquemas-datos').body.decode())
 def test_missing_not_zero(self):
  with tempfile.TemporaryDirectory() as t:
   d=fd.build('datos','integridad-copia',None,Path(t))
   self.assertIsNone(d['observatoryTopicCounts']);self.assertIsNone(d['archiveTopicCounts'])
