import io,json,tempfile,unittest,zipfile
from pathlib import Path
from fox_crawler import worker as w,observatory as o,enrichment as e,library
class International(unittest.TestCase):
 def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.state=Path(self.tmp.name);self.reg=w.verify_registry()[1];self.contact='https://t42.pro/contacto/'
 def tearDown(self):self.tmp.cleanup()
 def test_directory_permission_states(self):
  editors={p['id']:p for p in library.data()['publishers']}
  for k in ('openeuler','cnnvd','cert-in','bosslinux','altlinux','fstec-bdu'):self.assertIn(k,editors)
  for k in ('cnnvd','cert-in','bosslinux','fstec-bdu'):self.assertFalse(editors[k]['sources'])
  self.assertIn(w.EULER,w.PILOTS);self.assertIn(w.ALT,w.PILOTS)
 def test_euler_index_bulk(self):
  ids=[w.EULER]
  ref='OESA-2026-1001';other='OESA-2026-1002'
  raw=json.dumps([{'id':ref,'modified':'2026-12-01T00:00:00Z'},{'id':ref,'modified':'2026-12-02T00:00:00Z'},{'id':other,'modified':'2026-12-03T00:00:00Z'}]).encode()
  sample={'id':ref,'modified':'2026-12-02T00:00:00Z','upstream':['CVE-2026-1234'],'affected':[{'package':{'ecosystem':'openEuler:24.03-LTS','name':'sample'},'ranges':[{'events':[{'fixed':'1.2'}]}]}],'details':'private body'}
  buffer=io.BytesIO()
  with zipfile.ZipFile(buffer,'w') as z:z.writestr(ref+'.json',json.dumps(sample));z.writestr('../NOT_A_RECORD.json','{}')
  with w.database(self.state) as db:
   self.assertEqual(w.tick(db,ids,self.contact,self.state,self.reg,100000,lambda *a:(200,{},raw)),'ok')
   d=json.loads((self.state/'public/observatorio.json').read_text());self.assertEqual(d['totalDistinct'],2)
   self.assertEqual(e.group_job(db,ids,ids,self.contact,self.state,self.reg,(),now=100000,fetcher=lambda *a:(200,buffer.getvalue()),provider_override=e.EULER_PROVIDER),'euler-ok-partial')
   w.snapshot(db,ids,self.reg,self.state);d=json.loads((self.state/'public/observatorio.json').read_text())
   r=next(x for x in d['entries'] if ref in x['url']);self.assertEqual(r['osvMetadata']['cves'],['CVE-2026-1234']);self.assertEqual(r['osvMetadata']['fixedVersions'],[{'package':'sample','version':'1.2'}]);self.assertNotIn('private body',json.dumps(d))
   self.assertEqual(e.group_job(db,ids,ids,self.contact,self.state,self.reg,(),now=100660,fetcher=lambda *a:(200,json.dumps({**sample,'id':other,'modified':'2026-12-03T00:00:00Z'}).encode())),'euler-single-ok')
   w.snapshot(db,ids,self.reg,self.state);d=json.loads((self.state/'public/observatorio.json').read_text());self.assertEqual(d['totalEnrichedCount'],2)
 def test_alt_pages_and_distinct(self):
  calls=[];ids=[w.ALT]
  def f(p,contact,etag,modified,window):
   calls.append(window)
   start=1+(window-1)*w.ALT_PAGE;count=w.ALT_PAGE if window==1 else 1
   items=[{'id':'ALT-SA-2026-'+str(i)+'-1','type':'other','created':'2026-10-04T16:32:32+00:00','updated':'2026-10-04T16:32:32+00:00','pkgset_name':'p11','pkg_name':'sample','pkg_version':'1.2','pkg_release':'alt1','json':{'notes':'PRIVATE'}} for i in range(start,start+count)]
   return 200,{},json.dumps({'request_args':{'page':window,'public_only':True,'limit':w.ALT_PAGE},'length':len(items),'erratas':items}).encode()
  with w.database(self.state) as db:
   self.assertEqual(w.tick(db,ids,self.contact,self.state,self.reg,100000,f),'ok')
   self.assertEqual(w.tick(db,ids,self.contact,self.state,self.reg,100660,f),'ok')
   d=json.loads((self.state/'public/observatorio.json').read_text());self.assertEqual(d['totalDistinct'],21)
   self.assertEqual(len({x['id'] for x in d['entries']}),21)
   self.assertNotIn('PRIVATE',json.dumps(d));self.assertEqual(calls,[1,2])
   self.assertIsNone(w.next_source(db,ids,101320))
