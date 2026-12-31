import tempfile,unittest,json
from pathlib import Path
from fox_crawler import cc_edition as cc, git_feed as g, observatory as o
from fox_archive import archive, exporter
class CC(unittest.TestCase):
 def row(self,sid,i,**extra):
  p=o.load_policy()[sid]
  url=('https://cert.cyber.gouv.fr/avis/CERTFR-2026-AVI-1000/' if sid=='fr-cert-avis' else 'https://cert.europa.eu/publications/security-guidance/2026-001/')
  return {'sourceId':sid,'id':f'{i:064x}','url':url,'title':'Fixture document','publisher':'Fixture','published':'2026-12-30','observed':'2026-12-30T13:00:00+00:00','language':'fr','licence':p['licence'],'rightsEvidence':p['rightsEvidence'],'accessEvidence':p['accessEvidence'],'metadataSha256':'a'*64,'tags':['sistemas'],'detail':{'summary':'NO PRIVATE TEXT'},**extra}
 def test_separated_edition(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);policy=o.load_policy();sid='eu-cert-security-guidance'
   rows=[self.row(sid,1),self.row(sid,2,requiresRegistration=True),self.row('fr-cert-avis',3)]
   data={'entries':rows,'generatedAt':'2026-12-31T08:00:00+00:00','totalDistinct':3,'publicLimit':None,'enabledSourceIds':[sid,'fr-cert-avis'],'tagConfigurationSha256':'b'*64}
   current=g.export(data,root/'live',policy)
   self.assertEqual(g.verify(current)['recordsCount'],2)
   self.assertEqual(g.verify(current)['excludedNonPublicCount'],1)
   with archive.db(root/'history') as c:
    for source,part,url in [('alpine','v3.25.main','https://secdb.alpinelinux.org/v3.25/main.json'),('nvd','2026','https://nvd.nist.gov/vuln/detail/CVE-2026-1234'),('debian','tracker','https://security-tracker.debian.org/tracker/CVE-2026-1234')]:
     row={'id':'CVE-2026-1234','source':source,'year':'2026','title':'fixture','url':url,'date':None,'fields':{}}
     archive.ingest(c,source,part,[row],'a'*64)
    hist=exporter.export(c,root/'archived')
   d=cc.build(current,hist,root/'cc')
   self.assertEqual(d['recordsCount'],{'observatorio':1,'archivo':1})
   self.assertEqual(cc.verify(root/'cc'),d)
   self.assertNotIn('NO PRIVATE TEXT',''.join(p.read_text() for p in (root/'cc').rglob('*.jsonl')))
   self.assertFalse(any('nvd' in str(p) or 'debian' in str(p) or 'fr-cert' in str(p) for p in (root/'cc').rglob('*.jsonl')))
   self.assertEqual(g.verify(current)['recordsCount'],2)
 def test_explicit_denials(self):
  self.assertFalse(cc.permitted('intel-security','CC BY-ND 4.0 (documentos originales; referencias solamente)','https://github.com/intel/security-center/blob/main/LICENSE.MD'))
  self.assertFalse(cc.permitted('eff','CC BY 4.0 (original EFF, salvo excepciones)','https://www.eff.org/copyright'))
  self.assertFalse(g.public_access({'visibility':'registered'}))
  with self.assertRaises(ValueError):g.project(self.row('eu-cert-security-guidance',1,requiresLogin=True),o.load_policy())
