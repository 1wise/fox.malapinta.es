import asyncio,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from fastapi import HTTPException
from fox_crawler import api,bugzilla_cache as cache,reference_graph as rg,tracker_ids as ids,observatory as obs,rag
from test_debian_bts import resp
from test_alpine_issues import fixture,REF as ALP
from test_bugzilla_cache import fixture as rh,REF as RH,Form
DEB='DEBIAN-BUG-123'
def live():
    p=obs.load_policy()['nvd-cve']
    return {'generatedAt':'tracker-test','entries':[{'id':'a'*64,'sourceId':'nvd-cve','title':'CVE-2026-1234 fixture','url':'https://nvd.nist.gov/vuln/detail/CVE-2026-1234','publisher':'NVD','published':'2026-12-01','rightsEvidence':p['rightsEvidence'],'licence':p['licence'],'nvdMetadata':{'trackerRefs':[DEB,ALP,RH]}}]}
class Trackers(unittest.TestCase):
    def test_exact_urls(self):
        for url,ref in [('https://bugs.debian.org/123',DEB),('http://bugs.debian.org/cgi-bin/bugreport.cgi?bug=123',DEB),('https://gitlab.alpinelinux.org/alpine/aports/-/issues/17571',ALP),('https://gitlab.alpinelinux.org/alpine/aports/-/work_items/17571',ALP),('https://bugzilla.redhat.com/show_bug.cgi?id=1234567',RH)]:
            self.assertEqual(ids.from_url(url),ref)
        for url in ['https://evil.example/123','https://bugs.debian.org.evil/123','https://user@bugs.debian.org/123','https://bugs.debian.org:443/123','https://bugs.debian.org/123?x=1','https://gitlab.alpinelinux.org/other/aports/-/issues/17571','https://bugs.debian.org/cgi-bin/bugreport.cgi?bug=123&bug=124']:
            self.assertIsNone(ids.from_url(url))
        self.assertEqual(rg.live_refs({'sourceId':'unrelated','nvdMetadata':{'trackerRefs':[DEB]}}),set())
    def test_queues_independent_review_and_ux(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);now=1900000000
            with patch.object(api,'STATE',p),patch.object(api,'current_or_none',return_value=live()):
                for ref in (DEB,ALP,RH):
                    d=json.loads(api.reference_json(ref,1).body)
                    self.assertTrue(d['canRequest'])
                    self.assertEqual(asyncio.run(api.reference_request(Form(ref))).status_code,303)
                self.assertFalse(json.loads(api.reference_json('ALPINE-APORTS-123',1).body)['canRequest'])
                with self.assertRaises(HTTPException):asyncio.run(api.reference_request(Form('ALPINE-APORTS-123')))
                self.assertEqual(cache.tick(p,now,lambda _: (429,b''),provider='redhat'),'paused')
                self.assertEqual(cache.tick(p,now,lambda _: (200,resp()),provider='debian'),'verified')
                self.assertEqual(cache.tick(p,now,lambda _: (200,fixture()),provider='alpine'),'verified')
                self.assertEqual(cache.tick(p,now+1,lambda _:self.fail('duplicate'),provider='alpine'),'wait')
                with patch('fox_crawler.bugzilla_cache.time.time',return_value=now):
                    for ref in (DEB,ALP):
                        d=json.loads(api.reference_json(ref,1).body)
                        self.assertEqual(d['bugzilla']['status'],'rights-review')
                        self.assertIsNone(d['bugzilla']['record'])
                        self.assertIn('revisión editorial local',api.reference_html(ref,1).body.decode())
                    self.assertEqual(cache.records(p),[])
                    self.assertEqual(rag.pick('','all','bugzilla','','gemma',state=p)['entries'],[])
                with cache.db(p,True) as c:
                    rows=[json.loads(r[0]) for r in c.execute('SELECT record FROM bugzilla WHERE status="verified"')]
                    self.assertEqual(len(rows),2)
                    self.assertNotIn('example.invalid',json.dumps(rows));self.assertNotIn('DO NOT PERSIST',json.dumps(rows))
                cache.withdraw(p,DEB)
                self.assertEqual(cache.get(p,DEB,now)['status'],'withdrawn')
    def test_nvd_direct_references(self):
        from fox_crawler import worker as w
        # One official record; protect text and arbitrary targets.
        c={'id':'CVE-2026-1234','published':'2026-01-01T00:00:00.000','lastModified':'2026-01-01T00:00:00.000','vulnStatus':'Analyzed','references':[{'url':'https://bugs.debian.org/123'},{'url':'https://gitlab.alpinelinux.org/alpine/aports/-/work_items/17571'},{'url':'https://example.com/hidden'}]}
        raw=json.dumps({'vulnerabilities':[{'cve':c}],'startIndex':0,'totalResults':1,'resultsPerPage':1}).encode()
        from unittest.mock import Mock
        with patch.object(w,'descriptor',return_value={}):
            rows,*_=w.nvd_page(raw,Mock(),0)
        self.assertEqual(rows[0]['nvdMetadata']['trackerRefs'],[ALP,DEB])
        self.assertNotIn('example.com',json.dumps(rows))
