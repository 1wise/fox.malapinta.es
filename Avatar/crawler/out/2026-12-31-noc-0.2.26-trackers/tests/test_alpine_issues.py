import json
import unittest
import urllib.error
from unittest.mock import patch
from fox_crawler import alpine_issues as a

REF='ALPINE-APORTS-17571'
def fixture(**kw):
    d={'iid':17571,'id':99999,'project_id':1,'confidential':False,
       'state':'closed','created_at':'2025-10-01T08:25:52.352Z',
       'updated_at':'2025-10-03T19:44:43.910Z',
       'closed_at':'2025-10-01T10:35:12.259Z',
       'web_url':a.official(REF),'references':{'full':'alpine/aports#17571'},
       'title':'DO NOT PERSIST CVE-2026-1234','labels':['CVE-2026-1234'],
       'description':'DO NOT PERSIST','comments':['DO NOT PERSIST'],
       'author':{'name':'private@example.test'},'assignees':['private@example.test']}
    d.update(kw)
    return json.dumps(d).encode()

class AlpineIssueTests(unittest.TestCase):
    def test_projection(self):
        d=a.project(REF,fixture())
        self.assertEqual(d['reference'],REF)
        self.assertEqual(d['source'],'alpine-aports')
        self.assertEqual(d['state'],'closed')
        self.assertEqual(d['status'],'closed')
        self.assertEqual(d['cves'],[])
        self.assertEqual(d['closedTime'],'2025-10-01T10:35:12.259000Z')
        self.assertNotIn('DO NOT PERSIST',json.dumps(d))
        self.assertNotIn('private@example.test',json.dumps(d))
        self.assertNotIn('CVE-2026-1234',json.dumps(d))
        self.assertEqual(a.project(REF,fixture(state='opened',closed_at=None))['isOpen'],True)
    def test_fail_closed(self):
        for changes in ({'confidential':True},{'confidential':None},{'confidential':0}):
            with self.assertRaises(a.NotPublic): a.project(REF,fixture(**changes))
        for changes in ({'iid':17572},{'iid':'17571'},{'project_id':2},{'project_id':True},
          {'web_url':a.official(REF)+'?other=1'},{'references':{'full':'other/project#17571'}},
          {'state':'other'},{'state':'opened'},{'updated_at':'2025-01-01T00:00:00Z'},
          {'created_at':'not-date'},{'closed_at':'2025-11-03T00:00:00Z'}):
            with self.assertRaises(ValueError): a.project(REF,fixture(**changes))
        with self.assertRaises(a.NotFound):a.project(REF,b'{"message":"404 Not Found"}')
        with self.assertRaises(ValueError):a.project(REF,b'{"iid":17571,"iid":17572}')
        for bad in ('ALPINE-APORTS-0','ALPINE-APORTS-01','ALPINE-APORTS-1?test',None):
            with self.assertRaises(ValueError):a.number(bad)
    def test_fetch(self):
        calls=[]
        class Headers:
            def get_content_type(self): return 'application/json'
            def get(self,k,d=None):return d
        class Response:
            status=200
            headers=Headers()
            def geturl(self):return a.ENDPOINT+'17571'
            def read(self,n):
                self.requested=n
                return fixture()
            def __enter__(self):return self
            def __exit__(self,*args):pass
        class Opener:
            def open(self,req,timeout):
                calls.append(req)
                return Response()
        with patch.object(a.urllib.request,'build_opener',return_value=Opener()):
            status,raw=a.fetch(REF)
            self.assertEqual(a.project(REF,raw)['reference'],REF)
        self.assertEqual(status,200)
        self.assertEqual(calls[0].get_method(),'GET')
        self.assertEqual(calls[0].full_url,a.ENDPOINT+'17571')
        self.assertIsNone(calls[0].data)
        self.assertFalse({'Authorization','Private-token','Cookie'} & set(calls[0].headers))
        for code in (302,403,404,429):
            class Fail:
                def open(self,*args,**kwargs):
                    raise urllib.error.HTTPError('unused',code,'error',None,None)
            with patch.object(a.urllib.request,'build_opener',return_value=Fail()):
                self.assertEqual(a.fetch(REF),(code,b''))
        with patch.object(a,'MAX_BYTES',2):
            with patch.object(a.urllib.request,'build_opener',return_value=Opener()):
                with self.assertRaises(ValueError):a.fetch(REF)
if __name__=='__main__':unittest.main()
