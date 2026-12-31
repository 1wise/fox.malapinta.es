from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit
import json,unittest,hashlib
P=Path(__file__).resolve().parent/'public'
class Parser(HTMLParser):
 def __init__(self):
  super().__init__();self.ids=set();self.links=[];self.scripts=0;self.graphs=0;self.branches=0;self.svg=False;self.edgeLinks=0
 def handle_starttag(self,t,attrs):
  a=dict(attrs)
  if 'id' in a:
   if a['id'] in self.ids:raise ValueError('duplicate '+a['id'])
   self.ids.add(a['id'])
  if t=='svg' and a.get('class')=='graph':self.graphs+=1;self.svg=True
  if t=='article' and a.get('class')=='branch':self.branches+=1
  if t=='a':
   self.links.append(a.get('href',''))
   if self.svg:self.edgeLinks+=1
  if t=='script':self.scripts+=1
  assert not any(k.startswith('on') for k,v in attrs)
 def handle_endtag(self,t):
  if t=='svg':self.svg=False
class TestWeb(unittest.TestCase):
 def test_manifest(self):
  for line in (P/'SHA256SUMS').read_text().splitlines():
   sha,f=line.split();self.assertEqual(hashlib.sha256((P/f).read_bytes()).hexdigest(),sha)
 def test_links_and_graph(self):
  pages={}
  for f in ['index.html','guia.html']:
   p=Parser();p.feed((P/f).read_text());pages[f]=p;self.assertEqual(p.scripts,0)
  p=pages['index.html'];self.assertEqual((p.branches,p.graphs,p.edgeLinks),(48,48,134))
  for f,p in pages.items():
   for href in p.links:
    u=urlsplit(href)
    if u.scheme:self.assertEqual(u.scheme,'https');continue
    if u.path:
     self.assertTrue((P/u.path).is_file(),href)
     if u.fragment and u.path in pages:self.assertIn(u.fragment,pages[u.path].ids,href)
    elif u.fragment:self.assertIn(u.fragment,p.ids,href)
 def test_json_counts(self):
  d=json.loads((P/'mapa.json').read_text())
  allb=[t for i in d['disciplines'] for t in i['branches']]
  self.assertEqual(len(allb),48);self.assertEqual(len(d['connections']),67)
  self.assertEqual(len({b['id'] for b in allb}),48)
  self.assertEqual(len({s['id'] for b in allb if b['layer']=='fundamentos' for s in b['steps']}),144)
  self.assertEqual(len({s[k] for b in allb if b['layer']=='fundamentos' for s in b['steps'] for k in ('alert','maintenance')}),288)
  self.assertTrue(all(not b['atlasBindings'] for b in allb if b['layer']=='hardware'))
if __name__=='__main__':unittest.main()
