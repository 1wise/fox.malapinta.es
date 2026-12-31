import asyncio,json,tempfile,time,unittest,urllib.parse
from pathlib import Path
from unittest.mock import patch
from fastapi import HTTPException
from fox_crawler import api,bugzilla_cache as b,reference_cache as c,reference_graph as g,observatory as o,rag,formative_dossiers as fd

REF='BUGZILLA-REDHAT-1234567'
OTHER='BUGZILLA-REDHAT-1234568'
CVE='CVE-2026-12345'
def fixture(ref=REF,groups=None,**overrides):
    record={'id':b.number(ref),'groups':[] if groups is None else groups,'product':'Fedora','component':'openssl','version':'45','status':'CLOSED','resolution':'FIXED','severity':'medium','priority':'medium','creation_time':'2026-01-01T12:00:00Z','last_change_time':'2026-12-01T12:00:00Z','is_open':False,'alias':[CVE,'private@example.test'],'target_milestone':'---','summary':'DO NOT PERSIST','creator':'private@example.test','comments':['DO NOT PERSIST'],'attachments':['DO NOT PERSIST']}
    record.update(overrides)
    return json.dumps({'id':1,'error':None,'result':{'bugs':[record]}}).encode()
def live():
    p=o.load_policy()['fedora-security']
    return {'generatedAt':'test-bugzilla-v1','entries':[{'id':'b'*64,'sourceId':'fedora-security','title':'Fedora update fixture','url':'https://bodhi.fedoraproject.org/updates/FEDORA-2026-1234567890','publisher':'Fedora','published':'2026-12-01','rightsEvidence':p['rightsEvidence'],'licence':p['licence'],'bodhiMetadata':{'bugIds':[1234567],'release':'F45','builds':['openssl-3.6-1.fc45'],'severity':'moderate','status':'stable'}}]}
class Form:
    def __init__(self,ref,origin='https://fox.ask-jeeves.pro'):
        self.payload=urllib.parse.urlencode({'ref':ref}).encode()
        self.headers={'host':'fox.ask-jeeves.pro','origin':origin,'content-type':'application/x-www-form-urlencoded','content-length':str(len(self.payload))}
    async def body(self):return self.payload
