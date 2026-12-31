import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from fox_crawler import worker as w, observatory as o, api
def feed(*pairs):
 return ('<rss><channel>'+''.join(f'<item><title>{title}</title><link>https://cert.cyber.gouv.fr/avis/{code}/</link><description>PRIVATE BODY</description></item>' for code,title in pairs)+'</channel></rss>').encode()
class Observatory(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.state=Path(self.t.name);self.conf=self.state/'config.json';self.sid='fr-cert-avis';self.reg=w.verify_registry()[1]
  self.cfg([self.sid])
 def tearDown(self):self.t.cleanup()
 def cfg(self,ids,withheld=()):
  self.conf.write_text(json.dumps({'schemaVersion':1,'enabledSources':ids,'contactUrl':'https://fox.malapinta.es/','withheldUrls':list(withheld)}))
 def step(self,db,now,body,ids=None,withheld=()):
  return w.tick(db,[self.sid] if ids is None else ids,'https://fox.malapinta.es/',self.state,self.reg,now,lambda *a:(200,{},body),withheld)
 def read(self):
  return json.loads((self.state/'public/observatorio.json').read_text())
 def test_automatic_and_dedupe(self):
  with w.database(self.state) as db:
   self.step(db,100000,feed(('TEST-01','Fictitious bulletin')))
   first=self.read();self.assertEqual(first['totalDistinct'],1)
   self.assertEqual(o.query(first)['tagCounts']['rss'],1)
   self.assertIn('Fictitious bulletin',o.render(first))
   self.step(db,186400,feed(('TEST-01','Updated fictitious bulletin'),('TEST-02','New fictitious bulletin')))
   data=self.read();self.assertEqual(data['totalDistinct'],2)
   self.assertEqual(o.query(data)['tagCounts']['rss'],2)
   self.assertEqual({e['title'] for e in data['entries']},{'Updated fictitious bulletin','New fictitious bulletin'})
   self.assertNotIn('PRIVATE BODY',json.dumps(data))
   self.assertEqual(db.execute('SELECT count(*) FROM proposals').fetchone()[0],3)
   self.assertIn('Consultar fuente original',o.render(data,ficha=data['entries'][0]['id']))
 def test_revocation_and_withheld(self):
  with w.database(self.state) as db:
   self.step(db,100000,feed(('TEST-01','Fictitious bulletin')))
   url=self.read()['entries'][0]['url']
   self.cfg([self.sid],[url])
   with patch.object(api,'STATE',self.state),patch.object(api,'CONFIG',self.conf):
    with self.assertRaises(api.HTTPException) as e:api.read_public()
    self.assertEqual(e.exception.status_code,503)
   self.step(db,100001,b'',withheld=[url]);self.assertEqual(self.read()['totalDistinct'],0)
   self.cfg([]);self.step(db,100002,b'',ids=[])
   self.assertEqual(self.read()['enabledSourceIds'],[])
 def test_escaping_and_readonly_endpoints(self):
  with w.database(self.state) as db:
   self.step(db,100000,feed(('TEST-01','&lt;script&gt;bad&lt;/script&gt;')))
   with patch.object(api,'STATE',self.state),patch.object(api,'CONFIG',self.conf):
    html=api.public_html(None,1,None).body.decode()
    self.assertIn('&lt;script&gt;bad&lt;/script&gt;',html);self.assertNotIn('<script>',html)
    self.assertEqual(json.loads(api.public_json('rss',1,None).body)['publicCount'],1)
    with self.assertRaises(api.HTTPException):api.public_html('unknown',1,None)
    self.assertEqual([r.path for r in api.app.routes if 'POST' in (getattr(r,'methods',None) or set())], ['/noc-referencia-solicitar', '/api/v1/labyrinth/rag'])
    self.assertFalse(any({'PUT','PATCH','DELETE'} & (getattr(r,'methods',None) or set()) for r in api.app.routes))
 def test_bad_source_does_not_publish(self):
  with w.database(self.state) as db:
   self.step(db,100000,feed(('TEST-01','Fictitious bulletin')))
   db.execute("UPDATE proposals SET metadata_hash='corrupted'");db.commit()
   w.snapshot(db,[self.sid],self.reg,self.state)
   self.assertEqual(self.read()['totalDistinct'],0)
