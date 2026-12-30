import tempfile,unittest,json
from pathlib import Path
from fox_crawler import worker as w,observatory as o,library,rag
class NvdGeneral(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.state=Path(self.tmp.name);self.id=w.NVD_GENERAL_ID;self.p=w.PILOTS[self.id];self.reg=w.verify_registry()[1];self.contact='https://t42.pro/contacto/'
 def tearDown(self):self.tmp.cleanup()
 def row(self,num,status='Analyzed'):
  return {'cve':{'id':f'CVE-2026-{num:04d}','published':'2026-12-28T00:00:00.000','lastModified':'2026-12-29T08:00:00.000','vulnStatus':status,'descriptions':[{'lang':'en','value':'irrelevant external prose'}],'metrics':{'cvssMetricV31':[{'source':'nvd@nist.gov','type':'Primary','cvssData':{'version':'3.1','baseScore':5.1,'vectorString':'not projected'}}]}}}
 def page(self,i,data,total):
  return json.dumps({'startIndex':i,'resultsPerPage':len(data),'totalResults':total,'vulnerabilities':data}).encode()
 def test_projection(self):
  [e],n,done,total=w.nvd_page(self.page(0,[self.row(1234)],1),self.p,0)
  self.assertEqual(e['nvdMetadata']['scores'][0]['baseScore'],5.1);self.assertNotIn('irrelevant',str(e));self.assertNotIn('vectorString',str(e));self.assertTrue(done)
  self.assertTrue(w.link_for(e['url'],self.p))
  with self.assertRaises(ValueError):w.nvd_page(self.page(1,[self.row(1234)],2),self.p,0)
 def test_window_resume_provider_bounds(self):
  ids=[self.id,'amd-security'];calls=[]
  def f(p,*args):
   if p.format!='NVD_GENERAL':return 304,{},b''
   window=args[-1];calls.append(window);i=window[2]
   if i==0:return 200,{},self.page(0,[self.row(j) for j in range(1000,1100)],101)
   return 200,{},self.page(100,[self.row(1100)],101)
  with w.database(self.state) as db:
   self.assertEqual(w.tick(db,[self.id],self.contact,self.state,self.reg,200000,f),'ok')
   self.assertEqual(calls[0],(113600,200000,0))
   self.assertIsNone(w.next_source(db,ids,200659))
   self.assertEqual(w.next_source(db,ids,200660),'amd-security')
   self.assertEqual(w.tick(db,ids,self.contact,self.state,self.reg,200660,f),'not-modified')
   self.assertEqual(w.tick(db,ids,self.contact,self.state,self.reg,201320,f),'ok')
   self.assertEqual(calls[1],(113600,200000,100))
   self.assertIsNone(w.next_source(db,[self.id],201980))
   self.assertEqual(db.execute('SELECT complete FROM nvd_cursor').fetchone()[0],1)
   self.assertEqual(w.next_source(db,[self.id],286400),self.id)
   self.assertEqual(w.nvd_window(db,287720),(200000,286400,0))
   d=json.loads((self.state/'public/observatorio.json').read_text())
   self.assertEqual(d['nvdRecordCount'],101);self.assertEqual(d['sourceCounts'][self.id],101);self.assertIn('Ficha factual FOX',o.render_document(d['entries'][0]))
 def test_rejected_status_preserved_and_library(self):
  [e],_,_,_=w.nvd_page(self.page(0,[self.row(1234,'Rejected')],1),self.p,0)
  self.assertEqual(e['nvdMetadata']['vulnStatus'],'Rejected')
  self.assertIn('NVD CVE API',library.render('biblioteca-editor-nvd'))
  self.assertIn('Actualizaciones técnicas NVD',library.render('biblioteca-editor-nvd'))
 def test_error_does_not_advance(self):
  with w.database(self.state) as db:
   self.assertEqual(w.tick(db,[self.id],self.contact,self.state,self.reg,200000,lambda *a:(200,{},self.page(10,[self.row(1)],12))),'error')
   self.assertEqual(db.execute('SELECT next_index,complete FROM nvd_cursor').fetchone()[0],0)
   self.assertIsNone(w.next_source(db,[self.id],200660))
 def test_alpine_partial_valid_preserved(self):
  p=w.PILOTS['alpine-community']
  data={'distroversion':'v3.25','reponame':'community','packages':[{'pkg':{'name':'valid','secfixes':{'1:2.3-r0':['CVE-2026-1000']}}},{'pkg':{'name':'bad','secfixes':None}}]}
  items,found,bad,no_cve=w.parse_alpine(json.dumps(data).encode(),p,report=True)
  self.assertEqual((len(items),found,bad,no_cve),(1,2,1,0));self.assertEqual(items[0]['securityFixes'][0]['version'],'1:2.3-r0')
