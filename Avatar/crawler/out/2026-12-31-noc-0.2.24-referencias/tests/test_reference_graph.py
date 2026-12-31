import tempfile,unittest,json,asyncio,urllib.parse
from pathlib import Path
from unittest.mock import patch
from fastapi import HTTPException
from fox_crawler import reference_graph as g, reference_cache as c,observatory as o,api
from fox_archive import archive
class ReferenceTests(unittest.TestCase):
 def row(self,ident='CVE-2026-1234',cwe='CWE-252',source='nvd'):
  return {'id':ident,'source':source,'year':'2026','title':'reference test','url':'https://nvd.nist.gov/vuln/detail/'+ident if source=='nvd' else 'https://security-tracker.debian.org/tracker/'+ident,'date':'2026-10-01','fields':{'cwe':[cwe],'cvss':[{'version':'4.0','score':9.2},{'version':'3.1','score':9.8}]}}
 def live(self):
  p=o.load_policy()['nvd-cve']
  return {'generatedAt':'test-reference-v1','entries':[{'id':'a'*64,'sourceId':'nvd-cve','title':'CVE-2026-1234 fixture','url':'https://nvd.nist.gov/vuln/detail/CVE-2026-1234','publisher':'NVD','published':'2026-10-01','rightsEvidence':p['rightsEvidence'],'licence':p['licence'],'nvdMetadata':{'cwes':['CWE-252','CWE-787'],'scores':[{'version':'4.0','baseScore':9.2,'source':'source.example','type':'Secondary'},{'version':'3.1','baseScore':9.8,'source':'NIST','type':'Primary'}]}}]}
 def test_incremental_and_stale_generation(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t)
   with archive.db(root/'archive') as db:
    archive.ingest(db,'nvd','2026',[self.row(),self.row('CVE-2026-1235')],'a'*64)
    archive.ingest(db,'debian','tracker',[self.row(source='debian')],'a'*64)
   self.assertEqual(g.index_round(root,1),1)
   self.assertEqual(g.archive_query(root,'CWE-252',1)['count'],1)
   self.assertEqual(g.index_round(root,4),1)
   h=g.archive_query(root,'CWE-252',1);self.assertEqual((h['count'],h['indexed'],h['public']),(2,2,2))
   self.assertEqual(g.archive_query(root,'CVSS-4.0:9.2',1)['count'],2)
   self.assertEqual(g.archive_query(root,'CVSS-3.1:9.2',1)['count'],0)
   with archive.db(root/'archive') as db:archive.ingest(db,'nvd','2026',[self.row(cwe='CWE-787')],'b'*64)
   self.assertEqual(g.archive_query(root,'CWE-252',1)['count'],0)
   self.assertEqual(g.index_round(root),1)
   self.assertEqual(g.archive_query(root,'CWE-787',1)['count'],1)
 def test_routes_and_demand_cache(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t)
   class Form:
    def __init__(self,ref,origin):
     self.payload=urllib.parse.urlencode({'ref':ref}).encode();self.headers={'host':'fox.ask-jeeves.pro','origin':origin,'content-type':'application/x-www-form-urlencoded','content-length':str(len(self.payload))}
    async def body(self):return self.payload
   with patch.object(api,'STATE',root),patch.object(api,'current_or_none',return_value=self.live()):
    d=json.loads(api.reference_json('CWE-252',1).body);self.assertEqual(d['observatory']['count'],1);self.assertTrue(d['canRequest'])
    self.assertFalse((root/'reference-cache.sqlite').exists())
    d=json.loads(api.reference_json('CVSS-4.0:9.2',1).body);self.assertEqual(d['observatory']['entries'][0]['ratings'][0]['type'],'Secondary')
    with self.assertRaises(HTTPException) as err:api.reference_json('https://evil.test',1)
    self.assertEqual(err.exception.status_code,400)
    with self.assertRaises(HTTPException) as err:asyncio.run(api.reference_request(Form('CWE-999999','https://fox.ask-jeeves.pro')))
    self.assertEqual(err.exception.status_code,400)
    with self.assertRaises(HTTPException) as err:asyncio.run(api.reference_request(Form('CWE-252','https://evil.test')))
    self.assertEqual(err.exception.status_code,403)
    self.assertEqual(asyncio.run(api.reference_request(Form('CWE-252','https://fox.ask-jeeves.pro'))).status_code,303)
    self.assertEqual(c.request(root,'CWE-252',True),'pending')
    self.assertEqual(c.tick(root,now=1000,fetcher=lambda _: (200,json.dumps({'Weaknesses':[{'ID':'252','Name':'Fixture title','Abstraction':'Base','Status':'Draft','DemonstrativeExamples':['PRIVATE DATA']}]}).encode())),'verified')
    result=json.loads(api.reference_json('CWE-252',1).body)['dictionary'];self.assertEqual(result['name'],'Fixture title');self.assertNotIn('PRIVATE DATA',json.dumps(result))
    c.request(root,'CWE-787',True);self.assertEqual(c.tick(root,now=1001,fetcher=lambda _: (429,b'')),'wait')
    self.assertEqual(c.tick(root,now=1700,fetcher=lambda _: (429,b'')),'paused')
    self.assertEqual(c.tick(root,now=99999,fetcher=lambda _: (200,b'')),'paused')
 def test_bug_scope_and_links(self):
  self.assertEqual(g.live_refs({'sourceId':'fedora-security','bodhiMetadata':{'bugIds':['1234','x<script>']}}),{'BUGZILLA-REDHAT-1234'})
  self.assertEqual(g.live_refs({'sourceId':'other','bodhiMetadata':{'bugIds':['1234']}}),set())
  self.assertIn('bugzilla.redhat.com',g.official('BUGZILLA-REDHAT-1234'))
  self.assertNotIn('<script>',g.link('bad','<script>'))
  self.assertIsNone(g.score_ref('3.1',9.22))
