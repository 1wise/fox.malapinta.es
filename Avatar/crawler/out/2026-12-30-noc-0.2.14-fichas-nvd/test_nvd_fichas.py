import json,tempfile,unittest
from pathlib import Path
from fox_crawler import worker as w,observatory as o,guild_bridge as g,tag_engine as t,rag
class NvdFichas(unittest.TestCase):
 def raw(self):
  return {'cve':{'id':'CVE-2026-1234','published':'2026-12-20T00:00:00.000','lastModified':'2026-12-30T01:00:00.000','vulnStatus':'Analyzed','descriptions':[{'lang':'en','value':'DO_NOT_PUBLISH_FREE_TEXT'}],
  'configurations':[{'nodes':[{'cpeMatch':[{'vulnerable':True,'criteria':'cpe:2.3:a:sample:openssl:1.0:*:*:*:*:*:*:*'},{'vulnerable':False,'criteria':'cpe:2.3:o:unrelated:environment:1.0:*:*:*:*:*:*:*'}]}]}],
  'affected':[{'vendor':'Sample Project','product':'Sample Library'}],
  'weaknesses':[{'description':[{'lang':'en','value':'CWE-79'},{'lang':'en','value':'DO_NOT_PUBLISH_FREE_TEXT'}]}],
  'metrics':{'cvssMetricV31':[{'source':'nvd@nist.gov','type':'Primary','cvssData':{'version':'3.1','baseScore':7.5,'vectorString':'NOT_PROJECTED'}}]}}}
 def test_structured_fields_and_title(self):
  [e],_,_,_=w.nvd_page(json.dumps({'startIndex':0,'resultsPerPage':1,'totalResults':1,'vulnerabilities':[self.raw()]}).encode(),w.PILOTS['nvd-cve'],0)
  self.assertIn('openssl',e['title']);self.assertIn('Sample Library',e['title'])
  self.assertNotIn('unrelated',str(e));self.assertNotIn('DO_NOT_PUBLISH',str(e));self.assertNotIn('NOT_PROJECTED',str(e))
  self.assertEqual(e['nvdMetadata']['cwes'],['CWE-79'])
 def test_old_captures_and_new_fields(self):
  with tempfile.TemporaryDirectory() as tmp:
   st=Path(tmp);ids=['nvd-cve','us-cisa'];reg=w.verify_registry()[1]
   page={'startIndex':0,'resultsPerPage':1,'totalResults':1,'vulnerabilities':[self.raw()]}
   cisa={'count':1,'vulnerabilities':[{'cveID':'CVE-2026-1234','dateAdded':'2026-12-29','vendorProject':'Sample','product':'Sample Library'}]}
   with w.database(st) as db:
    w.tick(db,['nvd-cve'],'https://t42.pro/contacto/',st,reg,200000,lambda *a:(200,{},json.dumps(page).encode()))
    w.tick(db,['us-cisa'],'https://t42.pro/contacto/',st,reg,200000,lambda *a:(200,{},json.dumps(cisa).encode()))
    w.snapshot(db,ids,reg,st)
   d=t.snapshot(json.loads((st/'public/observatorio.json').read_text()))
   e=next(x for x in d['entries'] if x['sourceId']=='nvd-cve');self.assertIn('relatedKev',e);self.assertIn('openssl',e['tags'])
   for h in (o.render(d,source='nvd-cve'),o.render(d,ficha=e['id']),g.render(d,source='nvd-cve'),g.render(d,ficha=e['id'])):
    for expected in ('7.5','CWE-79','Última modificación','Productos citados','Referencia relacionada CISA KEV'):self.assertIn(expected,h)
    self.assertNotIn('Referencia documental sin ficha API adicional',h)
   self.assertEqual(o.query(d,source='nvd-cve',search='CWE-79')['filteredCount'],1)
   matches=[x for x in rag.records(d) if x['id']==e['id']]
   self.assertEqual(len(matches),1);self.assertIn('openssl',matches[0]['text'])
   # Existing capture lacking product/CWE data still shows all stored scores and an honest fallback.
   e['nvdMetadata'].pop('products');e['nvdMetadata'].pop('cwes')
   for h in (o.render(d,source='nvd-cve'),g.render(d,source='nvd-cve')):
    self.assertIn('7.5',h);self.assertIn('No consta un producto estructurado',h)
