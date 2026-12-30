import json,tempfile,unittest
from pathlib import Path
from fox_crawler import worker as w,observatory as o,tag_engine as t,rag
def item(ref,url):
 return {'cve':{'id':ref,'published':'2026-12-28T10:00:00.000','vulnStatus':'Analyzed','references':[{'url':url}],'descriptions':[{'value':'DO NOT COPY'}]}}
def nvd(*items):return json.dumps({'vulnerabilities':list(items)}).encode()
class Vendors(unittest.TestCase):
 def test_eff(self):
  raw=b'<rss><channel><item><title>Digital rights</title><link>https://www.eff.org/deeplinks/2026/12/sample</link><description>NOT FOR COPY</description></item></channel></rss>'
  d=w.parse_rss(raw,w.PILOTS['eff']);self.assertEqual(len(d),1);self.assertNotIn('description',d[0])
  self.assertFalse(w.parse_rss(raw,w.PILOTS['letsencrypt']))
 def test_le(self):
  raw=b'<rss><channel><item><title>Post-quantum readiness</title><link>https://letsencrypt.org/2026/12/28/sample.html</link></item></channel></rss>'
  self.assertEqual(len(w.parse_rss(raw,w.PILOTS['letsencrypt'])),1)
 def test_intel(self):
  p=w.PILOTS['intel-security'];name='INTEL-SA-99999.JSON';url=w.INTEL_BASE+name
  raw=json.dumps([{'type':'file','name':name,'html_url':url},{'type':'file','name':'other','html_url':'https://example.invalid/'}]).encode()
  a=w.parse_intel_index(raw,p);self.assertEqual(len(a),1);self.assertEqual(a[0]['url'],url);self.assertIsNone(a[0]['published'])
 def test_nvd_references(self):
  p=w.PILOTS['amd-security']
  raw=nvd(item('CVE-2026-99999','https://www.amd.com/en/resources/product-security/bulletin/amd-sb-9999.html'),item('CVE-2026-99998','https://www.amd.com.evil/example'),item('CVE-2026-99997','https://developer.arm.com/example'))
  a=w.parse_nvd(raw,p);self.assertEqual(len(a),1);self.assertNotIn('DO NOT COPY',json.dumps(a));self.assertIn('manufacturerReference',a[0])
 def test_public_snapshot(self):
  with tempfile.TemporaryDirectory() as tmp:
   st=Path(tmp);sid='amd-security';reg=w.verify_registry()[1]
   with w.database(st) as db:
    raw=nvd(item('CVE-2026-99999','https://www.amd.com/en/resources/product-security/bulletin/amd-sb-9999.html'))
    self.assertEqual(w.tick(db,[sid],'https://t42.pro/contacto/',st,reg,100000,lambda *a:(200,{},raw)),'ok')
    d=json.loads((st/'public/observatorio.json').read_text());self.assertEqual(d['totalDistinct'],1)
    e=t.observe(d['entries'][0]);self.assertIn('amd',e['tags']);self.assertIn('api',e['tags']);self.assertNotIn('rss',e['tags'])
    self.assertTrue(e['manufacturerReference']);self.assertIn('NVD API',o.render(d))
    self.assertTrue(any(r['collection']=='observatorio' and 'fabricante:' in r['text'] for r in rag.records(d)))
 def test_spacing(self):
  with tempfile.TemporaryDirectory() as tmp:
   with w.database(Path(tmp)) as db:
    ids=[sid for sid in w.PILOTS if not sid.startswith("nvidia-psirt-")];self.assertEqual(len(ids),22)
    first=w.next_source(db,ids,100000);db.execute("INSERT INTO attempts(source_id,at,outcome) VALUES(?,?,'ok')",(first,100000))
    db.execute("UPDATE sources SET last_attempt=? WHERE id=?",(100000,first));db.commit()
    self.assertNotEqual(w.provider_key(w.next_source(db,ids,100000)),w.provider_key(first))
    siblings=[x for x in ids if w.provider_key(x)==w.provider_key(first)]
    self.assertIsNone(w.next_source(db,siblings,100000+w.PROVIDER_INTERVAL-1))
    self.assertNotEqual(w.next_source(db,siblings,100000+w.PROVIDER_INTERVAL),first)
if __name__=='__main__':unittest.main()
