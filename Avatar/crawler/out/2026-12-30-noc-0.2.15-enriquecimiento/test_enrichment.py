import json,tempfile,unittest,threading
from pathlib import Path
from unittest.mock import patch
from fox_crawler import worker as w,enrichment as e,observatory as o
class Enrichment(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.st=Path(self.tmp.name);self.contact='https://t42.pro/contacto/';self.reg=w.verify_registry()[1]
 def tearDown(self):self.tmp.cleanup()
 def nvdrow(self,ref):
  return {'cve':{'id':ref,'published':'2026-12-01T00:00:00.000','lastModified':'2026-12-30T00:00:00.000','vulnStatus':'Analyzed','descriptions':[{'lang':'en','value':'PRIVATE ORIGINAL'}],'affected':[{'vendor':'Sample','product':'Library'}]}}
 def nvdpage(self,refs):
  return json.dumps({'startIndex':0,'resultsPerPage':len(refs),'totalResults':len(refs),'vulnerabilities':[self.nvdrow(r) for r in refs]}).encode()
 def test_full_queue_no_total_cap(self):
  from urllib.parse import urlsplit,parse_qs
  refs=[f'CVE-2026-{i:04d}' for i in range(1000,1052)]
  raw=json.dumps({'count':len(refs),'vulnerabilities':[{'cveID':r,'vendorProject':'Sample','product':'Library','dateAdded':'2026-12-01','requiredAction':'Apply update','shortDescription':'Editor description'} for r in refs]}).encode()
  ids=['nvd-cve','us-cisa'];calls=[]
  def fetch(url,*a):
   r=parse_qs(urlsplit(url).query)['cveIds'][0].split(',');calls.append(r);return 200,self.nvdpage(r)
  with w.database(self.st) as db:
   w.tick(db,['us-cisa'],self.contact,self.st,self.reg,100000,lambda *a:(200,{},raw))
   self.assertEqual(e.group_job(db,['nvd-cve'],ids,self.contact,self.st,self.reg,(),now=100000,fetcher=fetch),'nvd-ok')
   self.assertEqual(len(calls[0]),50)
   self.assertEqual(e.group_job(db,['nvd-cve'],ids,self.contact,self.st,self.reg,(),now=100659,fetcher=fetch),'wait')
   self.assertEqual(e.group_job(db,['nvd-cve'],ids,self.contact,self.st,self.reg,(),now=100660,fetcher=fetch),'nvd-ok')
   self.assertEqual(len(calls[1]),2);self.assertEqual(len(set(calls[0]+calls[1])),52)
   w.snapshot(db,ids,self.reg,self.st)
   d=json.loads((self.st/'public/observatorio.json').read_text())
   self.assertEqual(d['totalDistinct'],52);self.assertEqual(d['structuredEnrichedCount'],52);self.assertNotIn('PRIVATE ORIGINAL',json.dumps(d))
   self.assertIn('PRIVATE ORIGINAL',db.execute('SELECT raw FROM structured_details WHERE kind="nvd" LIMIT 1').fetchone()[0].decode())
   self.assertIn('Apply update',o.render(d))
 def test_intel_validation(self):
  good={'document':{'csaf_version':'2.0','tracking':{'id':'INTEL-SA-12345','initial_release_date':'2026-12-01','version':'1'},'distribution':{'tlp':{'label':'WHITE'}}},'vulnerabilities':[{'cve':'CVE-2026-1234','notes':[{'text':'PRIVATE ORIGINAL'}]}]}
  p=e.intel_projection(json.dumps(good).encode(),'INTEL-SA-12345');self.assertEqual(p['cves'],['CVE-2026-1234']);self.assertNotIn('PRIVATE ORIGINAL',str(p))
  with self.assertRaises(ValueError):e.intel_projection(json.dumps(good).encode(),'INTEL-SA-55555')
  good['document']['distribution']['tlp']['label']='RED'
  with self.assertRaises(ValueError):e.intel_projection(json.dumps(good).encode(),'INTEL-SA-12345')
 def test_debian_long_only_known(self):
  xml=b'<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#" xmlns="http://purl.org/rss/1.0/"><item><title>DSA-9999-1 example - update</title><description>Original bulletin with CVE-2026-1234 and additional private text.</description></item></rdf:RDF>'
  self.assertEqual(list(e.debian_records(xml,'debian-dsa',{})),[])
  [(ref,raw,p)]=list(e.debian_records(xml,'debian-dsa',{'DSA-9999-1':'hash'}));self.assertEqual(p['cves'],['CVE-2026-1234']);self.assertNotIn('private text',str(p));self.assertIn(b'private text',raw)
 def test_distinct_providers_parallel(self):
  barrier=threading.Barrier(2)
  def work(conn,ids,*args,**kwargs):
   barrier.wait(timeout=2);return w.provider_key(ids[0])
  with w.database(self.st) as db,patch.object(e,'group_job',side_effect=work):
   self.assertEqual(set(e.run(db,['nvd-cve','eff'],self.contact,self.st,self.reg)),{'services.nvd.nist.gov','www.eff.org'})
 def test_bodhi_pages(self):
  ids=['fedora-security'];pages=[]
  def f(p,contact,etag,modified,window):
   pages.append(window);return 200,{},json.dumps({'page':window,'pages':3,'total':3,'updates':[{'alias':'FEDORA-2026-'+str(window)*10,'type':'security','status':'stable','release':{'name':'F45'},'date_stable':'2026-12-29','builds':[{'nvr':'example-1.2-3.fc45'}]}]}).encode()
  with w.database(self.st) as db:
   for i in (0,660,1320):self.assertEqual(w.tick(db,ids,self.contact,self.st,self.reg,100000+i,f),'ok')
   self.assertEqual(pages,[1,2,3]);self.assertEqual(json.loads((self.st/'public/observatorio.json').read_text())['totalDistinct'],3)
   self.assertIsNone(w.next_source(db,ids,101980))
