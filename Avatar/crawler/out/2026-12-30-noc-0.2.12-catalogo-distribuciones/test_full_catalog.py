import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from fox_crawler import worker as w,observatory as o,api,tag_engine as t,rag,guild_bridge as g
class FullCatalog(unittest.TestCase):
 def test_debian_rdf(self):
  template='''<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#" xmlns="http://purl.org/rss/1.0/" xmlns:dc="http://purl.org/dc/elements/1.1/"><item><title>{kind}-6738-1 exim4 - security update</title><link>https://lists.debian.org/debian-security-announce/2026/msg00662.html</link><dc:date>2026-12-29</dc:date></item></rdf:RDF>'''
  for kind in ('DSA','DLA'):
   p=w.PILOTS['debian-'+kind.lower()]; [e]=w.parse_debian(template.format(kind=kind).encode(),p)
   self.assertEqual(e['url'],w.DEBIAN_BASE+kind+'-6738-1')
   self.assertEqual(e['published'],'2026-12-29')
   self.assertIsNone(w.link_for(w.DEBIAN_BASE+('DLA' if kind=='DSA' else 'DSA')+'-6738-1',p))
  with self.assertRaises(ValueError):w.parse_debian(b'<!DOCTYPE RDF><RDF/>',p)
 def test_bodhi(self):
  good={'alias':'FEDORA-2026-1234567890','type':'security','status':'stable','release':{'name':'F45'},'date_stable':'2026-12-29T10:00:00','builds':[{'nvr':'openssl-3.0-1.fc45'}],'notes':'NOT INCLUDED'}
  p=w.PILOTS['fedora-security'];[e]=w.parse_bodhi(json.dumps({'updates':[good,{**good,'type':'bugfix'},{**good,'alias':'FEDORA-EPEL-2026-1234567890'}]}).encode(),p)
  self.assertIn('openssl',e['title']);self.assertNotIn('NOT INCLUDED',str(e));self.assertEqual(e['published'],'2026-12-29')
  self.assertIsNone(w.link_for(w.FEDORA_BASE+'FEDORA-EPEL-2026-1234567890',p))
  with self.assertRaises(ValueError):w.parse_bodhi(json.dumps({'updates':[good]*21}).encode(),p)
 def test_alpine_current_and_search(self):
  p=w.PILOTS['alpine-main']
  raw=lambda pkgs:json.dumps({'distroversion':'v3.25','reponame':'main','packages':pkgs}).encode()
  pk=lambda name:{'pkg':{'name':name,'secfixes':{'3.0-r0':['CVE-2026-4242','not-a-cve']}}}
  [e]=w.parse_alpine(raw([pk('openssl')]),p)
  self.assertEqual(e['securityFixes'],[{'version':'3.0-r0','cves':['CVE-2026-4242']}]);self.assertIsNone(e['published'])
  self.assertIsNone(w.link_for(e['url'],w.PILOTS['alpine-community']))
  with self.assertRaises(ValueError):w.parse_alpine(raw([pk('../bad')]),p)
  with tempfile.TemporaryDirectory() as tmp:
   st=Path(tmp);ids=['alpine-main'];reg=w.verify_registry()[1];contact='https://t42.pro/contacto/'
   with w.database(st) as db:
    self.assertEqual(w.tick(db,ids,contact,st,reg,now=100000,fetcher=lambda *a:(200,{},raw([pk('openssl'),pk('libfoo')]))),'ok')
    first=json.loads((st/'public/observatorio.json').read_text());self.assertEqual(first['totalDistinct'],2)
    self.assertEqual(o.query(first,source='alpine-main',search='CVE-2026-4242')['filteredCount'],2)
    self.assertIn('CC BY-SA',o.render_document(first['entries'][0]))
    self.assertEqual(w.tick(db,ids,contact,st,reg,now=186400,fetcher=lambda *a:(200,{},raw([pk('libfoo')]))),'ok')
    final=json.loads((st/'public/observatorio.json').read_text());self.assertEqual(final['totalDistinct'],1)
    self.assertEqual(db.execute('SELECT count(*) FROM proposals').fetchone()[0],2)
 def test_unlimited_pages_and_same_view(self):
  with tempfile.TemporaryDirectory() as tmp:
   st=Path(tmp);ids=['us-cisa'];reg=w.verify_registry()[1]
   rows=[{'cveID':f'CVE-2026-{i:04d}','dateAdded':'2026-12-01','vendorProject':'Sample','product':'Product'} for i in range(1,3101)]
   with w.database(st) as db:
    result=w.tick(db,ids,'https://t42.pro/contacto/',st,reg,now=100000,fetcher=lambda *a:(200,{},json.dumps({'count':len(rows),'vulnerabilities':rows}).encode()))
    self.assertEqual(result,'ok')
   d=json.loads((st/'public/observatorio.json').read_text())
   self.assertEqual(d['totalDistinct'],3100);self.assertEqual(len(d['entries']),3100);self.assertIsNone(d['publicLimit'])
   with patch.object(api,'read_public',return_value=d):
    q=json.loads(api.public_json(None,104,None,'us-cisa','').body)
    self.assertEqual(q['page'],104);self.assertEqual(q['pages'],104);self.assertEqual(len(q['entries']),10)
    self.assertEqual(q['publicCount'],3100)
    self.assertIn(b'page=104',api.public_html(None,1,None,'us-cisa','').body)
    self.assertIn(b'page=104',api.guild_view('es',None,1,None,'us-cisa','').body)
    one=json.loads(api.public_json(None,1,None,'us-cisa','CVE-2026-0001').body)
    self.assertEqual(one['filteredCount'],1)
    with self.assertRaises(api.HTTPException):api.public_json(None,105,None,'us-cisa','')
    with self.assertRaises(api.HTTPException):api.public_json(None,1,None,'not-source','')
   self.assertNotIn('el extractor no abre documentos enlazados',o.render(d))
   self.assertEqual(len({x['id'] for x in d['entries']}),3100)
 def test_provider_groups(self):
  self.assertEqual(w.provider_key('alpine-main'),w.provider_key('alpine-community'))
  self.assertEqual(w.provider_key('debian-dsa'),w.provider_key('debian-dla'))
  self.assertNotEqual(w.provider_key('alpine-main'),w.provider_key('fedora-security'))