class BugzillaCacheTests(unittest.TestCase):
    def test_projection_public_only(self):
        r=b.project(REF,fixture())
        self.assertEqual(r['cves'],[CVE]);self.assertEqual(r['resolution'],'FIXED')
        self.assertNotIn('DO NOT PERSIST',json.dumps(r));self.assertNotIn('private@example.test',json.dumps(r))
        with self.assertRaises(b.NotPublic):b.project(REF,fixture(groups=['security']))
        with self.assertRaises(b.NotPublic):b.project(REF,json.dumps({'id':1,'error':{'code':102}}))
        with self.assertRaises(b.NotFound):b.project(REF,json.dumps({'id':1,'error':{'code':101}}))
        with self.assertRaises(ValueError):b.project(REF,fixture(OTHER))
        with self.assertRaises(ValueError):b.project(REF,fixture(product='secret@example.test'))
    def test_queue_provider_isolation_refresh_and_revocation(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);now=1000000
            self.assertIsNone(b.get(p,REF,now))
            with self.assertRaises(ValueError):b.request(p,REF,False,now)
            self.assertEqual(b.request(p,REF,True,now),'pending')
            self.assertEqual(b.request(p,REF,True,now),'pending')
            c.request(p,'CWE-252',True,now)
            c.tick(p,now,lambda _: (429,b''))
            self.assertEqual(b.tick(p,now,lambda ref:(200,fixture(ref))),'verified')
            self.assertEqual(b.linked(p,CVE,now),[REF]);self.assertEqual(b.get(p,REF,now)['historicalVersions'],1)
            self.assertEqual(b.request(p,REF,True,now+1),'verified')
            self.assertEqual(b.tick(p,now+1,lambda _:self.fail('duplicate')),'wait')
            later=now+b.REFRESH
            self.assertEqual(b.get(p,REF,later)['status'],'stale');self.assertEqual(b.records(p,later),[])
            self.assertEqual(b.request(p,REF,True,later),'pending')
            self.assertEqual(b.tick(p,later,lambda ref:(200,fixture(ref,status='NEW',resolution='',is_open=True,last_change_time='2026-12-02T12:00:00Z'))),'verified')
            self.assertEqual(b.get(p,REF,later)['historicalVersions'],2)
            later+=b.REFRESH
            b.request(p,REF,True,later)
            self.assertEqual(b.tick(p,later,lambda ref:(200,fixture(ref,groups=['private']))),'unavailable')
            self.assertIsNone(b.get(p,REF,later)['record']);self.assertEqual(b.linked(p,CVE,later),[])
            with b.db(p,True) as db:
                self.assertEqual(db.execute('SELECT count(*) FROM bugzilla_versions').fetchone()[0],0)
    def test_http_rate_and_queue_separate_from_retention(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);now=1000000
            b.request(p,REF,True,now)
            self.assertEqual(b.tick(p,now,lambda _:(429,b'')),'paused')
            self.assertEqual(b.tick(p,now+10000,lambda _:self.fail('paused')),'paused')
            self.assertEqual(c.request(p,'CWE-252',True,now),'pending')
            with b.db(p) as db:
                with db:db.execute('UPDATE bugzilla_provider SET paused=0');db.execute("UPDATE bugzilla SET status='verified',checkedAt=?,record=? WHERE ref=?",(now,b.stable(b.project(REF,fixture())),REF))
            with patch.object(b,'MAX_PENDING',1):
                self.assertEqual(b.request(p,OTHER,True,now+1),'pending')
    def test_public_routes_rag_and_known_ids(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            with patch.object(api,'STATE',p),patch.object(api,'current_or_none',return_value=live()):
                r=json.loads(api.reference_json(REF,1).body);self.assertTrue(r['canRequest']);self.assertFalse((p/'reference-cache.sqlite').exists())
                with self.assertRaises(HTTPException) as e:asyncio.run(api.reference_request(Form(OTHER)))
                self.assertEqual(e.exception.status_code,400)
                with self.assertRaises(HTTPException) as e:asyncio.run(api.reference_request(Form(REF,'https://else.example')))
                self.assertEqual(e.exception.status_code,403)
                self.assertEqual(asyncio.run(api.reference_request(Form(REF))).status_code,303)
                self.assertEqual(b.tick(p,fetcher=lambda ref:(200,fixture(ref))),'verified')
                d=json.loads(api.reference_json(REF,1).body);self.assertEqual(d['bugzilla']['record']['component'],'openssl')
                self.assertIn('Alias CVE publicados',api.reference_html(REF,1).body.decode())
                self.assertEqual(json.loads(api.reference_json(CVE,1).body)['relatedBugzilla'],[REF])
                export=json.loads(api.rag_export('openssl','all','bugzilla','','gemma').body)
                self.assertEqual(len(export['entries']),1);self.assertEqual(export['entries'][0]['collection'],'bugzilla')
                self.assertEqual(export['entries'][0]['source'],b.official(REF));self.assertIn(CVE,export['entries'][0]['text'])
                self.assertNotIn('private@example.test',json.dumps(export));self.assertNotIn('DO NOT PERSIST',json.dumps(export))
                self.assertEqual(rag.pick('openssl','all','atlas','','gemma',state=p)['collection'],'atlas')
                dossier=json.loads(api.formative_json('sistemas','actualizacion-sistema').body)['dossier']
                self.assertEqual(dossier['trackerReadings'][0]['id'],REF)
                self.assertTrue(any(x['theme']=='remediacion' for x in dossier['crossReadings']))
                self.assertTrue(fd.build('datos','respaldo-datos',live(),p)['evidenceGap'])
                self.assertEqual(fd.build('datos','respaldo-datos',live(),p)['trackerReadings'],[])
                self.assertTrue(all('source-registry' not in m for x in dossier['recent'] for q in x['matches'] for m in q['basis']))
    def test_withdraw_during_fetch_cannot_resurrect(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);b.request(p,REF,True)
            def fetch(ref):
                b.withdraw(p,ref)
                return 200,fixture(ref)
            self.assertEqual(b.tick(p,fetcher=fetch),'withdrawn')
            self.assertEqual(b.get(p,REF)['status'],'withdrawn')
            self.assertEqual(b.request(p,REF,True),'withdrawn')
            self.assertEqual(b.records(p),[])
    def test_fixed_endpoint_no_payload_identity(self):
        class Reply:
            status=200
            class Headers:
                def get_content_type(self):return 'application/json'
                def get(self,k,d=None):return d
            headers=Headers()
            def geturl(self):return b.ENDPOINT
            def read(self,n):return fixture()
            def __enter__(self):return self
            def __exit__(self,*a):pass
        calls=[]
        class Op:
            def open(self,req,timeout):
                calls.append(req);return Reply()
        with patch.object(b.urllib.request,'build_opener',return_value=Op()):
            self.assertEqual(b.fetch(REF)[0],200)
        req=calls[0];self.assertEqual(req.full_url,b.ENDPOINT);self.assertEqual(req.get_method(),'POST')
        self.assertNotIn('Authorization',req.headers);d=json.loads(req.data);self.assertEqual(d['method'],'Bug.get');self.assertEqual(d['params'][0]['ids'],[1234567])
        self.assertTrue({'groups','id'}<=set(d['params'][0]['include_fields']));self.assertFalse({'summary','comments','attachments','creator','assigned_to'}&set(d['params'][0]['include_fields']))
if __name__=='__main__':unittest.main()
